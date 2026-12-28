"""Páginas del dashboard: Galería, Permisos y Auditoría.

El detalle de un reporte se abre desde Galería (expander), no es una
página aparte. Sin página de identidad: eso era solo del mockup.
"""

from __future__ import annotations

import base64

import pandas as pd
import streamlit as st

from modules import charts


def _badge(text: str, kind: str = "") -> str:
    return f'<span class="badge {kind}">{text}</span>'


def _render_chart(store, chart: dict, context: str = "galeria") -> None:
    query = store.get_query(chart["query_id"])
    if query is None:
        st.warning("La consulta de origen ya no existe.")
        return
    st.plotly_chart(
        charts.plotly_figure(chart["spec"], query["rows"]),
        use_container_width=True,
        key=f"plot-{context}-{chart['id']}",
    )
    col_sql, col_png = st.columns([3, 1])
    with col_sql, st.expander(f"SQL · {chart['query_id']}"):
        st.code(query["sql"], language="sql")
        st.caption(f"Ejecutada: {query['created_at']} · {query['row_count']} filas")
    with col_png:
        png = base64.b64decode(charts.png_base64(chart["spec"], query["rows"]))
        st.download_button(
            "Exportar PNG", png, file_name=f"{chart['id']}.png",
            mime="image/png", key=f"png-{context}-{chart['id']}",
        )


def _render_report(store, report: dict) -> None:
    st.markdown(f"#### {report['title']}")
    st.caption(f"{report['id']} · actualizado {report['updated_at']}")
    for section in report["sections"]:
        if section["kind"] == "text":
            st.markdown(section["body"])
        elif section["kind"] == "chart":
            chart = store.get_chart(section["chart_id"])
            if chart:
                _render_chart(store, chart, context=report["id"])
        elif section["kind"] == "table":
            query = store.get_query(section["query_id"])
            if query:
                st.dataframe(pd.DataFrame(query["rows"]), use_container_width=True,
                             hide_index=True)
                with st.expander(f"SQL · {query['id']}"):
                    st.code(query["sql"], language="sql")


def page_galeria(settings, store) -> None:
    st.title("Galería")
    st.caption("Lo que la IA ha creado con permisos y dejado fijado aquí.")
    pinned_charts = store.list_charts(pinned_only=True)
    pinned_reports = store.list_reports(pinned_only=True)
    all_reports = store.list_reports()

    col1, col2, col3 = st.columns(3)
    col1.metric("Gráficas fijadas", len(pinned_charts))
    col2.metric("Reportes fijados", len(pinned_reports))
    col3.metric("Reportes totales", len(all_reports))

    if not pinned_charts and not pinned_reports:
        st.info(
            "Todavía no hay nada fijado. Pídele a tu cliente MCP que cree "
            "una gráfica o reporte y lo fije con pin_to_dashboard, o corre "
            "el demo: `python scripts/seed_demo.py`."
        )

    for chart in pinned_charts:
        with st.container(border=True):
            st.markdown(_badge(chart["id"]), unsafe_allow_html=True)
            _render_chart(store, chart)

    for report in pinned_reports:
        with st.container(border=True):
            _render_report(store, report)

    others = [r for r in all_reports if not r["pinned"]]
    if others:
        st.subheader("Reportes sin fijar")
        for report in others:
            with st.expander(f"{report['title']} · {report['updated_at']}"):
                _render_report(store, report)


def page_permisos(settings, store) -> None:
    st.title("Permisos")
    st.caption("La política activa que el servidor MCP impone a la IA.")
    policy = settings.policy
    col1, col2 = st.columns(2)
    col1.metric("Tope de filas", policy.max_rows)
    col2.metric("Timeout de consulta", f"{policy.query_timeout_seconds}s")

    st.subheader("Tablas")
    if policy.allowed_tables:
        st.markdown("Permitidas: " + " ".join(
            _badge(t, "badge-ok") for t in policy.allowed_tables), unsafe_allow_html=True)
    else:
        st.markdown("Permitidas: " + _badge("todas salvo denegadas", "badge-ok"),
                    unsafe_allow_html=True)
    if policy.denied_tables:
        st.markdown("Denegadas: " + " ".join(
            _badge(t, "badge-blocked") for t in policy.denied_tables),
            unsafe_allow_html=True)

    st.subheader("Columnas enmascaradas")
    st.markdown(" ".join(_badge(p, "badge-masked")
                         for p in policy.masked_column_patterns),
                unsafe_allow_html=True)
    st.caption(
        "Patrones: password_hash, api_token y similares quedan fuera del "
        "esquema y de cualquier consulta. SELECT * también está bloqueado."
    )
    st.subheader("Reglas fijas de la v1")
    st.markdown(
        "- Solo lectura: una sentencia `SELECT` validada con parser.\n"
        "- Sin `INTO OUTFILE`, `LOAD_FILE`, `SLEEP` ni funciones peligrosas.\n"
        "- `LIMIT` forzado y sin saltos a otras bases de datos.\n"
        "- La IA nunca ve credenciales ni conecta directo a MySQL."
    )


def page_auditoria(settings, store) -> None:
    st.title("Auditoría")
    st.caption("Todo lo que la IA pidió: permitido y bloqueado.")
    filtro = st.radio(
        "Filtro", ("Todo", "Permitido", "Bloqueado"), horizontal=True,
        label_visibility="collapsed",
    )
    status = {"Todo": None, "Permitido": "ok", "Bloqueado": "blocked"}[filtro]
    entries = store.list_audit(status=status)
    if not entries:
        st.info("Sin registros todavía.")
        return
    for entry in entries:
        kind = "badge-ok" if entry["status"] == "ok" else "badge-blocked"
        label = "permitido" if entry["status"] == "ok" else "bloqueado"
        st.markdown(
            f"{_badge(label, kind)} `{entry['tool']}` · {entry['created_at']}",
            unsafe_allow_html=True,
        )
        st.caption(entry["detail"])
        st.divider()


def render_main_panel(page: str, settings, store) -> None:
    if page == "Permisos":
        page_permisos(settings, store)
    elif page == "Auditoría":
        page_auditoria(settings, store)
    else:
        page_galeria(settings, store)
