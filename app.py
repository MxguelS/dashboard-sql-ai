"""C.B.D.R—Q.A · dashboard-sql-ai

Dashboard del servidor MCP: galería de gráficas/reportes que la IA crea
con permisos, política activa y auditoría. Ya no es un chat.
"""

import streamlit as st

from modules.config import load_settings
from modules.store import Store
from ui.barra_lateral import render_sidebar
from ui.main_panel import render_main_panel

CSS = """
<style>
  .stApp { background: #09090b; color: #fafafa; }
  section[data-testid="stSidebar"] { background: #0c0c0e; border-right: 1px solid #27272a; }
  div[data-testid="stMetric"] {
    background: #101013; border: 1px solid #27272a; border-radius: 8px;
    padding: 12px 16px;
  }
  .badge {
    display: inline-block; padding: 2px 8px; border-radius: 999px;
    border: 1px solid #3f3f46; font-size: 12px; color: #d4d4d8;
    font-family: ui-monospace, monospace;
  }
  .badge-live { border-color: #e5484d; color: #ff8589; }
  .badge-ok { border-color: #166534; color: #4ade80; }
  .badge-blocked { border-color: #7f1d1d; color: #f87171; }
  .badge-masked { border-color: #713f12; color: #facc15; }
  code, pre { font-family: "JetBrains Mono", ui-monospace, monospace !important; }
</style>
"""


def main() -> None:
    st.set_page_config(
        page_title="C.B.D.R—Q.A · dashboard-sql-ai",
        page_icon="🗄️",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(CSS, unsafe_allow_html=True)
    settings = load_settings()
    store = Store(settings.store_path)
    page = render_sidebar(settings)
    render_main_panel(page, settings, store)


if __name__ == "__main__":
    main()
