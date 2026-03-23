from typing import Any
import httpx
from clicdata_mcp.client.auth import get_access_token
from clicdata_mcp.config import settings


class ClicDataClient:
    """Client HTTP async pour l'API ClicData avec auth OAuth2 automatique."""

    def __init__(self) -> None:
        self._client = httpx.AsyncClient(
            base_url=settings.clicdata_base_url,
            timeout=30.0,
        )

    async def _headers(self) -> dict[str, str]:
        token = await get_access_token()
        return {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        }

    async def get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        headers = await self._headers()
        response = await self._client.get(path, headers=headers, params=params)
        response.raise_for_status()
        return response.json()

    async def post(self, path: str, json: dict[str, Any] | None = None) -> Any:
        headers = await self._headers()
        response = await self._client.post(path, headers=headers, json=json)
        response.raise_for_status()
        return response.json()

    async def delete(self, path: str, json: dict[str, Any] | None = None) -> Any:
        headers = await self._headers()
        response = await self._client.delete(path, headers=headers, json=json)
        response.raise_for_status()
        return response.json()

    async def aclose(self) -> None:
        await self._client.aclose()


# Instance partagée (singleton)
clicdata = ClicDataClient()
