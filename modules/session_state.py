"""Estado de sesión del dashboard (ya no hay chat)."""

import streamlit as st

_DEFAULTS = {"page": "Galería"}


def init_session_state() -> None:
    for key, default in _DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = default
