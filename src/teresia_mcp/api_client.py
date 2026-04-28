import asyncio
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from teresia_mcp.config import settings


class TeresiaClient:
    def __init__(self):
        self._client = httpx.AsyncClient(
            base_url=settings.teresia_api_url,
            headers={"Authorization": f"apikey token={settings.teresia_api_key}"},
            timeout=30.0,
        )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type(httpx.HTTPStatusError),
        reraise=True,
    )
    async def get(self, path: str, params: dict | None = None) -> dict:
        response = await self._client.get(path, params=params or {})
        if response.status_code == 429:
            await asyncio.sleep(settings.rate_limit_delay_sec)
            response = await self._client.get(path, params=params or {})
        response.raise_for_status()
        return response.json()

    async def post(self, path: str, data: dict | None = None, json: dict | None = None) -> dict:
        response = await self._client.post(path, data=data, json=json)
        response.raise_for_status()
        return response.json()

    async def put(self, path: str, params: dict | None = None) -> dict:
        response = await self._client.put(path, params=params or {})
        response.raise_for_status()
        return response.json()

    async def get_page(self, path: str, page: int = 1, pagesize: int | None = None, params: dict | None = None) -> dict:
        p = {**(params or {}), "page": page, "pagesize": pagesize or settings.default_page_size}
        return await self.get(path, params=p)

    async def get_all(self, path: str, max_items: int | None = None, params: dict | None = None) -> list:
        max_items = max_items or settings.max_items
        pagesize = min(max_items, settings.default_page_size)
        result = await self.get_page(path, page=1, pagesize=pagesize, params=params)
        items = result.get("collection", result) if isinstance(result, dict) else result
        total = result.get("totalCount", len(items)) if isinstance(result, dict) else len(items)
        collected = list(items)
        page = 2
        while len(collected) < min(total, max_items):
            result = await self.get_page(path, page=page, pagesize=pagesize, params=params)
            batch = result.get("collection", result) if isinstance(result, dict) else result
            if not batch:
                break
            collected.extend(batch)
            page += 1
        return collected[:max_items]

    async def close(self):
        await self._client.aclose()


client = TeresiaClient()
