import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from common import BLUE, NEUTRAL, company_weights, footer, load, pct, style

d = load()
weights = company_weights()
companies = d["companies"]
as_of = d["caps"]["as_of"].iloc[0]

st.title("Sectors and concentration")
st.caption(f"Share of companies vs share of index value. Market caps as of {as_of}.")

# ------------------------------------------------------------------ sector count vs value
counts = companies["gics_sector"].value_counts(normalize=True)
values = weights.groupby("gics_sector")["market_cap"].sum() / weights["market_cap"].sum()
sectors = pd.DataFrame({"companies": counts, "value": values}).sort_values("value")
top_sector = sectors["value"].idxmax()

k = st.columns(4)
k[0].metric("Companies in the index", f"{len(companies)}")
k[1].metric(f"{top_sector}: share of value", pct(sectors.loc[top_sector, "value"]),
            f"{(sectors.loc[top_sector, 'value'] - sectors.loc[top_sector, 'companies']) * 100:+.1f} pts vs share of companies",
            delta_color="off")
k[2].metric("10 largest companies", pct(weights["weight"].head(10).sum()))
k[3].metric("25 largest companies", pct(weights["weight"].head(25).sum()))

fig = go.Figure()
fig.add_bar(y=sectors.index, x=sectors["companies"] * 100, orientation="h", name="Share of companies",
            marker_color=NEUTRAL, hovertemplate="%{y}: %{x:.1f}% of companies<extra></extra>")
fig.add_bar(y=sectors.index, x=sectors["value"] * 100, orientation="h", name="Share of index value",
            marker_color=BLUE, hovertemplate="%{y}: %{x:.1f}% of value<extra></extra>")
fig.update_layout(barmode="group", bargap=0.25, bargroupgap=0.05)
fig.update_xaxes(ticksuffix="%")
style(fig, f"{top_sector} is {sectors.loc[top_sector, 'companies']:.0%} of companies but {sectors.loc[top_sector, 'value']:.0%} of the index's value",
      "The index is weighted by market value, so a few large sectors carry most of the weight", height=480)
st.plotly_chart(fig, width="stretch")

# ------------------------------------------------------------------ largest companies
st.subheader("Largest companies")
n = st.slider("Number of companies", 5, 50, 20)
top = weights.head(n).copy()
top["cumulative"] = top["weight"].cumsum()

fig = go.Figure(go.Bar(
    x=top["symbol"], y=top["weight"] * 100, marker_color=BLUE,
    customdata=top[["security", "cumulative"]].assign(cumulative=top["cumulative"] * 100),
    hovertemplate="%{customdata[0]}<br>Weight %{y:.2f}%<br>Cumulative %{customdata[1]:.1f}%<extra></extra>",
))
fig.update_yaxes(ticksuffix="%")
style(fig, f"The {n} largest companies hold {top['cumulative'].iloc[-1]:.0%} of the index",
      "Each bar is one company's share of total index value (hover for the running total)", height=380, legend=False)
st.plotly_chart(fig, width="stretch")

# ------------------------------------------------------------------ sector drill-down
st.subheader("Companies in a sector")
sector = st.selectbox("Sector", sectors.sort_values("value", ascending=False).index)
in_sector = weights[weights["gics_sector"] == sector]
st.dataframe(
    pd.DataFrame({
        "Symbol": in_sector["symbol"],
        "Company": in_sector["security"],
        "Sub-industry": in_sector["gics_sub_industry"],
        "Market cap ($bn)": in_sector["market_cap"] / 1e9,
        "Weight in index": in_sector["weight"],
        "Weight in sector": in_sector["market_cap"] / in_sector["market_cap"].sum(),
    }),
    hide_index=True, width="stretch",
    column_config={
        "Market cap ($bn)": st.column_config.NumberColumn(format="%,.0f"),
        "Weight in index": st.column_config.NumberColumn(format="percent"),
        "Weight in sector": st.column_config.ProgressColumn(format="percent", min_value=0, max_value=1),
    },
)

st.caption("Companies with two share classes (GOOGL/GOOG, FOXA/FOX, NWSA/NWS) are counted once. "
           "Weights use total market cap, an approximation of the official float-adjusted weights.")
footer()
