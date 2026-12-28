"""Servidor MCP por stdio: el portero entre la IA y MySQL.

Uso:  python mcp_server.py
El cliente (Claude Desktop, Cursor, ...) lo lanza como subproceso y
habla MCP por stdin/stdout. Las credenciales viven solo en el entorno
de este proceso; la IA solo ve herramientas con permisos acotados.
"""

from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP

from modules.config import load_settings
from modules.database import MySQLAdapter
from modules.service import DashboardService
from modules.store import Store

settings = load_settings()
service = DashboardService(
    settings, MySQLAdapter(settings), Store(settings.store_path)
)

mcp = FastMCP("dashboard-sql-ai")


@mcp.tool()
def list_tables() -> dict:
    """Lista las tablas que la política permite ver."""
    return service.list_tables()


@mcp.tool()
def describe_table(table: str) -> dict:
    """Columnas visibles y relaciones de una tabla permitida."""
    return service.describe_table(table)


@mcp.tool()
def query_readonly(sql: str) -> dict:
    """Ejecuta un SELECT validado y devuelve filas + query_id trazable."""
    return service.query_readonly(sql)


@mcp.tool()
def explain_query(sql: str) -> dict:
    """Plan de ejecución de un SELECT validado, sin ejecutarlo."""
    return service.explain_query(sql)


@mcp.tool()
def create_chart(
    query_id: str, chart_type: str, x: str | None, y: str | None, title: str
) -> dict:
    """Crea una gráfica (bar|line|pie|kpi) desde un query_id ejecutado.

    Devuelve chart_id y el PNG en base64; la versión interactiva vive
    en el dashboard.
    """
    return service.create_chart(query_id, chart_type, x, y, title)


@mcp.tool()
def create_report(title: str, sections: list[dict[str, Any]]) -> dict:
    """Crea un reporte con secciones text/chart/table referenciadas.

    Ejemplo de secciones: [{"kind": "text", "body": "..."},
    {"kind": "chart", "chart_id": "chart_..."},
    {"kind": "table", "query_id": "q_..."}]
    """
    return service.create_report(title, sections)


@mcp.tool()
def pin_to_dashboard(item_id: str) -> dict:
    """Fija una gráfica o reporte como widget del dashboard."""
    return service.pin_to_dashboard(item_id)


@mcp.tool()
def list_reports() -> dict:
    """Lista los reportes creados."""
    return service.list_reports()


@mcp.tool()
def get_report(report_id: str) -> dict:
    """Devuelve un reporte completo con sus secciones."""
    return service.get_report(report_id)


if __name__ == "__main__":
    mcp.run(transport="stdio")
