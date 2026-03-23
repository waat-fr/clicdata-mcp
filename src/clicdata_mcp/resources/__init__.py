"""MCP Resources — Contexte statique/dynamique exposé au LLM"""

from typing import Any
import httpx
from fastmcp import FastMCP

from clicdata_mcp.client import clicdata


def register_all(mcp: FastMCP) -> None:

    @mcp.resource("clicdata://datasets")
    async def datasets_list() -> str:
        """
        Liste complète des datasets disponibles dans ClicData.
        Utilise cette ressource pour avoir un aperçu global avant d'utiliser les tools.
        """
        try:
            result = await clicdata.get("/data")
        except httpx.HTTPStatusError:
            return "Impossible de récupérer la liste des datasets."

        items = result if isinstance(result, list) else result.get("data", result)
        lines = [f"# Datasets ClicData ({len(items)} total)\n"]
        for d in items:
            name = d.get("name", "?")
            did = d.get("id") or d.get("rec_id", "?")
            rows = d.get("row_count") or d.get("rows", "?")
            lines.append(f"- [{did}] {name} — {rows} lignes")
        return "\n".join(lines)

    @mcp.resource("clicdata://dataflows")
    async def dataflows_list() -> str:
        """
        Liste des dataflows avec leur statut courant.
        Utilise cette ressource pour avoir une vue d'ensemble des pipelines actifs.
        """
        try:
            result = await clicdata.get("/schedule")
        except httpx.HTTPStatusError:
            return "Impossible de récupérer la liste des dataflows."

        items = result if isinstance(result, list) else result.get("data", result)
        lines = [f"# Dataflows ClicData ({len(items)} total)\n"]
        for f in items:
            name = f.get("name", "?")
            fid = f.get("id") or f.get("rec_id", "?")
            status = f.get("last_status") or f.get("status", "?")
            enabled = "✓" if (f.get("enabled") or f.get("active")) else "✗"
            recurrence = f.get("recurrence") or f.get("schedule") or f.get("cron", "?")
            lines.append(f"- [{fid}] {name} | actif: {enabled} | statut: {status} | récurrence: {recurrence}")
        return "\n".join(lines)
