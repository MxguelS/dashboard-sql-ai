"""Extracción de esquema visible para la IA, filtrada por la política.

A diferencia de la versión anterior no se mandan filas de ejemplo ni
columnas sensibles: la IA solo ve nombres, tipos y relaciones de lo
que tiene permitido.
"""

from __future__ import annotations

from modules.policy import Policy


def visible_tables(adapter, policy: Policy) -> list[str]:
    return [t for t in adapter.list_tables() if policy.table_allowed(t)]


def visible_schema(adapter, policy: Policy, table: str) -> dict:
    info = adapter.describe_table(table)
    visible = [c for c in info["columns"] if not policy.column_masked(c["name"])]
    masked = [c["name"] for c in info["columns"] if policy.column_masked(c["name"])]
    return {
        "table": table,
        "columns": visible,
        "masked_columns": masked,
        "relations": info["relations"],
    }
