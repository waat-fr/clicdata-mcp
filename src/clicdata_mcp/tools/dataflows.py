"""
MCP Tools — Dataflows (Schedules) ClicData

Permet au LLM d'inspecter, surveiller et déclencher les dataflows.
"""

from typing import Annotated, Any
import httpx
from fastmcp import FastMCP
from pydantic import Field

from clicdata_mcp.client import clicdata


def register(mcp: FastMCP) -> None:

    @mcp.tool()
    async def list_dataflows(
        query: Annotated[str | None, Field(description="Terme de recherche dans le nom du dataflow")] = None,
        enabled_only: Annotated[bool, Field(description="Si True, retourne uniquement les dataflows actifs")] = False,
        page: Annotated[int, Field(description="Numéro de page (commence à 0)", ge=0)] = 0,
    ) -> dict[str, Any]:
        """
        Liste tous les dataflows (schedules) ClicData.
        Un dataflow est un pipeline de données planifié (ETL, refresh, import...).
        Retourne : id, nom, récurrence, statut, prochaine exécution.
        """
        params: dict[str, Any] = {"page": page}

        try:
            result = await clicdata.get("/schedule", params=params)
        except httpx.HTTPStatusError as e:
            return {"error": f"Erreur API ({e.response.status_code}): {e.response.text}"}

        flows = result if isinstance(result, list) else result.get("data", result)
        has_more = result.get("has_more_data", False) if isinstance(result, dict) else False

        # Filtrage côté client si l'API ne le supporte pas nativement
        if query:
            q = query.lower()
            flows = [f for f in flows if q in (f.get("name") or "").lower()]

        if enabled_only:
            flows = [f for f in flows if f.get("enabled") or f.get("active")]

        return {
            "dataflows": [
                {
                    "id": f.get("id") or f.get("rec_id"),
                    "name": f.get("name"),
                    "enabled": f.get("enabled") or f.get("active"),
                    "recurrence": f.get("recurrence") or f.get("schedule") or f.get("cron"),
                    "next_run": f.get("next_run") or f.get("next_execution"),
                    "last_status": f.get("last_status") or f.get("status"),
                }
                for f in flows
            ],
            "page": page,
            "has_more": has_more,
            "count": len(flows),
        }

    @mcp.tool()
    async def get_dataflow_info(
        dataflow_id: Annotated[str, Field(description="Identifiant du dataflow")],
    ) -> dict[str, Any]:
        """
        Retourne les détails complets d'un dataflow :
        récurrence, configuration, statut, dernière et prochaine exécution.
        """
        try:
            result = await clicdata.get(f"/schedule/{dataflow_id}")
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return {"error": f"Dataflow '{dataflow_id}' introuvable."}
            return {"error": f"Erreur API ({e.response.status_code}): {e.response.text}"}

        return {
            "id": result.get("id") or result.get("rec_id"),
            "name": result.get("name"),
            "description": result.get("description"),
            "enabled": result.get("enabled") or result.get("active"),
            "recurrence": result.get("recurrence") or result.get("schedule") or result.get("cron"),
            "next_run": result.get("next_run") or result.get("next_execution"),
            "last_run": {
                "started_at": result.get("last_run_start") or result.get("last_execution"),
                "finished_at": result.get("last_run_end") or result.get("last_finished"),
                "status": result.get("last_status") or result.get("status"),
                "error": result.get("last_error") or result.get("error_message"),
            },
            "raw": result,  # Données brutes pour débogage
        }

    @mcp.tool()
    async def get_dataflow_history(
        dataflow_id: Annotated[str, Field(description="Identifiant du dataflow")],
        limit: Annotated[int, Field(description="Nombre d'exécutions à retourner", ge=1, le=100)] = 10,
        status_filter: Annotated[
            str | None,
            Field(description="Filtrer par statut : 'success', 'error', 'running', 'pending'"),
        ] = None,
    ) -> dict[str, Any]:
        """
        Retourne l'historique des exécutions d'un dataflow.
        Utile pour savoir si le dataflow s'est bien exécuté, quand, et combien de temps.
        """
        params: dict[str, Any] = {"top": limit}
        if status_filter:
            params["status"] = status_filter

        try:
            result = await clicdata.get(f"/schedule/{dataflow_id}/history", params=params)
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return {"error": f"Dataflow '{dataflow_id}' introuvable ou historique non disponible."}
            return {"error": f"Erreur API ({e.response.status_code}): {e.response.text}"}

        runs = result if isinstance(result, list) else result.get("data", result)

        return {
            "dataflow_id": dataflow_id,
            "runs": [
                {
                    "run_id": r.get("id") or r.get("run_id"),
                    "started_at": r.get("started_at") or r.get("start_time"),
                    "finished_at": r.get("finished_at") or r.get("end_time"),
                    "status": r.get("status"),
                    "duration_seconds": r.get("duration") or r.get("duration_seconds"),
                    "error_message": r.get("error") or r.get("error_message"),
                }
                for r in runs
            ],
            "count": len(runs),
        }

    @mcp.tool()
    async def get_last_successful_run(
        dataflow_id: Annotated[str, Field(description="Identifiant du dataflow")],
    ) -> dict[str, Any]:
        """
        Retourne la dernière exécution réussie d'un dataflow.
        Répond directement à la question : 'Ce dataflow s'est-il bien exécuté récemment ?'
        """
        params: dict[str, Any] = {"top": 50}

        try:
            result = await clicdata.get(f"/schedule/{dataflow_id}/history", params=params)
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return {"error": f"Dataflow '{dataflow_id}' introuvable."}
            return {"error": f"Erreur API ({e.response.status_code}): {e.response.text}"}

        runs = result if isinstance(result, list) else result.get("data", result)

        successful = [
            r for r in runs
            if (r.get("status") or "").lower() in ("success", "completed", "ok", "done")
        ]

        if not successful:
            return {
                "dataflow_id": dataflow_id,
                "last_successful_run": None,
                "message": "Aucune exécution réussie trouvée dans les 50 dernières exécutions.",
            }

        last = successful[0]
        return {
            "dataflow_id": dataflow_id,
            "last_successful_run": {
                "run_id": last.get("id") or last.get("run_id"),
                "started_at": last.get("started_at") or last.get("start_time"),
                "finished_at": last.get("finished_at") or last.get("end_time"),
                "duration_seconds": last.get("duration") or last.get("duration_seconds"),
            },
        }

    @mcp.tool()
    async def trigger_dataflow(
        dataflow_id: Annotated[str, Field(description="Identifiant du dataflow à relancer")],
    ) -> dict[str, Any]:
        """
        Déclenche manuellement l'exécution d'un dataflow.
        L'exécution est asynchrone : le tool confirme le déclenchement,
        pas la fin d'exécution. Utilise `get_dataflow_history` pour suivre.
        """
        try:
            result = await clicdata.post(f"/schedule/{dataflow_id}/trigger")
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return {"error": f"Dataflow '{dataflow_id}' introuvable."}
            if e.response.status_code == 403:
                return {"error": "Permission refusée pour déclencher ce dataflow."}
            return {"error": f"Erreur API ({e.response.status_code}): {e.response.text}"}

        return {
            "dataflow_id": dataflow_id,
            "status": "triggered",
            "message": "Dataflow déclenché avec succès. Utilise `get_dataflow_history` pour suivre l'exécution.",
            "response": result,
        }

    @mcp.tool()
    async def search_dataflows(
        query: Annotated[str, Field(description="Terme de recherche dans le nom du dataflow")],
    ) -> dict[str, Any]:
        """
        Recherche un dataflow par son nom.
        Retourne tous les dataflows dont le nom contient le terme recherché.
        """
        try:
            result = await clicdata.get("/schedule")
        except httpx.HTTPStatusError as e:
            return {"error": f"Erreur API ({e.response.status_code}): {e.response.text}"}

        flows = result if isinstance(result, list) else result.get("data", result)
        q = query.lower()
        matches = [f for f in flows if q in (f.get("name") or "").lower()]

        return {
            "query": query,
            "matches": [
                {
                    "id": f.get("id") or f.get("rec_id"),
                    "name": f.get("name"),
                    "enabled": f.get("enabled") or f.get("active"),
                    "last_status": f.get("last_status") or f.get("status"),
                    "recurrence": f.get("recurrence") or f.get("schedule") or f.get("cron"),
                }
                for f in matches
            ],
            "count": len(matches),
            "tip": "Utilise l'id avec `get_dataflow_info` ou `trigger_dataflow`.",
        }
