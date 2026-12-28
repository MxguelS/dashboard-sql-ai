import pytest

from modules.config import Settings
from modules.policy import Policy
from modules.service import DashboardService
from modules.store import Store


class FakeAdapter:
    def list_tables(self):
        return ["clientes", "pedidos", "usuarios"]

    def describe_table(self, table):
        return {
            "table": table,
            "columns": [
                {"name": "cliente_id", "type": "int", "nullable": "NO", "col_key": "PRI"},
                {"name": "nombre", "type": "varchar(120)", "nullable": "NO", "col_key": ""},
                {"name": "password_hash", "type": "varchar(255)", "nullable": "NO", "col_key": ""},
            ],
            "relations": [],
        }

    def run_select(self, sql, max_rows):
        rows = [{"mes": "2026-12", "ventas": 100}, {"mes": "2026-11", "ventas": 80}]
        return ["mes", "ventas"], rows[:max_rows]

    def explain(self, sql):
        return [{"id": 1, "table": "pedidos", "rows": 4}]


@pytest.fixture()
def service(tmp_path):
    settings = Settings(
        mysql_user="ro",
        mysql_database="tienda",
        store_path=tmp_path / "dashboard.db",
        policy=Policy(allowed_tables=("clientes", "pedidos")),
    )
    return DashboardService(settings, FakeAdapter(), Store(settings.store_path))


def test_list_tables_filtra_politica(service):
    assert service.list_tables()["tables"] == ["clientes", "pedidos"]


def test_describe_enmascara_sensibles(service):
    info = service.describe_table("clientes")
    assert [c["name"] for c in info["columns"]] == ["cliente_id", "nombre"]
    assert info["masked_columns"] == ["password_hash"]


def test_query_y_auditoria(service):
    ok = service.query_readonly("SELECT mes, ventas FROM pedidos")
    assert ok["ok"] and ok["query_id"].startswith("q_")
    blocked = service.query_readonly("SELECT password_hash FROM clientes")
    assert not blocked["ok"]
    statuses = [e["status"] for e in service.store.list_audit()]
    assert "ok" in statuses and "blocked" in statuses


def test_chart_report_pin(service):
    query = service.query_readonly("SELECT mes, ventas FROM pedidos")
    chart = service.create_chart(query["query_id"], "bar", "mes", "ventas", "Ventas")
    assert chart["ok"] and chart["png_base64"]
    report = service.create_report(
        "Resumen",
        [
            {"kind": "text", "body": "Hola"},
            {"kind": "chart", "chart_id": chart["chart_id"]},
            {"kind": "table", "query_id": query["query_id"]},
        ],
    )
    assert report["ok"]
    assert service.pin_to_dashboard(report["report_id"])["ok"]
    assert service.list_reports()["reports"][0]["pinned"] is True
    assert service.get_report(report["report_id"])["report"]["title"] == "Resumen"


def test_chart_sin_query_real_no_inventa_datos(service):
    assert not service.create_chart("q_inventado", "bar", "mes", "ventas", "X")["ok"]
    query = service.query_readonly("SELECT mes, ventas FROM pedidos")
    assert not service.create_chart(query["query_id"], "bar", "no_existe", "ventas", "X")["ok"]
