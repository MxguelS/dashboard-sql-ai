"""
Manejo del estado de sesión de Streamlit.
"""

import streamlit as st


# Valores por defecto de toda la sesión
_DEFAULTS = {
    # Chat
    "messages":      [],
    "query_history": [],
    "total_queries": 0,
    "active_sql":    None,
    # Conexión MySQL
    "mysql_host":      "",
    "mysql_user":      "root",
    "mysql_password":  "",
    "mysql_database":  "",
    "mysql_connected": False,
    # IA
    "lm_studio_connected": False,
    "allow_insert": False,
    "allow_alter": False,
}


def init_session_state() -> None:
    """Inicializa las variables de sesión que aún no existen."""
    for key, default in _DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = default