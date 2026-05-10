"""
Panel lateral de C.B.D.R-Q.A
"""

import streamlit as st
from modules.database import test_mysql_connection, get_tables_list
from modules.lm_estudio import test_lm_studio_connection
from modules.config import LM_STUDIO_API_URL, LM_STUDIO_MODEL


def render_sidebar() -> None:
    with st.sidebar:

        # ── Cabecera ──────────────────────────────────────────────────────────
        st.title("C.B.D.R — Q.A")
        st.caption("Consultas basadas en datos con respuestas automáticas · powered by LM Studio")
        st.divider()

        # ── MySQL ─────────────────────────────────────────────────────────────
        mysql_open = not st.session_state.get("mysql_connected", False)
        with st.expander("Conexión MySQL", expanded=mysql_open):

            st.session_state.mysql_host     = st.text_input("Host",          value=st.session_state.mysql_host,     placeholder="localhost")
            st.session_state.mysql_user     = st.text_input("Usuario",       value=st.session_state.mysql_user)
            st.session_state.mysql_password = st.text_input("Contraseña",    value=st.session_state.mysql_password,  type="password")
            st.session_state.mysql_database = st.text_input("Base de datos", value=st.session_state.mysql_database,  placeholder="mi_base")

            if st.button("Conectar", type="primary", use_container_width=True):
                if not st.session_state.mysql_database:
                    st.warning("Especifica el nombre de la base de datos.")
                else:
                    with st.spinner("Conectando..."):
                        ok, msg = test_mysql_connection(
                            st.session_state.mysql_host,
                            st.session_state.mysql_user,
                            st.session_state.mysql_password,
                            st.session_state.mysql_database,
                        )
                    st.session_state.mysql_connected = ok
                    if ok:
                        st.toast("Conexión MySQL exitosa")
                    else:
                        st.error(msg)

        # ── LM Studio ─────────────────────────────────────────────────────────
        with st.expander("LM Studio", expanded=False):
            st.caption(f"Modelo: `{LM_STUDIO_MODEL}`")
            st.caption(f"Endpoint: `{LM_STUDIO_API_URL}`")

            if st.button("Probar conexión", use_container_width=True):
                with st.spinner("Llamando al modelo..."):
                    ok, msg = test_lm_studio_connection()
                st.session_state.lm_studio_connected = ok
                if ok:
                    st.toast("Modelo lista para procesar")
                else:
                    st.error(msg)

        # ── Permisos IA ────────────────────────────────────────────────────
        st.divider()
        st.subheader("Permisos IA")
        st.checkbox("Permitir INSERT", value=st.session_state.allow_insert, key="allow_insert")
        st.checkbox("Permitir ALTER", value=st.session_state.allow_alter, key="allow_alter")

        # ── Tablas (solo si hay conexión) ─────────────────────────────────────
        if st.session_state.get("mysql_connected"):
            st.divider()
            st.subheader("Esquema de datos")

            tables = get_tables_list(
                st.session_state.mysql_host,
                st.session_state.mysql_user,
                st.session_state.mysql_password,
                st.session_state.mysql_database,
            )

            if tables:
                selected = st.selectbox("Explorar tabla:", ["—"] + tables)
                if selected != "—":
                    st.info(f"Tabla `{selected}` lista para consultas.")
            else:
                st.caption("No se encontraron tablas.")

        # ── Estado y acciones ─────────────────────────────────────────────────
        st.divider()

        col1, col2 = st.columns(2)
        col1.metric("DB", "✓" if st.session_state.get("mysql_connected")     else "✗")
        col2.metric("IA", "✓" if st.session_state.get("lm_studio_connected") else "✗")

        st.metric("Consultas", st.session_state.get("total_queries", 0))

        if st.button("Reiniciar chat", use_container_width=True, help="Borra el historial de esta sesión"):
            st.session_state.messages = []
            st.toast("Historial limpiado.")
            st.rerun()