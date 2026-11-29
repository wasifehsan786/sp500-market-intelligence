"""Shared data loading, colours and chart helpers for the dashboard pages."""

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# Make the project package importable without installing it (Streamlit Community Cloud)
SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from sp500 import config, data, metrics  # noqa: E402

# Colour-blind-validated categorical palette, fixed order (same as sp500.plots)
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
BLUE, ORANGE, AQUA = SERIES[:3]
BENCHMARK = "#191919"        # the S&P 500 benchmark is always drawn in near-black, dashed
TEXT, TEXT_2, GRID, NEUTRAL, NEGATIVE = "#191919", "#666666", "#e6e6e6", "#9c9c9c", "#ec4647"
DIVERGING = [[0, "#a8282a"], [0.25, NEGATIVE], [0.5, "#efefef"], [0.75, "#338ced"], [1, "#1757ac"]]

MAX_SERIES = len(SERIES)


# ------------------------------------------------------------------ data
@st.cache_data(show_spinner="Loading data...")
def load():
    index = data.load_index().set_index("Date")
    stocks = data.load_stocks()
    prices = stocks.pivot(index="date", columns="ticker", values="adj_close")
    spy = data.load_spy()
    tr = data.load_total_return()
    companies = data.load_companies()
    caps = data.load_market_caps()
    return {
        "index": index["Close"],
        "total_return": tr,
        "prices": prices[config.TICKERS],
        "spy": spy.loc[prices.index[0]:prices.index[-1]],
        "companies": companies,
        "caps": caps,
    }


@st.cache_data
def company_weights():
    """One row per company (share classes combined) with market cap and weight."""
    d = load()
    merged = d["companies"].merge(d["caps"][["symbol", "market_cap"]], on="symbol", how="left")
    merged = merged.sort_values("market_cap", ascending=False).drop_duplicates("cik")
    merged = merged[merged["market_cap"] > 0].copy()
    merged["weight"] = merged["market_cap"] / merged["market_cap"].sum()
    return merged.reset_index(drop=True)


# ------------------------------------------------------------------ stable colours per entity
def colour_for(tickers: list[str], key: str) -> dict[str, str]:
    """Give each selected ticker a palette slot that stays the same while it remains selected.

    Removing a ticker frees its colour without repainting the others.
    """
    store = st.session_state.setdefault(f"colours_{key}", {})
    for ticker in list(store):
        if ticker not in tickers:
            del store[ticker]
    for ticker in tickers:
        if ticker not in store:
            used = set(store.values())
            store[ticker] = next(c for c in SERIES if c not in used)
    return dict(store)


# ------------------------------------------------------------------ chart styling
def style(fig: go.Figure, title: str, subtitle: str = "", height: int = 420, legend: bool = True) -> go.Figure:
    """Apply the report style: left-aligned title stating the finding, grey subtitle, quiet grid."""
    title_html = f"<b>{title}</b>" + (f"<br><span style='font-size:12px;color:{TEXT_2}'>{subtitle}</span>" if subtitle else "")
    fig.update_layout(
        title={"text": title_html, "x": 0, "xanchor": "left", "font": {"size": 15, "color": TEXT}},
        height=height,
        margin={"l": 10, "r": 10, "t": 70 if subtitle else 50, "b": 40 if legend else 10},
        paper_bgcolor="white",
        plot_bgcolor="white",
        font={"color": TEXT_2, "size": 12},
        colorway=SERIES,
        showlegend=legend,
        legend={"orientation": "h", "yanchor": "top", "y": -0.12, "xanchor": "left", "x": 0, "font": {"color": TEXT}},
        hoverlabel={"bgcolor": "white", "font": {"color": TEXT}},
    )
    fig.update_xaxes(showgrid=True, gridcolor=GRID, linecolor=GRID, zeroline=False)
    fig.update_yaxes(showgrid=True, gridcolor=GRID, linecolor=GRID, zeroline=False)
    return fig


def end_labels(fig: go.Figure, series: dict[str, pd.Series], fmt) -> None:
    """Direct labels at the end of each line (used when 4 or fewer lines are shown)."""
    if len(series) > 4:
        return
    for name, s in series.items():
        s = s.dropna()
        if s.empty:
            continue
        fig.add_annotation(x=s.index[-1], y=s.iloc[-1], text=f" {name}: {fmt(s.iloc[-1])}",
                           showarrow=False, xanchor="left", font={"color": TEXT, "size": 11})


def pct(x: float, digits: int = 1) -> str:
    return "–" if pd.isna(x) else f"{x:.{digits}%}"


def money(x: float) -> str:
    return f"${x:,.0f}"


def footer() -> None:
    st.caption(
        "Data: Yahoo Finance (prices, S&P 500 and total return indices, SPY, market caps) and Wikipedia "
        f"(constituents). Prices to {config.END_DATE}. Index levels exclude dividends unless stated. "
        "The 20 stocks are today's largest companies, so their past returns include selection bias. "
        "Not investment advice."
    )
