import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from common import (BENCHMARK, MAX_SERIES, SURFACE, colour_for, config, end_labels, footer, load, metrics, money,
                    style)

d = load()
prices, spy = d["prices"], d["spy"]

st.title("Stock comparison")
st.caption("Compare any of the 20 stocks with each other and with the S&P 500 (SPY, dividends reinvested).")

# ------------------------------------------------------------------ filters
c1, c2 = st.columns([3, 2])
tickers = c1.multiselect("Stocks (up to 8)", config.TICKERS, default=["NVDA", "AAPL", "COST", "XOM"],
                         max_selections=MAX_SERIES)
start, end = c2.slider("Period", prices.index[0].date(), prices.index[-1].date(),
                       (prices.index[0].date(), prices.index[-1].date()), format="MMM YYYY")
c3, c4 = st.columns([1, 4])
log_scale = c3.toggle("Log scale", value=True)

if not tickers:
    st.info("Choose at least one stock.")
    st.stop()

window = prices.loc[pd.Timestamp(start):pd.Timestamp(end), tickers]
bench = spy.loc[pd.Timestamp(start):pd.Timestamp(end)]
if len(window) < 60:
    st.warning("Choose a period of at least three months.")
    st.stop()

colours = colour_for(tickers, "stocks")
years = metrics.years_between(window.index[0], window.index[-1])

# ------------------------------------------------------------------ KPI strip: each stock against the S&P 500
bench_total = bench.iloc[-1] / bench.iloc[0] - 1
st.caption(f"Total return over the period; the arrow compares each stock with the S&P 500 ({bench_total:.0%}).")
strip = st.columns(min(len(tickers), 4))
for col, t in zip(strip, tickers[:4]):
    total = window[t].iloc[-1] / window[t].iloc[0] - 1
    monthly_t = window[t].resample("ME").last().dropna()
    col.metric(t, f"{total:,.0%}", delta=f"{(total - bench_total) * 100:+,.0f} pts vs S&P 500",
               help=f"{t}: total return with dividends reinvested, from {window.index[0]:%d %b %Y} to {window.index[-1]:%d %b %Y}.",
               chart_data=monthly_t / monthly_t.iloc[0], chart_type="line")

# ------------------------------------------------------------------ growth chart
growth = window / window.iloc[0] * 10_000
bench_growth = bench / bench.iloc[0] * 10_000
fig = go.Figure()
for t in tickers:
    fig.add_scatter(x=growth.index, y=growth[t], name=t, mode="lines", line={"color": colours[t], "width": 2},
                    hovertemplate=f"{t}: $%{{y:,.0f}}<extra></extra>")
fig.add_scatter(x=bench_growth.index, y=bench_growth, name="S&P 500", mode="lines",
                line={"color": BENCHMARK, "width": 2, "dash": "dash"}, hovertemplate="S&P 500: $%{y:,.0f}<extra></extra>")
end_labels(fig, {**{t: growth[t] for t in tickers}, "S&P 500": bench_growth} if len(tickers) <= 3 else {}, money)
if log_scale:
    fig.update_yaxes(type="log", dtick=1)   # label powers of ten only
fig.update_yaxes(tickprefix="$", tickformat=",.0f")
fig.update_layout(hovermode="x unified")
best = growth.iloc[-1].idxmax()
style(fig, f"{best} turned $10,000 into {money(growth[best].iloc[-1])}; the S&P 500 into {money(bench_growth.iloc[-1])}",
      f"Value of $10,000 invested on {window.index[0]:%d %b %Y}, dividends reinvested", height=460)
st.plotly_chart(fig, width="stretch")

# ------------------------------------------------------------------ metrics table
returns = window.pct_change()
bench_returns = bench.pct_change()
table = metrics.risk_metrics(returns, window.iloc[-1] / window.iloc[0], years)
table.loc["S&P 500"] = metrics.risk_metrics(bench_returns.to_frame("S&P 500"),
                                            pd.Series({"S&P 500": bench.iloc[-1] / bench.iloc[0]}), years).iloc[0]
table["total_return"] = list(window.iloc[-1] / window.iloc[0] - 1) + [bench.iloc[-1] / bench.iloc[0] - 1]
table["max_drawdown"] = list(metrics.max_drawdown(window)) + [metrics.max_drawdown(bench)]
capm = metrics.beta_alpha(returns, bench_returns)
table["beta"] = capm["beta"].reindex(table.index)
table.loc["S&P 500", "beta"] = 1.0

shown = pd.DataFrame({
    "Total return": table["total_return"],
    "CAGR": table["cagr_pct"] / 100,
    "Volatility": table["ann_volatility_pct"] / 100,
    "Sharpe": table["sharpe_ratio"],
    "Sortino": table["sortino_ratio"],
    "Worst fall": table["max_drawdown"],
    "Beta": table["beta"],
}).sort_values("Sharpe", ascending=False)

st.subheader("Return and risk over the selected period")
st.dataframe(shown.rename_axis("Stock"), width="stretch", column_config={
    "Total return": st.column_config.NumberColumn(format="percent"),
    "CAGR": st.column_config.NumberColumn(format="percent"),
    "Volatility": st.column_config.NumberColumn(format="percent"),
    "Sharpe": st.column_config.NumberColumn(format="%.2f"),
    "Sortino": st.column_config.NumberColumn(format="%.2f"),
    "Worst fall": st.column_config.NumberColumn(format="percent"),
    "Beta": st.column_config.NumberColumn(format="%.2f"),
})
st.caption(f"Sharpe and Sortino use a {config.RISK_FREE_RATE:.0%} risk-free rate. Beta is measured against SPY.")

# ------------------------------------------------------------------ risk vs return
fig = go.Figure()
for t in tickers:
    fig.add_scatter(x=[table.loc[t, "ann_volatility_pct"]], y=[table.loc[t, "cagr_pct"]], mode="markers+text",
                    name=t, text=[t], textposition="top center", marker={"color": colours[t], "size": 13,
                    "line": {"color": SURFACE, "width": 2}},
                    hovertemplate=f"{t}<br>Volatility %{{x:.1f}}%<br>CAGR %{{y:.1f}}%<extra></extra>")
fig.add_scatter(x=[table.loc["S&P 500", "ann_volatility_pct"]], y=[table.loc["S&P 500", "cagr_pct"]],
                mode="markers+text", name="S&P 500", text=["S&P 500"], textposition="top center",
                marker={"color": BENCHMARK, "size": 14, "symbol": "star"},
                hovertemplate="S&P 500<br>Volatility %{x:.1f}%<br>CAGR %{y:.1f}%<extra></extra>")
fig.update_xaxes(title="Annualized volatility", ticksuffix="%")
fig.update_yaxes(title="CAGR", ticksuffix="%")
top_sharpe = shown.index[0]
style(fig, f"{top_sharpe} had the best return per unit of risk (Sharpe {shown.loc[top_sharpe, 'Sharpe']:.2f})",
      "Up and to the left is better", height=420, legend=False)
st.plotly_chart(fig, width="stretch")

footer()
