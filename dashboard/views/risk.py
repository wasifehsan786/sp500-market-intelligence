import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from common import BLUE, DIVERGING, NEGATIVE, NEUTRAL, config, footer, load, metrics, pct, style

d = load()
index, prices = d["index"], d["prices"]

st.title("Risk")
st.caption("How risk changes over time, what a bad day looks like, and how stocks move together.")

# ------------------------------------------------------------------ rolling volatility
st.subheader("Volatility over time")
c1, c2 = st.columns([2, 3])
window_label = c1.radio("Window", ["3 months", "6 months", "1 year"], index=2, horizontal=True)
window_days = {"3 months": 63, "6 months": 126, "1 year": 252}[window_label]
years = c2.slider("Period", index.index[0].year + 1, index.index[-1].year, (1928, index.index[-1].year), key="vol_years")

returns = index.pct_change()
vol = (metrics.rolling_volatility(returns, window=window_days) * 100).loc[f"{years[0]}":f"{years[1]}"].dropna()
fig = go.Figure(go.Scatter(x=vol.index, y=vol, mode="lines", line={"color": BLUE, "width": 1.4},
                           hovertemplate="%{x|%d %b %Y}: %{y:.1f}%<extra></extra>"))
fig.add_hline(y=vol.median(), line={"color": NEUTRAL, "dash": "dash", "width": 1},
              annotation_text=f"Median {vol.median():.0f}%", annotation_position="top left")
fig.update_yaxes(ticksuffix="%", rangemode="tozero")
style(fig, f"Volatility ranged from {vol.min():.0f}% to {vol.max():.0f}% (peak {vol.idxmax():%b %Y})",
      f"Annualized volatility of S&P 500 daily price returns over the previous {window_label}", height=380, legend=False)
st.plotly_chart(fig, width="stretch")

# ------------------------------------------------------------------ value at risk
st.subheader("What does a bad day look like?")
c1, c2 = st.columns([2, 3])
level = c1.select_slider("Confidence level", [0.90, 0.95, 0.975, 0.99, 0.995], value=0.99, format_func=lambda x: f"{x:.1%}")
var_years = c2.slider("Period", index.index[0].year + 1, index.index[-1].year, (1990, index.index[-1].year), key="var_years")
r = returns.loc[f"{var_years[0]}":f"{var_years[1]}"].dropna()

hist_var = metrics.historical_var(r, level)
norm_var = metrics.normal_var(r, level)
es = metrics.conditional_var(r, level)
k = st.columns(3)
k[0].metric("Value at Risk (historical)", pct(hist_var, 2),
            help=f"The one-day loss exceeded on only {1 - level:.1%} of days")
k[1].metric("Value at Risk (normal model)", pct(norm_var, 2),
            f"{(norm_var / hist_var - 1) * 100:+.0f}% vs historical", delta_color="off",
            help="What VaR would be if daily returns were normally distributed")
k[2].metric("Expected Shortfall", pct(es, 2), help="The average loss on the days beyond VaR")

fig = go.Figure(go.Histogram(x=r * 100, nbinsx=200, marker_color=BLUE, hovertemplate="%{x:.1f}%: %{y} days<extra></extra>"))
fig.add_vline(x=-hist_var * 100, line={"color": NEGATIVE, "width": 2},
              annotation_text=f"Historical VaR {hist_var:.2%}", annotation_position="top left")
fig.add_vline(x=-norm_var * 100, line={"color": NEUTRAL, "width": 2, "dash": "dash"},
              annotation_text=f"Normal VaR {norm_var:.2%}", annotation_position="bottom left")
fig.update_xaxes(ticksuffix="%", range=[-8, 8])
fig.update_yaxes(title="Days")
style(fig, f"On 1 day in {1 / (1 - level):.0f}, the S&P 500 lost more than {hist_var:.1%}",
      f"Distribution of daily price returns, {var_years[0]}–{var_years[1]} (x-axis cut at ±8%)", height=380, legend=False)
st.plotly_chart(fig, width="stretch")

# ------------------------------------------------------------------ correlation
st.subheader("How the 20 stocks move together")
c1, c2 = st.columns([3, 2])
tickers = c1.multiselect("Stocks", config.TICKERS, default=config.TICKERS, key="corr_tickers")
start, end = c2.slider("Period", prices.index[0].date(), prices.index[-1].date(),
                       (prices.index[0].date(), prices.index[-1].date()), format="MMM YYYY", key="corr_period")
if len(tickers) < 2:
    st.info("Choose at least two stocks.")
    st.stop()

stock_returns = prices.loc[pd.Timestamp(start):pd.Timestamp(end), tickers].pct_change().dropna()
corr = stock_returns.corr()
avg = metrics.average_pairwise_correlation(corr)

left, right = st.columns([3, 2])
with left:
    labels = corr.round(2).astype(str).where(~np.eye(len(corr), dtype=bool), "")
    fig = go.Figure(go.Heatmap(z=corr.values, x=corr.columns, y=corr.index, zmin=-1, zmax=1, colorscale=DIVERGING,
                               text=labels.values, texttemplate="%{text}", textfont={"size": 9},
                               hovertemplate="%{y} / %{x}: %{z:.2f}<extra></extra>", colorbar={"title": "Correlation"}))
    fig.update_yaxes(autorange="reversed")
    style(fig, f"Average correlation between pairs: {avg:.2f}", "Correlation of daily returns over the selected period",
          height=560, legend=False)
    st.plotly_chart(fig, width="stretch")
with right:
    rolling = metrics.rolling_average_correlation(prices[tickers].pct_change().dropna(), window=126).dropna()
    fig = go.Figure(go.Scatter(x=rolling.index, y=rolling, mode="lines", line={"color": BLUE, "width": 1.6},
                               hovertemplate="%{x|%b %Y}: %{y:.2f}<extra></extra>"))
    fig.add_hline(y=rolling.median(), line={"color": NEUTRAL, "dash": "dash", "width": 1},
                  annotation_text=f"Median {rolling.median():.2f}", annotation_position="bottom right")
    fig.update_yaxes(range=[0, 1])
    style(fig, f"Correlation peaked at {rolling.max():.2f} in {rolling.idxmax():%b %Y}",
          "Average pairwise correlation, trailing 6 months", height=560, legend=False)
    st.plotly_chart(fig, width="stretch")

footer()
