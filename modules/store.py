"""Almacén local SQLite: consultas, gráficas, reportes, pins y auditoría.

Es la memoria compartida entre el servidor MCP (escribe) y el dashboard
Streamlit (lee). Todo lo que la IA crea referencia un query_id ejecutado
y validado por el servidor: no puede inyectar datos de la nada.
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS queries (
    id TEXT PRIMARY KEY,
    sql TEXT NOT NULL,
    columns_json TEXT NOT NULL,
    rows_json TEXT NOT NULL,
    row_count INTEGER NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS charts (
    id TEXT PRIMARY KEY,
    query_id TEXT NOT NULL REFERENCES queries(id),
    spec_json TEXT NOT NULL,
    pinned INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reports (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    sections_json TEXT NOT NULL,
    pinned INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tool TEXT NOT NULL,
    status TEXT NOT NULL,
    detail TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


class Store:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    # -- auditoría -----------------------------------------------------
    def audit(self, tool: str, status: str, detail: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO audit (tool, status, detail, created_at) VALUES (?, ?, ?, ?)",
                (tool, status, detail[:2000], _now()),
            )

    def list_audit(self, limit: int = 200, status: str | None = None) -> list[dict]:
        query = "SELECT * FROM audit"
        params: tuple[Any, ...] = ()
        if status:
            query += " WHERE status = ?"
            params = (status,)
        query += " ORDER BY id DESC LIMIT ?"
        with self._connect() as conn:
            rows = conn.execute(query, (*params, limit)).fetchall()
        return [dict(r) for r in rows]

    # -- consultas -----------------------------------------------------
    def save_query(self, sql: str, columns: list[str], rows: list[dict]) -> str:
        query_id = _new_id("q")
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO queries VALUES (?, ?, ?, ?, ?, ?)",
                (
                    query_id,
                    sql,
                    json.dumps(columns),
                    json.dumps(rows, default=str),
                    len(rows),
                    _now(),
                ),
            )
        return query_id

    def get_query(self, query_id: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM queries WHERE id = ?", (query_id,)
            ).fetchone()
        if row is None:
            return None
        data = dict(row)
        data["columns"] = json.loads(data.pop("columns_json"))
        data["rows"] = json.loads(data.pop("rows_json"))
        return data

    # -- gráficas ------------------------------------------------------
    def save_chart(self, query_id: str, spec: dict) -> str:
        chart_id = _new_id("chart")
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO charts VALUES (?, ?, ?, 0, ?)",
                (chart_id, query_id, json.dumps(spec), _now()),
            )
        return chart_id

    def get_chart(self, chart_id: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM charts WHERE id = ?", (chart_id,)
            ).fetchone()
        return self._chart_row(row) if row else None

    def list_charts(self, pinned_only: bool = False) -> list[dict]:
        query = "SELECT * FROM charts"
        if pinned_only:
            query += " WHERE pinned = 1"
        query += " ORDER BY created_at DESC"
        with self._connect() as conn:
            return [self._chart_row(r) for r in conn.execute(query).fetchall()]

    @staticmethod
    def _chart_row(row: sqlite3.Row) -> dict:
        data = dict(row)
        data["spec"] = json.loads(data.pop("spec_json"))
        data["pinned"] = bool(data["pinned"])
        return data

    # -- reportes ------------------------------------------------------
    def save_report(self, title: str, sections: list[dict]) -> str:
        report_id = _new_id("report")
        now = _now()
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO reports VALUES (?, ?, ?, 0, ?, ?)",
                (report_id, title, json.dumps(sections), now, now),
            )
        return report_id

    def get_report(self, report_id: str) -> dict | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM reports WHERE id = ?", (report_id,)
            ).fetchone()
        return self._report_row(row) if row else None

    def list_reports(self, pinned_only: bool = False) -> list[dict]:
        query = "SELECT * FROM reports"
        if pinned_only:
            query += " WHERE pinned = 1"
        query += " ORDER BY updated_at DESC"
        with self._connect() as conn:
            return [self._report_row(r) for r in conn.execute(query).fetchall()]

    @staticmethod
    def _report_row(row: sqlite3.Row) -> dict:
        data = dict(row)
        data["sections"] = json.loads(data.pop("sections_json"))
        data["pinned"] = bool(data["pinned"])
        return data

    # -- pins ----------------------------------------------------------
    def pin(self, item_id: str) -> str | None:
        """Fija una gráfica o reporte. Devuelve el tipo o None si no existe."""
        with self._connect() as conn:
            for table, kind in (("charts", "chart"), ("reports", "report")):
                cur = conn.execute(
                    f"UPDATE {table} SET pinned = 1 WHERE id = ?", (item_id,)
                )
                if cur.rowcount:
                    return kind
        return None
