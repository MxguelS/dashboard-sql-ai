"""
Panel principal de C.B.D.R-Q.A — chat y pipeline de consultas.
"""

import traceback
from datetime import datetime

import streamlit as st

from modules.config import logger
from modules.database import execute_sql_query
from modules.esquema_extraccion import get_schema_as_create_statements
from modules.lm_estudio import generate_sql_fallback, generate_sql_with_onesql
from modules.sql_validator import is_sql_safe


# ── Pipeline ──────────────────────────────────────────────────────────────────

def process_user_query(user_question: str) -> dict:
    """
    Ejecuta el pipeline completo:
    esquema → generación SQL → validación → ejecución.
    Retorna un dict con success, message, sql y df.
    """
    if not st.session_state.get("mysql_connected") or not st.session_state.get("lm_studio_connected"):
        return {
            "success": False,
            "message": "Conecta MySQL y el modelo AI desde el panel lateral antes de consultar.",
            "sql": None,
            "df": None,
        }

    try:
        # 1. Esquema
        schema = get_schema_as_create_statements(
            st.session_state.mysql_host,
            st.session_state.mysql_user,
            st.session_state.mysql_password,
            st.session_state.mysql_database,
        )

        # 2. Generación SQL (OneSQL con fallback)
        allowed_verbs = {"SELECT"}
        if st.session_state.get("allow_insert"):
            allowed_verbs.add("INSERT")
        if st.session_state.get("allow_alter"):
            allowed_verbs.add("ALTER")

        ok, sql, err = generate_sql_with_onesql(user_question, schema, allowed_verbs)
        if not ok:
            logger.warning("El asistente falló, usando fallback.")
            ok, sql, err = generate_sql_fallback(user_question, schema, allowed_verbs)

        if not ok or not sql:
            return {"success": False, "message": err or "No se pudo generar una consulta válida.", "sql": sql, "df": None}

        # 3. Validación de seguridad
        safe, result = is_sql_safe(sql, allowed_statements=allowed_verbs)
        if not safe:
            return {"success": False, "message": f"Consulta bloqueada por seguridad: {result}", "sql": sql, "df": None}

        validated_sql = result

        # 4. Ejecución
        ok, df, exec_msg = execute_sql_query(
            validated_sql,
            st.session_state.mysql_host,
            st.session_state.mysql_user,
            st.session_state.mysql_password,
            st.session_state.mysql_database,
        )

        if not ok:
            return {"success": False, "message": exec_msg, "sql": validated_sql, "df": None}

        return {
            "success": True,
            "message": exec_msg,
            "sql": validated_sql,
            "df": df,
        }

    except Exception as e:
        logger.error(traceback.format_exc())
        return {"success": False, "message": f"Error inesperado: {e}", "sql": None, "df": None}


# ── Componentes UI ────────────────────────────────────────────────────────────

def _show_assistant_message(msg: dict) -> None:
    """Renderiza un mensaje del asistente desde el historial."""
    with st.chat_message("assistant", avatar="🤖"):
        if msg.get("error"):
            st.error(msg["content"])
        else:
            st.markdown(msg["content"])

        if msg.get("sql"):
            with st.expander("Ver SQL generado"):
                st.code(msg["sql"], language="sql")

        if msg.get("df") is not None:
            st.dataframe(msg["df"], use_container_width=True, hide_index=True)

        if msg.get("time"):
            st.caption(msg["time"])


# ── Panel principal ───────────────────────────────────────────────────────────

def render_main_panel() -> None:

    st.title("C.B.D.R — Q.A")
    st.caption("Escribe en lenguaje natural lo que necesitas saber de tu base de datos.")
    st.divider()

    # Historial de mensajes
    for msg in st.session_state.messages:
        if msg["role"] == "usuario":
            with st.chat_message("usuario", avatar="👤"):
                st.markdown(msg["content"])
                if msg.get("time"):
                    st.caption(msg["time"])
        else:
            _show_assistant_message(msg)

    # Input
    if prompt := st.chat_input("Ej: ¿Cuáles son los 5 productos más vendidos?"):

        now = datetime.now().strftime("%I:%M %p")

        # Mensaje del usuario
        st.session_state.messages.append({"role": "usuario", "content": prompt, "time": now})
        with st.chat_message("usuario", avatar="👤"):
            st.markdown(prompt)
            st.caption(now)

        # Respuesta del asistente
        with st.chat_message("assistant", avatar="🤖"):
            with st.status("Generando consulta SQL...", expanded=True) as status:
                result = process_user_query(prompt)
                label  = "Consulta completada" if result["success"] else "Hubo un problema"
                state  = "complete"             if result["success"] else "error"
                status.update(label=label, state=state, expanded=False)

            if result["success"]:
                st.markdown(result["message"])
                if result["sql"]:
                    with st.expander("Ver SQL generado"):
                        st.code(result["sql"], language="sql")
                if result["df"] is not None:
                    st.dataframe(result["df"], use_container_width=True, hide_index=True)
            else:
                st.error(result["message"])
                if result["sql"]:
                    with st.expander("Ver SQL fallido"):
                        st.code(result["sql"], language="sql")

            st.caption(now)

        # Guardar en historial
        st.session_state.messages.append({
            "role":    "assistant",
            "content": result["message"],
            "sql":     result["sql"],
            "df":      result["df"],
            "error":   not result["success"],
            "time":    now,
        })
        st.session_state.total_queries += 1
        st.rerun()