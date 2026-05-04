import secrets
import time
from urllib.parse import urlencode

import httpx
from pydantic import AnyUrl
from starlette.requests import Request
from starlette.responses import HTMLResponse, RedirectResponse
from starlette.routing import Route

from mcp.server.auth.provider import (
    AccessToken,
    AuthorizationCode,
    AuthorizationErrorCode,
    AuthorizationParams,
    AuthorizeError,
    OAuthAuthorizationServerProvider,
    RefreshToken,
    RegistrationError,
    RegistrationErrorCode,
    TokenError,
    TokenErrorCode,
    construct_redirect_uri,
)
from mcp.shared.auth import OAuthClientInformationFull, OAuthToken

from teresia_mcp.config import settings


# ---------------------------------------------------------------------------
# In-memory token store
# ---------------------------------------------------------------------------

class _TokenStore:
    def __init__(self) -> None:
        self._auth_codes: dict[str, dict] = {}
        self._access_tokens: dict[str, dict] = {}
        self._refresh_tokens: dict[str, dict] = {}
        self._clients: dict[str, OAuthClientInformationFull] = {}

    # Auth codes

    def put_auth_code(self, code: str, data: dict, ttl: int = 300) -> None:
        self._auth_codes[code] = {**data, "expires_at": time.time() + ttl}

    def pop_auth_code(self, code: str) -> dict | None:
        d = self._auth_codes.pop(code, None)
        if d and d["expires_at"] < time.time():
            return None
        return d

    def peek_auth_code(self, code: str) -> dict | None:
        d = self._auth_codes.get(code)
        if d and d["expires_at"] < time.time():
            del self._auth_codes[code]
            return None
        return d

    # Access tokens

    def put_access_token(self, token: str, api_key: str, client_id: str, scopes: list[str]) -> None:
        self._access_tokens[token] = {
            "api_key": api_key,
            "client_id": client_id,
            "scopes": scopes,
            "expires_at": int(time.time()) + settings.token_expiry_seconds,
        }

    def get_access_token(self, token: str) -> dict | None:
        d = self._access_tokens.get(token)
        if d and d["expires_at"] < int(time.time()):
            del self._access_tokens[token]
            return None
        return d

    def delete_access_token(self, token: str) -> None:
        self._access_tokens.pop(token, None)

    # Refresh tokens

    def put_refresh_token(self, token: str, api_key: str, client_id: str, scopes: list[str]) -> None:
        self._refresh_tokens[token] = {
            "api_key": api_key,
            "client_id": client_id,
            "scopes": scopes,
        }

    def pop_refresh_token(self, token: str) -> dict | None:
        return self._refresh_tokens.pop(token, None)

    def delete_refresh_token(self, token: str) -> None:
        self._refresh_tokens.pop(token, None)


_store = _TokenStore()


# ---------------------------------------------------------------------------
# Public helper — read by api_client to select the right API key
# ---------------------------------------------------------------------------

def get_api_key_for_token(bearer_token: str) -> str | None:
    """Return the TeresIA API key that was authenticated for this bearer token."""
    d = _store.get_access_token(bearer_token)
    return d["api_key"] if d else None


# ---------------------------------------------------------------------------
# TeresIA API key validation
# ---------------------------------------------------------------------------

async def _validate_teresia_key(api_key: str) -> bool:
    try:
        async with httpx.AsyncClient(base_url=settings.teresia_api_url, timeout=5.0) as c:
            resp = await c.get(
                "/users/current",
                headers={"Authorization": f"apikey token={api_key}"},
            )
            return resp.status_code == 200
    except Exception:
        return False


# ---------------------------------------------------------------------------
# OAuth 2.0 provider
# ---------------------------------------------------------------------------

