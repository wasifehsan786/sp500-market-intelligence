"""S&P 500 Market Intelligence dashboard.

Run locally from the project root:
    streamlit run dashboard/app.py
"""

from pathlib import Path

import streamlit as st

HERE = Path(__file__).parent

st.set_page_config(page_title="S&P 500 Market Intelligence", page_icon="📈", layout="wide")

pages = [
    st.Page(HERE / "views" / "market.py", title="Market overview", icon=":material/show_chart:", default=True),
    st.Page(HERE / "views" / "sectors.py", url_path="sectors", title="Sectors and concentration", icon=":material/pie_chart:"),
    st.Page(HERE / "views" / "stocks.py", url_path="stocks", title="Stock comparison", icon=":material/compare_arrows:"),
    st.Page(HERE / "views" / "risk.py", url_path="risk", title="Risk", icon=":material/warning:"),
    st.Page(HERE / "views" / "portfolio.py", url_path="portfolio", title="Portfolio simulator", icon=":material/account_balance_wallet:"),
]

def reset_filters() -> None:
    """Clear every slider, selector and toggle on every page."""
    st.session_state.clear()


with st.sidebar:
    st.markdown("### S&P 500 Market Intelligence")
    st.caption(
        "Nearly a century of S&P 500 history, today's sector concentration, and the "
        "20 largest US companies since 2015."
    )
    st.button("Reset filters", icon=":material/restart_alt:", on_click=reset_filters, width="stretch")

st.navigation(pages).run()

with st.sidebar:
    st.divider()
    st.caption("Built with Python, DuckDB and Streamlit. Source code and analysis notebooks on GitHub.")
