"""Lógica de las herramientas MCP, independiente del transporte.

Cada método audita su resultado (permitido o bloqueado). Los errores de
política se devuelven como dict con ok=False para que la IA pueda
corregir, no como excepciones opacas.
"""

from __future__ import annotations

from typing import Any, Protocol

from modules import charts
from modules.config import Settings
from modules.sql_validator import validate_sql
from modules.store import Store


class Adapter(Protocol):
    def list_tables(self) -> list[str]: ...
    def describe_table(self, table: str) -> dict: ...
    def run_select(self, sql: str, max_rows: int) -> tuple[list[str], list[dict]]: ...
    def explain(self, sql: str) -> list[dict]: ...


class DashboardService:
    def __init__(self, settings: Settings, adapter: Adapter, store: Store):
        self.settings = settings
        self.policy = settings.policy
        self.adapter = adapter
        self.store = store

    # -- datos ---------------------------------------------------------
    def list_tables(self) -> dict:
        tables = [t for t in self.adapter.list_tables() if self.policy.table_allowed(t)]
        self.store.audit("list_tables", "ok", f"{len(tables)} tablas visibles")
        return {"ok": True, "tables": tables}

    def describe_table(self, table: str) -> dict:
        if not self.policy.table_allowed(table):
            self.store.audit("describe_table", "blocked", f"tabla no permitida: {table}")
            return {"ok": False, "error": f"Tabla no permitida: {table}"}
        info = self.adapter.describe_table(table)
        visible, masked = [], []
        for col in info["columns"]:
            (masked if self.policy.column_masked(col["name"]) else visible).append(col)
        self.store.audit("describe_table", "ok", table)
        return {
            "ok": True,
            "table": table,
            "columns": visible,
            "masked_columns": [c["name"] for c in masked],
            "relations": info["relations"],
        }

    def query_readonly(self, sql: str) -> dict:
        result = validate_sql(sql, self.policy)
        if not result.ok:
            self.store.audit("query_readonly", "blocked", f"{result.reason} :: {sql[:300]}")
            return {"ok": False, "error": result.reason}
        columns, rows = self.adapter.run_select(result.sql, self.policy.max_rows)
        # Defensa extra: ninguna columna enmascarada sale aunque el SQL
        # la alias-e; el validador ya rechaza el nombre real.
        rows = [
            {k: v for k, v in row.items() if not self.policy.column_masked(k)}
            for row in rows
        ]
        columns = [c for c in columns if not self.policy.column_masked(c)]
        query_id = self.store.save_query(result.sql, columns, rows)
        self.store.audit(
            "query_readonly", "ok", f"{query_id} · {len(rows)} filas · {result.sql[:200]}"
        )
        return {
            "ok": True,
            "query_id": query_id,
            "sql": result.sql,
            "columns": columns,
            "rows": rows,
            "row_count": len(rows),
        }

    def explain_query(self, sql: str) -> dict:
        result = validate_sql(sql, self.policy)
        if not result.ok:
            self.store.audit("explain_query", "blocked", result.reason)
            return {"ok": False, "error": result.reason}
        plan = self.adapter.explain(result.sql)
        self.store.audit("explain_query", "ok", result.sql[:200])
        return {"ok": True, "sql": result.sql, "plan": plan}

    # -- creación ------------------------------------------------------
    def create_chart(
        self, query_id: str, chart_type: str, x: str | None, y: str | None,
        title: str,
    ) -> dict:
        query = self.store.get_query(query_id)
        if query is None:
            self.store.audit("create_chart", "blocked", f"query_id desconocido: {query_id}")
            return {"ok": False, "error": f"query_id desconocido: {query_id}"}
        try:
            spec = charts.validate_spec(
                {"type": chart_type, "x": x, "y": y, "title": title}, query["columns"]
            )
        except ValueError as exc:
            self.store.audit("create_chart", "blocked", str(exc))
            return {"ok": False, "error": str(exc)}
        chart_id = self.store.save_chart(query_id, spec)
        self.store.audit("create_chart", "ok", f"{chart_id} desde {query_id}")
        return {
            "ok": True,
            "chart_id": chart_id,
            "spec": spec,
            "png_base64": charts.png_base64(spec, query["rows"]),
        }

    def create_report(self, title: str, sections: list[dict[str, Any]]) -> dict:
        clean: list[dict] = []
        for section in sections:
            kind = section.get("kind", "text")
            if kind == "text":
                clean.append({"kind": "text", "body": str(section.get("body", ""))[:8000]})
            elif kind == "chart":
                chart = self.store.get_chart(str(section.get("chart_id", "")))
                if chart is None:
                    return self._blocked_report(f"chart_id desconocido: {section.get('chart_id')}")
                clean.append({"kind": "chart", "chart_id": chart["id"]})
            elif kind == "table":
                query = self.store.get_query(str(section.get("query_id", "")))
                if query is None:
                    return self._blocked_report(f"query_id desconocido: {section.get('query_id')}")
                clean.append({"kind": "table", "query_id": query["id"]})
            else:
                return self._blocked_report(f"Tipo de sección no soportado: {kind}")
        report_id = self.store.save_report(str(title)[:200], clean)
        self.store.audit("create_report", "ok", f"{report_id} · {title[:120]}")
        return {"ok": True, "report_id": report_id, "title": title, "sections": clean}

    def _blocked_report(self, reason: str) -> dict:
        self.store.audit("create_report", "blocked", reason)
        return {"ok": False, "error": reason}

    def pin_to_dashboard(self, item_id: str) -> dict:
        kind = self.store.pin(item_id)
        if kind is None:
            self.store.audit("pin_to_dashboard", "blocked", f"id desconocido: {item_id}")
            return {"ok": False, "error": f"id desconocido: {item_id}"}
        self.store.audit("pin_to_dashboard", "ok", f"{kind} {item_id}")
        return {"ok": True, "pinned": item_id, "kind": kind}

    def list_reports(self) -> dict:
        reports = self.store.list_reports()
        return {
            "ok": True,
            "reports": [
                {"id": r["id"], "title": r["title"], "pinned": r["pinned"],
                 "updated_at": r["updated_at"]}
                for r in reports
            ],
        }

    def get_report(self, report_id: str) -> dict:
        report = self.store.get_report(report_id)
        if report is None:
            return {"ok": False, "error": f"report_id desconocido: {report_id}"}
        return {"ok": True, "report": report}
