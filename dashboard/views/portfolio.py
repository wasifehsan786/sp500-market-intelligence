import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from common import (BENCHMARK, BLUE, NEUTRAL, OTHER, SERIES, config, footer, load, metrics, money, pct, style)

d = load()
prices, spy = d["prices"], d["spy"]
LOOKBACK = 3 * config.TRADING_DAYS

st.title("Portfolio simulator")
st.caption("Build a portfolio from the 20 stocks and compare it with the S&P 500 (dividends reinvested).")

# ------------------------------------------------------------------ inputs
c1, c2, c3, c4 = st.columns([3, 2, 2, 2])
tickers = c1.multiselect("Stocks", config.TICKERS, default=config.TICKERS)
weighting = c2.selectbox("Weighting", ["Equal weight", "Minimum variance", "Custom"],
                         help="Minimum variance: the lowest-volatility mix (max 25% per stock), "
                              "estimated from the 3 years before each rebalance, so it uses no future data.")
rebalance = c3.selectbox("Rebalancing", ["Never (buy and hold)", "Every January"])
amount = c4.number_input("Amount invested ($)", min_value=1_000, max_value=10_000_000, value=10_000, step=1_000)

earliest = prices.index[0].date() if weighting != "Minimum variance" else prices.index[LOOKBACK].date()
start = st.slider("Start date", earliest, prices.index[-252].date(), earliest, format="MMM YYYY")
if weighting == "Minimum variance":
    st.caption("Minimum variance needs 3 years of history before the start, so it can begin in January 2018 at the earliest.")

if len(tickers) < 2:
    st.info("Choose at least two stocks.")
    st.stop()

custom = None
if weighting == "Custom":
    editor = st.data_editor(
        pd.DataFrame({"Stock": tickers, "Weight (%)": [round(100 / len(tickers), 1)] * len(tickers)}),
        hide_index=True, width="stretch", key=f"weights_{'_'.join(tickers)}",
        column_config={"Weight (%)": st.column_config.NumberColumn(min_value=0.0, max_value=100.0, step=0.5)},
        disabled=["Stock"],
    )
    w = editor.set_index("Stock")["Weight (%)"].clip(lower=0)
    if w.sum() == 0:
        st.warning("Give at least one stock a weight above zero.")
        st.stop()
    custom = w / w.sum()
    st.caption(f"Weights add up to {editor['Weight (%)'].sum():.1f}%; they are scaled to 100%.")

# ------------------------------------------------------------------ simulate
universe = prices[tickers]
start_ts = universe.index[universe.index >= pd.Timestamp(start)][0]


def rule(history: pd.DataFrame) -> pd.Series:
    if weighting == "Equal weight":
        return pd.Series(1 / history.shape[1], index=history.columns)
    if weighting == "Minimum variance":
        return metrics.min_variance_weights(history, max_weight=0.25)
    return custom.reindex(history.columns).fillna(0)


@st.cache_data(show_spinner="Simulating...")
def simulate(tickers: tuple, weighting: str, rebalance: str, start_ts: pd.Timestamp, custom_key: tuple):
    returns_history = universe.pct_change().loc[:start_ts].iloc[:-1].dropna(how="all").tail(LOOKBACK).dropna(axis=1)
    if rebalance == "Every January":
        value = metrics.rebalanced_backtest(universe, rule, LOOKBACK, start_ts)
        return value, None, None
    weights = rule(returns_history) if weighting == "Minimum variance" else rule(universe)
    held = universe.loc[start_ts:]
    value, drift = metrics.buy_and_hold(held, weights)
    contribution = metrics.return_contribution(held, weights)
    return value, drift, contribution


custom_key = tuple(custom.round(6).items()) if custom is not None else ()
value, drift, contribution = simulate(tuple(tickers), weighting, rebalance, start_ts, custom_key)
value = value / value.iloc[0] * amount
bench = spy.loc[value.index[0]:]
bench = bench / bench.iloc[0] * amount
years = metrics.years_between(value.index[0], value.index[-1])