class TeresiaOAuthProvider(OAuthAuthorizationServerProvider):

    async def get_client(self, client_id: str) -> OAuthClientInformationFull | None:
        return _store._clients.get(client_id)

    async def register_client(self, client_info: OAuthClientInformationFull) -> None:
        if not client_info.redirect_uris:
            raise RegistrationError(
                RegistrationErrorCode.INVALID_CLIENT_METADATA,
                "redirect_uris is required",
            )
        _store._clients[client_info.client_id] = client_info

    async def authorize(
        self,
        client: OAuthClientInformationFull,
        params: AuthorizationParams,
    ) -> str:
        qs = urlencode({
            "client_id": client.client_id,
            "redirect_uri": str(params.redirect_uri),
            "redirect_uri_provided_explicitly": int(params.redirect_uri_provided_explicitly),
            "code_challenge": params.code_challenge,
            "state": params.state or "",
            "scopes": " ".join(params.scopes or ["mcp"]),
        })
        return f"{settings.issuer_url.rstrip('/')}/login?{qs}"

    async def load_authorization_code(
        self,
        client: OAuthClientInformationFull,
        authorization_code: str,
    ) -> AuthorizationCode | None:
        d = _store.peek_auth_code(authorization_code)
        if not d or d["client_id"] != client.client_id:
            return None
        return AuthorizationCode(
            code=authorization_code,
            scopes=d["scopes"],
            expires_at=d["expires_at"],
            client_id=d["client_id"],
            code_challenge=d["code_challenge"],
            redirect_uri=AnyUrl(d["redirect_uri"]),
            redirect_uri_provided_explicitly=d["redirect_uri_provided_explicitly"],
            resource=None,
        )

    async def exchange_authorization_code(
        self,
        client: OAuthClientInformationFull,
        authorization_code: AuthorizationCode,
    ) -> OAuthToken:
        d = _store.pop_auth_code(authorization_code.code)
        if not d:
            raise TokenError(TokenErrorCode.INVALID_GRANT, "Authorization code expired or not found")

        access = secrets.token_urlsafe(32)
        refresh = secrets.token_urlsafe(32)
        _store.put_access_token(access, d["api_key"], client.client_id, d["scopes"])
        _store.put_refresh_token(refresh, d["api_key"], client.client_id, d["scopes"])

        return OAuthToken(
            access_token=access,
            token_type="bearer",
            expires_in=settings.token_expiry_seconds,
            refresh_token=refresh,
        )

    async def load_refresh_token(
        self,
        client: OAuthClientInformationFull,
        refresh_token: str,
    ) -> RefreshToken | None:
        d = _store._refresh_tokens.get(refresh_token)
        if not d or d["client_id"] != client.client_id:
            return None
        return RefreshToken(
            token=refresh_token,
            client_id=d["client_id"],
            scopes=d["scopes"],
            expires_at=None,
        )

    async def exchange_refresh_token(
        self,
        client: OAuthClientInformationFull,
        refresh_token: RefreshToken,
        scopes: list[str],
    ) -> OAuthToken:
        d = _store.pop_refresh_token(refresh_token.token)
        if not d:
            raise TokenError(TokenErrorCode.INVALID_GRANT, "Refresh token not found")

        new_access = secrets.token_urlsafe(32)
        new_refresh = secrets.token_urlsafe(32)
        granted = scopes or d["scopes"]
        _store.put_access_token(new_access, d["api_key"], client.client_id, granted)
        _store.put_refresh_token(new_refresh, d["api_key"], client.client_id, granted)

        return OAuthToken(
            access_token=new_access,
            token_type="bearer",
            expires_in=settings.token_expiry_seconds,
            refresh_token=new_refresh,
        )

    async def load_access_token(self, token: str) -> AccessToken | None:
        d = _store.get_access_token(token)
        if not d:
            return None
        return AccessToken(
            token=token,
            client_id=d["client_id"],
            scopes=d["scopes"],
            expires_at=d["expires_at"],
            resource=None,
        )

    async def revoke_token(self, token: AccessToken | RefreshToken) -> None:
        _store.delete_access_token(token.token)
        _store.delete_refresh_token(token.token)


# ---------------------------------------------------------------------------
# Login page (Starlette routes mounted alongside the MCP SSE app)
# ---------------------------------------------------------------------------

