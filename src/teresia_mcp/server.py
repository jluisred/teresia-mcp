import os
from mcp.server.fastmcp import FastMCP
from teresia_mcp.tools import ontologies, concepts, search, mappings, notes, admin


def _build_mcp() -> FastMCP:
    transport = os.getenv("MCP_TRANSPORT", "stdio")
    use_oauth = transport == "sse" and os.getenv("OAUTH_ENABLED", "false").lower() == "true"

    if use_oauth:
        from mcp.server.auth.settings import AuthSettings, ClientRegistrationOptions
        from pydantic import AnyHttpUrl
        from teresia_mcp.auth import TeresiaOAuthProvider
        from teresia_mcp.config import settings

        issuer = AnyHttpUrl(settings.issuer_url)
        auth_settings = AuthSettings(
            issuer_url=issuer,
            resource_server_url=issuer,
            required_scopes=["mcp"],
            client_registration_options=ClientRegistrationOptions(
                enabled=True,
                valid_scopes=["mcp"],
                default_scopes=["mcp"],
            ),
        )
        mcp = FastMCP(
            "teresia-mcp",
            instructions=(
                "MCP server for TeresIA OntoPortal — browse ontologies, navigate SKOS hierarchies, "
                "search and annotate terminology, explore cross-ontology mappings, and manage discussions."
            ),
            auth_server_provider=TeresiaOAuthProvider(),
            auth=auth_settings,
        )
    else:
        mcp = FastMCP(
            "teresia-mcp",
            instructions=(
                "MCP server for TeresIA OntoPortal — browse ontologies, navigate SKOS hierarchies, "
                "search and annotate terminology, explore cross-ontology mappings, and manage discussions."
            ),
        )

    for _module in [ontologies, concepts, search, mappings, notes, admin]:
        for _fn in _module.TOOLS:
            mcp.tool()(_fn)

    return mcp


mcp = _build_mcp()


def main() -> None:
    transport = os.getenv("MCP_TRANSPORT", "stdio")
    use_oauth = transport == "sse" and os.getenv("OAUTH_ENABLED", "false").lower() == "true"

    if transport == "sse":
        from teresia_mcp.config import settings
        mcp.settings.port = int(os.getenv("MCP_PORT", str(settings.mcp_port)))
        mcp.settings.host = os.getenv("MCP_HOST", settings.mcp_host)

        if use_oauth:
            # Mount the login page alongside the MCP SSE app
            from starlette.applications import Starlette
            from starlette.routing import Mount
            from teresia_mcp.auth import login_routes

            sse_app = mcp.sse_app()
            app = Starlette(routes=[
                *login_routes(),
                Mount("/", app=sse_app),
            ])
            import uvicorn
            uvicorn.run(app, host=mcp.settings.host, port=mcp.settings.port)
            return

    mcp.run(transport=transport)


if __name__ == "__main__":
    main()
