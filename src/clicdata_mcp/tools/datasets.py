"""
MCP Tools — Datasets ClicData

Permet au LLM de rechercher des tables, explorer leur structure,
interroger des valeurs et rafraîchir les données.
"""

from typing import Annotated, Any
import httpx
from fastmcp import FastMCP
from pydantic import Field

from clicdata_mcp.client import clicdata


def register(mcp: FastMCP) -> None:
    """Enregistre tous les tools datasets sur l'instance FastMCP."""

    @mcp.tool()
    async def search_datasets(
        query: Annotated[str | None, Field(description="Terme de recherche dans le nom du dataset")] = None,
        page: Annotated[int, Field(description="Numéro de page (commence à 0)", ge=0)] = 0,
    ) -> dict[str, Any]:
        """
        Liste et recherche des datasets/tables ClicData.
        Retourne les métadonnées (id, nom, colonnes) sans les données.
        Utilise `query` pour filtrer par nom.
        """
        params: dict[str, Any] = {"page": page}
        if query:
            params["name"] = query

        try:
            result = await clicdata.get("/data", params=params)
        except httpx.HTTPStatusError as e:
            return {"error": f"Erreur API ClicData ({e.response.status_code}): {e.response.text}"}

        datasets = result if isinstance(result, list) else result.get("data", result)
        has_more = result.get("has_more_data", False) if isinstance(result, dict) else False

        return {
            "datasets": [
                {
                    "id": d.get("id") or d.get("rec_id"),
                    "name": d.get("name"),
                    "description": d.get("description"),
                    "column_count": len(d.get("columns", [])),
                    "row_count": d.get("row_count") or d.get("rows"),
                    "last_updated": d.get("last_updated") or d.get("modified"),
                }
                for d in datasets
            ],
            "page": page,
            "has_more": has_more,
            "tip": "Utilise `get_dataset_info` avec un id pour voir la liste complète des colonnes.",
        }

    @mcp.tool()
    async def get_dataset_info(
        dataset_id: Annotated[str, Field(description="Identifiant du dataset")],
    ) -> dict[str, Any]:
        """
        Retourne les métadonnées complètes d'un dataset : colonnes, types, nombre de lignes.
        Utile avant d'interroger les données pour connaître les noms exacts des colonnes.
        """
        try:
            result = await clicdata.get(f"/data/{dataset_id}")
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return {"error": f"Dataset '{dataset_id}' introuvable."}
            return {"error": f"Erreur API ({e.response.status_code}): {e.response.text}"}

        columns = result.get("columns", [])
        return {
            "id": result.get("id") or result.get("rec_id"),
            "name": result.get("name"),
            "description": result.get("description"),
            "row_count": result.get("row_count") or result.get("rows"),
            "last_updated": result.get("last_updated") or result.get("modified"),
            "columns": [
                {
                    "name": col.get("name"),
                    "type": col.get("type"),
                    "label": col.get("label") or col.get("display_name"),
                }
                for col in columns
            ],
        }

    @mcp.tool()
    async def query_dataset_data(
        dataset_id: Annotated[str, Field(description="Identifiant du dataset à interroger")],
        columns: Annotated[
            list[str] | None,
            Field(description="Colonnes à retourner. Si absent, toutes les colonnes sont retournées."),
        ] = None,
        filters: Annotated[
            dict[str, Any] | None,
            Field(
                description=(
                    "Filtres à appliquer sous forme de dictionnaire. "
                    "Ex: {\"client\": \"ACME\", \"statut\": \"actif\"}. "
                    "Les valeurs peuvent être des chaînes, nombres, ou listes pour le IN."
                )
            ),
        ] = None,
        date_column: Annotated[
            str | None,
            Field(description="Nom de la colonne de date à utiliser pour le filtre temporel"),
        ] = None,
        date_from: Annotated[
            str | None,
            Field(description="Date de début (format ISO 8601 : YYYY-MM-DD ou YYYY-MM-DDTHH:MM:SS)"),
        ] = None,
        date_to: Annotated[
            str | None,
            Field(description="Date de fin (format ISO 8601 : YYYY-MM-DD ou YYYY-MM-DDTHH:MM:SS)"),
        ] = None,
        limit: Annotated[int, Field(description="Nombre maximum de lignes à retourner", ge=1, le=1000)] = 100,
        page: Annotated[int, Field(description="Numéro de page pour la pagination", ge=0)] = 0,
    ) -> dict[str, Any]:
        """
        Interroge les données d'un dataset avec filtres optionnels.
        Supporte le filtrage par valeurs de colonnes et par plage de dates.
        Retourne les lignes correspondantes avec pagination.
        """
        params: dict[str, Any] = {
            "top": limit,
            "skip": page * limit,
        }

        if columns:
            params["select"] = ",".join(columns)

        # Filtres simples sur les colonnes
        filter_parts: list[str] = []
        if filters:
            for col, val in filters.items():
                if isinstance(val, list):
                    escaped = ", ".join(f"'{v}'" if isinstance(v, str) else str(v) for v in val)
                    filter_parts.append(f"{col} in ({escaped})")
                elif isinstance(val, str):
                    filter_parts.append(f"{col} eq '{val}'")
                else:
                    filter_parts.append(f"{col} eq {val}")

        # Filtre par date
        if date_column and (date_from or date_to):
            if date_from:
                filter_parts.append(f"{date_column} ge '{date_from}'")
            if date_to:
                filter_parts.append(f"{date_column} le '{date_to}'")

        if filter_parts:
            params["filter"] = " and ".join(filter_parts)

        try:
            result = await clicdata.get(f"/data/{dataset_id}/data", params=params)
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return {"error": f"Dataset '{dataset_id}' introuvable."}
            return {"error": f"Erreur API ({e.response.status_code}): {e.response.text}"}

        rows = result if isinstance(result, list) else result.get("data", result)
        has_more = result.get("has_more_data", False) if isinstance(result, dict) else False

        return {
            "dataset_id": dataset_id,
            "row_count": len(rows),
            "page": page,
            "has_more": has_more,
            "rows": rows,
        }

    @mcp.tool()
    async def get_column_values(
        dataset_id: Annotated[str, Field(description="Identifiant du dataset")],
        column_name: Annotated[str, Field(description="Nom de la colonne dont on veut les valeurs distinctes")],
        limit: Annotated[int, Field(description="Nombre maximum de valeurs à retourner", ge=1, le=500)] = 100,
    ) -> dict[str, Any]:
        """
        Retourne les valeurs distinctes d'une colonne d'un dataset.
        Utile pour explorer les valeurs possibles avant de construire un filtre.
        """
        params: dict[str, Any] = {
            "select": column_name,
            "top": limit,
            "distinct": "true",
        }

        try:
            result = await clicdata.get(f"/data/{dataset_id}/data", params=params)
        except httpx.HTTPStatusError as e:
            return {"error": f"Erreur API ({e.response.status_code}): {e.response.text}"}

        rows = result if isinstance(result, list) else result.get("data", result)
        values = [row.get(column_name) for row in rows if column_name in row]

        return {
            "dataset_id": dataset_id,
            "column": column_name,
            "distinct_values": values,
            "count": len(values),
        }

    @mcp.tool()
    async def refresh_dataset(
        dataset_id: Annotated[str, Field(description="Identifiant du dataset à rafraîchir")],
    ) -> dict[str, Any]:
        """
        Déclenche un rafraîchissement manuel d'un dataset.
        Utile pour forcer la mise à jour des données avant une interrogation.
        """
        try:
            result = await clicdata.post(f"/data/{dataset_id}/reload")
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return {"error": f"Dataset '{dataset_id}' introuvable."}
            return {"error": f"Erreur API ({e.response.status_code}): {e.response.text}"}

        return {
            "dataset_id": dataset_id,
            "status": "refresh_triggered",
            "response": result,
        }

    @mcp.tool()
    async def list_dataset_versions(
        dataset_id: Annotated[str, Field(description="Identifiant du dataset")],
    ) -> dict[str, Any]:
        """
        Liste les versions historiques d'un dataset.
        Permet de voir l'historique des mises à jour des données.
        """
        try:
            result = await clicdata.get(f"/data/{dataset_id}/versions")
        except httpx.HTTPStatusError as e:
            return {"error": f"Erreur API ({e.response.status_code}): {e.response.text}"}

        versions = result if isinstance(result, list) else result.get("data", result)
        return {
            "dataset_id": dataset_id,
            "versions": versions,
            "count": len(versions),
        }
