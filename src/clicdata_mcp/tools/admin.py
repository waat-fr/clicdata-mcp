"""MCP Tools — Administration & Connexions ClicData"""

from typing import Annotated, Any
import httpx
from fastmcp import FastMCP
from pydantic import Field

from clicdata_mcp.client import clicdata


def register(mcp: FastMCP) -> None:

    @mcp.tool()
    async def get_account_info() -> dict[str, Any]:
        """
        Retourne les informations du compte ClicData :
        usage, limites, métriques globales.
        """
        try:
            result = await clicdata.get("/account")
        except httpx.HTTPStatusError as e:
            return {"error": f"Erreur API ({e.response.status_code}): {e.response.text}"}
        return result

    @mcp.tool()
    async def list_connections(
        query: Annotated[str | None, Field(description="Terme de recherche dans le nom de la connexion")] = None,
    ) -> dict[str, Any]:
        """
        Liste les connexions/connecteurs configurés dans ClicData.
        Permet de savoir quelles sources de données sont disponibles.
        """
        try:
            result = await clicdata.get("/connection")
        except httpx.HTTPStatusError as e:
            return {"error": f"Erreur API ({e.response.status_code}): {e.response.text}"}

        items = result if isinstance(result, list) else result.get("data", result)

        if query:
            q = query.lower()
            items = [c for c in items if q in (c.get("name") or "").lower()]

        return {
            "connections": [
                {
                    "id": c.get("id") or c.get("rec_id"),
                    "name": c.get("name"),
                    "type": c.get("type") or c.get("connector_type"),
                    "status": c.get("status"),
                }
                for c in items
            ],
            "count": len(items),
        }

    @mcp.tool()
    async def list_users(
        page: Annotated[int, Field(description="Numéro de page", ge=0)] = 0,
    ) -> dict[str, Any]:
        """Liste les utilisateurs du compte ClicData."""
        try:
            result = await clicdata.get("/account/activity/users", params={"page": page})
        except httpx.HTTPStatusError as e:
            return {"error": f"Erreur API ({e.response.status_code}): {e.response.text}"}

        items = result if isinstance(result, list) else result.get("data", result)

        return {
            "users": items,
            "page": page,
            "count": len(items),
        }
