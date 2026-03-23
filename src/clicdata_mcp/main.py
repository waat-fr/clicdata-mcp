"""
ClicData MCP Server

Serveur MCP pour la plateforme BI ClicData.
Expose des tools pour explorer les datasets, interroger les données
et piloter les dataflows.

Transport : Streamable HTTP (standard MCP moderne)
Auth MCP  : Bearer token via MCP_AUTH_TOKEN (optionnel en dev, requis en prod)
"""

import contextlib
import logging
from collections.abc import AsyncIterator

from fastmcp import FastMCP
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from clicdata_mcp.client.http import clicdata
from clicdata_mcp.config import settings
from clicdata_mcp.resources import register_all as register_resources
from clicdata_mcp.tools import register_all as register_tools

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("clicdata-mcp")


@contextlib.asynccontextmanager
async def lifespan(_: FastMCP) -> AsyncIterator[None]:
    logger.info("ClicData MCP Server démarré")
    yield
    await clicdata.aclose()
    logger.info("ClicData MCP Server arrêté")


mcp = FastMCP(
    name="ClicData MCP",
    instructions=(
        "Serveur MCP pour la plateforme BI ClicData. "
        "Tu peux explorer des datasets, interroger des données avec filtres et dates, "
        "inspecter et déclencher des dataflows (pipelines ETL). "
        "Commence par `search_datasets` ou `search_dataflows` si tu ne connais pas l'id exact. "
        "Utilise `get_dataset_info` pour connaître les colonnes disponibles avant de requêter des données."
    ),
    lifespan=lifespan,
)

register_tools(mcp)
register_resources(mcp)


class BearerAuthMiddleware(BaseHTTPMiddleware):
    """Vérifie le Bearer token si MCP_AUTH_TOKEN est configuré."""

    async def dispatch(self, request: Request, call_next) -> Response:
        # Bypass pour health check
        if request.url.path == "/health":
            return await call_next(request)

        if settings.mcp_auth_token:
            auth = request.headers.get("Authorization", "")
            if not auth.startswith("Bearer ") or auth[7:] != settings.mcp_auth_token:
                return Response(
                    content='{"error": "Unauthorized"}',
                    status_code=401,
                    media_type="application/json",
                )

        return await call_next(request)


def build_app():
    """Construit l'app ASGI avec middleware auth pour déploiement HTTP."""
    app = mcp.http_app(path="/mcp")
    app.add_middleware(BearerAuthMiddleware)
    return app


def main():
    import uvicorn

    app = build_app()
    uvicorn.run(
        app,
        host=settings.mcp_host,
        port=settings.mcp_port,
        log_level="info",
    )


if __name__ == "__main__":
    main()