_LOGIN_FORM = """\
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>TeresIA MCP Login</title>
  <style>
    body {{ font-family: system-ui, sans-serif; max-width: 420px; margin: 80px auto; padding: 0 16px; }}
    h1 {{ font-size: 1.4rem; margin-bottom: 4px; }}
    p {{ color: #555; margin-bottom: 24px; font-size: .9rem; }}
    label {{ display: block; margin-bottom: 6px; font-weight: 600; }}
    input[type=password] {{ width: 100%; padding: 8px; box-sizing: border-box; border: 1px solid #ccc; border-radius: 4px; font-size: 1rem; }}
    button {{ margin-top: 16px; padding: 10px 24px; background: #2563eb; color: white; border: none; border-radius: 4px; cursor: pointer; font-size: 1rem; }}
    button:hover {{ background: #1d4ed8; }}
    .error {{ color: #dc2626; margin-top: 12px; }}
  </style>
</head>
<body>
  <h1>TeresIA MCP Server</h1>
  <p>Enter your TeresIA API key to grant access to the MCP client.</p>
  <form method="post">
    <input type="hidden" name="client_id" value="{client_id}">
    <input type="hidden" name="redirect_uri" value="{redirect_uri}">
    <input type="hidden" name="redirect_uri_provided_explicitly" value="{redirect_uri_provided_explicitly}">
    <input type="hidden" name="code_challenge" value="{code_challenge}">
    <input type="hidden" name="state" value="{state}">
    <input type="hidden" name="scopes" value="{scopes}">
    <label for="api_key">API Key</label>
    <input type="password" id="api_key" name="api_key" autofocus required placeholder="your-teresia-api-key">
    {error_html}
    <button type="submit">Authorize</button>
  </form>
</body>
</html>
"""


async def _login_get(request: Request) -> HTMLResponse:
    q = request.query_params
    html = _LOGIN_FORM.format(
        client_id=q.get("client_id", ""),
        redirect_uri=q.get("redirect_uri", ""),
        redirect_uri_provided_explicitly=q.get("redirect_uri_provided_explicitly", "0"),
        code_challenge=q.get("code_challenge", ""),
        state=q.get("state", ""),
        scopes=q.get("scopes", "mcp"),
        error_html="",
    )
    return HTMLResponse(html)


async def _login_post(request: Request) -> HTMLResponse | RedirectResponse:
    form = await request.form()
    api_key = str(form.get("api_key", "")).strip()
    client_id = str(form.get("client_id", ""))
    redirect_uri = str(form.get("redirect_uri", ""))
    rupe = form.get("redirect_uri_provided_explicitly", "0") == "1"
    code_challenge = str(form.get("code_challenge", ""))
    state = str(form.get("state", ""))
    scopes = str(form.get("scopes", "mcp")).split()

    def _redisplay(error: str) -> HTMLResponse:
        html = _LOGIN_FORM.format(
            client_id=client_id,
            redirect_uri=redirect_uri,
            redirect_uri_provided_explicitly=int(rupe),
            code_challenge=code_challenge,
            state=state,
            scopes=" ".join(scopes),
            error_html=f'<p class="error">{error}</p>',
        )
        return HTMLResponse(html, status_code=400)

    if not api_key:
        return _redisplay("API key is required.")

    if not await _validate_teresia_key(api_key):
        return _redisplay("Invalid API key — could not authenticate with TeresIA.")

    code = secrets.token_urlsafe(24)
    _store.put_auth_code(code, {
        "api_key": api_key,
        "client_id": client_id,
        "scopes": scopes,
        "code_challenge": code_challenge,
        "redirect_uri": redirect_uri,
        "redirect_uri_provided_explicitly": rupe,
    })

    callback = construct_redirect_uri(redirect_uri, code=code, state=state or None)
    return RedirectResponse(callback, status_code=302)


async def _login_handler(request: Request) -> HTMLResponse | RedirectResponse:
    if request.method == "GET":
        return await _login_get(request)
    return await _login_post(request)


def login_routes() -> list[Route]:
    return [Route("/login", endpoint=_login_handler, methods=["GET", "POST"])]
