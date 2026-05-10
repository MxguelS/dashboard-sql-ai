"""
C.B.D.R-Q.A — Consultas Basadas en Datos con Respuestas Automáticas
Stack : Python · Streamlit · MySQL · LM Studio
Model : OneSQL-v0.1-Qwen-1.5B (Text-to-SQL)
"""

import streamlit as st
from modules.session_state import init_session_state
from ui.barra_lateral import render_sidebar
from ui.main_panel import render_main_panel


def main() -> None:
    # set_page_config SIEMPRE debe ser lo primero
    st.set_page_config(
        page_title="C.B.D.R — Q.A",
        page_icon="🗄️",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    init_session_state()

    render_sidebar()   # st.sidebar lo gestiona internamente
    render_main_panel()


if __name__ == "__main__":
    main()