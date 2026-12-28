"""Barra lateral: marca, navegación (3 páginas) y estado."""

import streamlit as st

PAGES = ("Galería", "Permisos", "Auditoría")


def render_sidebar(settings) -> str:
    with st.sidebar:
        st.markdown("### C.B.D.R—Q.A")
        st.caption("dashboard-sql-ai · MCP")
        st.markdown(
            '<span class="badge badge-live">● MCP stdio</span> '
            '<span class="badge">solo lectura</span>',
            unsafe_allow_html=True,
        )
        st.divider()
        page = st.radio("Página", PAGES, label_visibility="collapsed")
        st.divider()
        st.caption("MySQL")
        if settings.mysql_configured:
            st.markdown(
                f'<span class="badge badge-ok">conectado</span> '
                f"`{settings.mysql_database}`",
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<span class="badge badge-masked">sin configurar</span>',
                unsafe_allow_html=True,
            )
            st.caption("Define MYSQL_USER y MYSQL_DATABASE (ver .env.example).")
        st.caption(f"Almacén local: `{settings.store_path}`")
    return page
