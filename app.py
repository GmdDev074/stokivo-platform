import sys
from pathlib import Path

import streamlit as st

st.set_page_config(page_title="Stokivo — Business, made clearer", page_icon="📦", layout="wide")

# Make the src-layout package importable when Streamlit runs app.py from the repository root.
SRC = Path(__file__).resolve().parent / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from stokivo.config import get_settings
from stokivo.ui.components import render_sidebar, render_topbar
from stokivo.ui.styles import load_styles
from stokivo.pages import dashboard, expenses, inventory, reports, sales, settings

load_styles()
config = get_settings()

PAGES = {
    "Overview": ("⌂", dashboard.render),
    "Inventory": ("▦", inventory.render),
    "Point of sale": ("＋", sales.render),
    "Expenses": ("↗", expenses.render),
    "Reports": ("▤", reports.render),
    "Settings": ("⚙", settings.render),
}

# Until authentication and business selection are implemented, always identify
# this experience as a preview rather than implying that live data is connected.
selected = render_sidebar(PAGES, demo_mode=True)
render_topbar(selected)
PAGES[selected][1](config)