def summary(v: pd.Series) -> dict:
    daily = v.pct_change().dropna()
    return {"final": v.iloc[-1], "cagr": metrics.cagr(v.iloc[-1] / v.iloc[0], years),
            "vol": metrics.annualized_volatility(daily), "sharpe": metrics.sharpe_ratio(daily),
            "mdd": metrics.max_drawdown(v)}


p, b = summary(value), summary(bench)
k = st.columns(5)
k[0].metric("Final value", money(p["final"]), f"S&P 500: {money(b['final'])}", delta_color="off")
k[1].metric("CAGR", pct(p["cagr"]), f"{(p['cagr'] - b['cagr']) * 100:+.1f} pts vs S&P 500")
k[2].metric("Volatility", pct(p["vol"]), f"{(p['vol'] - b['vol']) * 100:+.1f} pts vs S&P 500", delta_color="inverse")
k[3].metric("Sharpe ratio", f"{p['sharpe']:.2f}", f"{p['sharpe'] - b['sharpe']:+.2f} vs S&P 500")
k[4].metric("Worst fall", pct(p["mdd"]), f"{(p['mdd'] - b['mdd']) * 100:+.1f} pts vs S&P 500")

fig = go.Figure()
fig.add_scatter(x=value.index, y=value, name="Your portfolio", mode="lines", line={"color": BLUE, "width": 2},
                hovertemplate="Portfolio: $%{y:,.0f}<extra></extra>")
fig.add_scatter(x=bench.index, y=bench, name="S&P 500", mode="lines", line={"color": BENCHMARK, "width": 2, "dash": "dash"},
                hovertemplate="S&P 500: $%{y:,.0f}<extra></extra>")
fig.update_layout(hovermode="x unified")
fig.update_yaxes(tickprefix="$", tickformat=",.0f", type="log", dtick=1)
style(fig, f"{money(amount)} became {money(p['final'])}, against {money(b['final'])} in the S&P 500",
      f"{weighting}, {rebalance.lower()}, from {value.index[0]:%b %Y}. Log scale", height=440)
st.plotly_chart(fig, width="stretch")

# ------------------------------------------------------------------ concentration (buy and hold only)
if drift is not None:
    left, right = st.columns(2)
    with left:
        share = contribution.sort_values()
        top = share.index[-1]
        fig = go.Figure(go.Bar(x=share * 100, y=share.index, orientation="h",
                               marker_color=[BLUE if t == top else NEUTRAL for t in share.index],
                               hovertemplate="%{y}: %{x:.1f}% of the gain<extra></extra>"))
        fig.update_xaxes(ticksuffix="%")
        style(fig, f"{top} delivered {share[top]:.0%} of the gain", "Share of the portfolio's total gain by stock",
              height=max(320, 26 * len(share)), legend=False)
        st.plotly_chart(fig, width="stretch")
    with right:
        largest = drift.iloc[-1].nlargest(4).index.tolist()
        bands = drift[largest].copy()
        if len(drift.columns) > 4:
            bands[f"Other {len(drift.columns) - 4}"] = drift.drop(columns=largest).sum(axis=1)
        fig = go.Figure()
        for i, col in enumerate(bands.columns):
            colour = SERIES[i] if i < 4 else OTHER
            fig.add_scatter(x=bands.index, y=bands[col] * 100, name=col, stackgroup="w", mode="lines",
                            line={"width": 0.5, "color": colour}, fillcolor=colour,
                            hovertemplate=f"{col}: %{{y:.1f}}%<extra></extra>")
        fig.update_yaxes(ticksuffix="%", range=[0, 100])
        fig.update_layout(hovermode="x unified")
        style(fig, f"{largest[0]} grew to {drift[largest[0]].iloc[-1]:.0%} of the portfolio",
              "Weights drift without rebalancing", height=max(320, 26 * len(contribution)))
        st.plotly_chart(fig, width="stretch")
else:
    st.caption("With yearly rebalancing, weights are reset each January, so the portfolio stays diversified.")

st.caption("All stocks are today's largest companies, so any portfolio of them benefits from hindsight. "
           "Compare strategies with each other rather than with the index.")
footer()
