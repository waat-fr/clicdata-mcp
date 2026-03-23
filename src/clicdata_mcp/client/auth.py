import time
import httpx
from clicdata_mcp.config import settings


class TokenCache:
    """Cache en mémoire du token OAuth2 avec gestion d'expiration."""

    def __init__(self) -> None:
        self._token: str | None = None
        self._expires_at: float = 0.0

    def is_valid(self) -> bool:
        # Marge de 30s pour éviter les races conditions
        return self._token is not None and time.time() < (self._expires_at - 30)

    def set(self, token: str, expires_in: int) -> None:
        self._token = token
        self._expires_at = time.time() + expires_in

    def get(self) -> str | None:
        return self._token if self.is_valid() else None


_cache = TokenCache()


async def get_access_token() -> str:
    """Retourne un token OAuth2 valide, en le rafraîchissant si nécessaire."""
    if cached := _cache.get():
        return cached

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{settings.clicdata_base_url}/oauth20/token",
            data={
                "grant_type": "client_credentials",
                "client_id": settings.clicdata_client_id,
                "client_secret": settings.clicdata_client_secret,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=10.0,
        )
        response.raise_for_status()
        data = response.json()

    token = data["access_token"]
    expires_in = int(data.get("expires_in", 3600))
    _cache.set(token, expires_in)
    return token
