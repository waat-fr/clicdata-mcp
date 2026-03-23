from fastmcp import FastMCP
from clicdata_mcp.tools import datasets, dataflows, dashboards, admin


def register_all(mcp: FastMCP) -> None:
    """Enregistre tous les tools MCP sur l'instance serveur."""
    datasets.register(mcp)
    dataflows.register(mcp)
    dashboards.register(mcp)
    admin.register(mcp)
