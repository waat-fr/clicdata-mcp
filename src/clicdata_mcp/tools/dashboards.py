"""MCP Tools — Dashboards & Rapports ClicData"""

from typing import Annotated, Any
import httpx
from fastmcp import FastMCP
from pydantic import Field

from clicdata_mcp.client import clicdata


def register(mcp: FastMCP) -> None:

    @mcp.tool()
    async def list_dashboards(
        query: Annotated[str | None, Field(description="Terme de recherche dans le nom du dashboard")] = None,
        page: Annotated[int, Field(description="Numéro de page", ge=0)] = 0,
    ) -> dict[str, Any]:
        """Liste les dashboards ClicData disponibles."""
        params: dict[str, Any] = {"page": page}

        try:
            result = await clicdata.get("/dashboard", params=params)
        except httpx.HTTPStatusError as e:
            return {"error": f"Erreur API ({e.response.status_code}): {e.response.text}"}

        items = result if isinstance(result, list) else result.get("data", result)
        has_more = result.get("has_more_data", False) if isinstance(result, dict) else False

        if query:
            q = query.lower()
            items = [d for d in items if q in (d.get("name") or "").lower()]

        return {
            "dashboards": [
                {
                    "id": d.get("id") or d.get("rec_id"),
                    "name": d.get("name"),
                    "description": d.get("description"),
                    "modified": d.get("modified") or d.get("last_updated"),
                }
                for d in items
            ],
            "page": page,
            "has_more": has_more,
            "count": len(items),
        }

    @mcp.tool()
    async def get_dashboard_info(
        dashboard_id: Annotated[str, Field(description="Identifiant du dashboard")],
    ) -> dict[str, Any]:
        """Retourne les détails d'un dashboard (widgets, datasets associés, partages)."""
        try:
            result = await clicdata.get(f"/dashboard/{dashboard_id}")
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return {"error": f"Dashboard '{dashboard_id}' introuvable."}
            return {"error": f"Erreur API ({e.response.status_code}): {e.response.text}"}

        return result
