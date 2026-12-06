import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from common import BLUE, NEGATIVE, ORANGE, DIVERGING, end_labels, footer, load, metrics, pct, style

d = load()
index, tr = d["index"], d["total_return"]

st.title("Market overview")
st.caption("The S&P 500 since 1928: growth, bear markets and yearly returns.")

# ------------------------------------------------------------------ filters (one row)
first_year, last_year = index.index[0].year + 1, index.index[-1].year
c1, c2, c3 = st.columns([3, 2, 1])
years = c1.slider("Period", first_year, last_year, (first_year, last_year))
basis = c2.radio("Returns", ["Price only", "With dividends (from 1988)"], horizontal=True)
log_scale = c3.toggle("Log scale", value=True)

start = pd.Timestamp(f"{years[0]}-01-01")
end = pd.Timestamp(f"{years[1]}-12-31")
series = index if basis == "Price only" else tr
if basis != "Price only" and start < series.index[0]:
    st.info(f"The total return index starts in {series.index[0].year}; the period starts there.")
window = series.loc[start:end]

if len(window) < 30:
    st.warning("Choose a longer period.")
    st.stop()

daily = window.pct_change().dropna()
years_in_window = metrics.years_between(window.index[0], window.index[-1])
episodes_all = metrics.drawdown_episodes(series, min_depth=-0.20)
episodes = episodes_all[(episodes_all["peak"] >= window.index[0]) & (episodes_all["peak"] <= window.index[-1])]
annual = metrics.annual_returns(window)
annual = annual[annual.index > window.index[0].year] if window.index[0].month > 1 else annual

# ------------------------------------------------------------------ KPIs
k = st.columns(5)
k[0].metric("Annual growth (CAGR)", pct(metrics.cagr(window.iloc[-1] / window.iloc[0], years_in_window)))
k[1].metric("Growth of $10,000", f"${10_000 * window.iloc[-1] / window.iloc[0]:,.0f}")
k[2].metric("Annualized volatility", pct(metrics.annualized_volatility(daily)))
k[3].metric("Worst fall from a peak", pct(metrics.max_drawdown(window)))
k[4].metric("Bear markets (20%+ falls)", f"{len(episodes)}")

# ------------------------------------------------------------------ growth and drawdown
growth = window / window.iloc[0] * 10_000
fig = go.Figure(go.Scatter(x=growth.index, y=growth, mode="lines", line={"color": BLUE, "width": 1.6},
                           name="Value of $10,000", hovertemplate="%{x|%d %b %Y}<br>$%{y:,.0f}<extra></extra>"))
for _, e in episodes.iterrows():
    recovery = e["recovery"] if pd.notna(e["recovery"]) else window.index[-1]
    fig.add_vrect(x0=e["peak"], x1=min(recovery, window.index[-1]), fillcolor=NEGATIVE, opacity=0.12, line_width=0)
if log_scale:
    fig.update_yaxes(type="log", dtick=1)   # label powers of ten only
fig.update_yaxes(tickprefix="$", tickformat=",.0f")
style(fig, f"$10,000 invested in {window.index[0].year} became ${growth.iloc[-1]:,.0f} by {window.index[-1].year}",
      f"S&P 500, {'price only' if basis == 'Price only' else 'dividends reinvested'}. Shading: bear markets, peak to recovery",
      height=420, legend=False)
st.plotly_chart(fig, width="stretch")

dd = metrics.drawdown(window) * 100
fig = go.Figure(go.Scatter(x=dd.index, y=dd, fill="tozeroy", mode="lines", line={"color": NEGATIVE, "width": 0.8},
                           fillcolor="rgba(235,98,99,0.85)", hovertemplate="%{x|%d %b %Y}<br>%{y:.1f}% below peak<extra></extra>"))
fig.update_yaxes(ticksuffix="%", range=[min(dd.min() * 1.08, -5), 2])
style(fig, f"Deepest fall: {dd.min():.0f}% below the previous peak", "Fall from the running peak at each date",
      height=260, legend=False)
st.plotly_chart(fig, width="stretch")

# ------------------------------------------------------------------ bear markets and annual returns
left, right = st.columns([1, 1])
with left:
    st.subheader("Bear markets")
    if episodes.empty:
        st.write("No falls of 20% or more in this period.")
    else:
        table = pd.DataFrame({
            "Peak": episodes["peak"].dt.date,
            "Trough": episodes["trough"].dt.date,
            "Fall": episodes["depth"],
            "Years to recover": episodes["total_days"] / 365.25,
        })
        st.dataframe(table, hide_index=True, width="stretch",
                     column_config={"Fall": st.column_config.NumberColumn(format="percent"),
                                    "Years to recover": st.column_config.NumberColumn(format="%.1f")})
with right:
    fig = go.Figure(go.Bar(
        x=annual.index, y=annual * 100,
        marker={"color": annual * 100, "colorscale": DIVERGING, "cmid": 0, "cmin": -50, "cmax": 50},
        hovertemplate="%{x}: %{y:+.1f}%<extra></extra>",
    ))
    fig.update_yaxes(ticksuffix="%")
    full_years = annual.iloc[:-1] if window.index[-1].month < 12 else annual    # the last year may be incomplete
    style(fig, f"{(full_years > 0).mean():.0%} of full years were positive",
          "Calendar-year return (the latest year is year to date)", height=360, legend=False)
    st.plotly_chart(fig, width="stretch")

footer()
