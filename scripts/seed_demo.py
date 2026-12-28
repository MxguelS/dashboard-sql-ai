"""Puebla el almacén local con datos demo para ver el dashboard.

No necesita MySQL: simula consultas ya ejecutadas y validadas, crea
gráficas y un reporte fijados, y deja registros de auditoría
(incluido un intento bloqueado).

Uso: python scripts/seed_demo.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from modules.config import load_settings
from modules.service import DashboardService
from modules.store import Store


class _NoDatabase:
    """El seed no consulta MySQL; solo usa el almacén y la creación."""

    def list_tables(self):
        return []

    def describe_table(self, table):
        return {"table": table, "columns": [], "relations": []}

    def run_select(self, sql, max_rows):
        return [], []

    def explain(self, sql):
        return []


def main() -> None:
    settings = load_settings()
    store = Store(settings.store_path)
    service = DashboardService(settings, _NoDatabase(), store)

    ventas = store.save_query(
        "SELECT DATE_FORMAT(fecha, '%Y-%m') AS mes, SUM(total) AS ventas "
        "FROM pedidos GROUP BY mes ORDER BY mes LIMIT 500",
        ["mes", "ventas"],
        [
            {"mes": "2026-07", "ventas": 12400},
            {"mes": "2026-08", "ventas": 15820},
            {"mes": "2026-09", "ventas": 14110},
            {"mes": "2026-10", "ventas": 18930},
            {"mes": "2026-11", "ventas": 21450},
            {"mes": "2026-12", "ventas": 26780},
        ],
    )
    categorias = store.save_query(
        "SELECT categoria, SUM(cantidad) AS unidades FROM pedido_items "
        "JOIN productos USING (producto_id) GROUP BY categoria LIMIT 500",
        ["categoria", "unidades"],
        [
            {"categoria": "Audio", "unidades": 342},
            {"categoria": "Gaming", "unidades": 517},
            {"categoria": "Hogar", "unidades": 208},
            {"categoria": "Deporte", "unidades": 164},
        ],
    )

    chart = service.create_chart(ventas, "bar", "mes", "ventas", "Ventas por mes")
    service.pin_to_dashboard(chart["chart_id"])
    pie = service.create_chart(
        categorias, "pie", "categoria", "unidades", "Unidades por categoría"
    )
    report = service.create_report(
        "Resumen de ventas H2 2026",
        [
            {"kind": "text",
             "body": "Las ventas crecieron de forma sostenida en el segundo "
                     "semestre, con diciembre como mes más fuerte."},
            {"kind": "chart", "chart_id": chart["chart_id"]},
            {"kind": "chart", "chart_id": pie["chart_id"]},
            {"kind": "table", "query_id": ventas},
        ],
    )
    service.pin_to_dashboard(report["report_id"])
    store.audit(
        "query_readonly", "blocked",
        "Columna protegida por la política: password_hash :: "
        "SELECT password_hash FROM usuarios",
    )
    print(f"Demo lista en {settings.store_path}")
    print("Abre el dashboard: streamlit run app.py")


if __name__ == "__main__":
    main()
