"""
Export the cleaned data as a star schema of CSV files for the Power BI report.

    python scripts/export_powerbi.py

Writes to powerbi/data/:
    dim_date.csv              one row per calendar day, 1927-12-30 to 2026-07-20
    dim_stock.csv             the 20 analysed stocks with company name and sector
    dim_company.csv           all S&P 500 constituents, one row per company, with market cap and weight
    fact_index_daily.csv      S&P 500 price index and total return index, one row per trading day
    fact_stock_daily.csv      the 20 stocks, one row per stock per trading day
    fact_benchmark_daily.csv  SPY with dividends reinvested, one row per trading day
    bear_markets.csv          every fall of 20% or more (calculated with sp500.metrics)

The tables and their relationships are described in docs/data_dictionary.md.
"""

import pandas as pd

from sp500 import config, data, metrics

OUT = config.PROJECT_ROOT / "powerbi" / "data"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)

    index = data.load_index().set_index("Date")["Close"]
    total_return = data.load_total_return()
    stocks = data.load_stocks()
    spy = data.load_spy()
    companies = data.load_companies()
    caps = data.load_market_caps()

    # ---- dim_date: a continuous calendar (Power BI date tables must have no gaps)
    dates = pd.DataFrame({"date": pd.date_range(index.index.min(), index.index.max(), freq="D")})
    d = dates["date"]
    dates["year"] = d.dt.year
    dates["quarter"] = "Q" + d.dt.quarter.astype(str)
    dates["month_number"] = d.dt.month
    dates["month"] = d.dt.strftime("%b")
    dates["year_month"] = d.dt.strftime("%Y-%m")
    dates["decade"] = (d.dt.year // 10 * 10).astype(str) + "s"
    dates["weekday"] = d.dt.strftime("%a")
    dates["is_trading_day"] = d.isin(index.index)

    # ---- dim_stock and dim_company
    one_per_company = (
        companies.merge(caps[["symbol", "market_cap"]], on="symbol", how="left")
        .sort_values("market_cap", ascending=False)
        .drop_duplicates("cik")
    )
    one_per_company["index_weight"] = one_per_company["market_cap"] / one_per_company["market_cap"].sum()
    dim_company = one_per_company.rename(columns={
        "security": "company", "gics_sector": "sector", "gics_sub_industry": "sub_industry",
        "headquarters_location": "headquarters",
    })[["symbol", "company", "sector", "sub_industry", "headquarters", "date_added", "founded_year",
        "market_cap", "index_weight"]]
    dim_company["size_rank"] = dim_company["market_cap"].rank(ascending=False, method="first").astype("Int64")

    dim_stock = (
        companies[companies["symbol"].isin(config.TICKERS)]
        .rename(columns={"symbol": "ticker", "security": "company", "gics_sector": "sector",
                         "gics_sub_industry": "sub_industry"})[["ticker", "company", "sector", "sub_industry"]]
    )

    # ---- facts
    fact_index = pd.DataFrame({"date": index.index, "close": index.values})
    fact_index = fact_index.merge(
        total_return.rename("total_return_close").rename_axis("date").reset_index(), on="date", how="left")
    fact_index["daily_return"] = fact_index["close"].pct_change()
    fact_index["drawdown"] = metrics.drawdown(fact_index.set_index("date")["close"]).values

    fact_stock = stocks[["date", "ticker", "close", "adj_close", "volume"]].copy()
    fact_stock["daily_return"] = fact_stock.groupby("ticker")["adj_close"].pct_change()

    fact_benchmark = spy.rename("spy_adj_close").rename_axis("date").reset_index()
    fact_benchmark["daily_return"] = fact_benchmark["spy_adj_close"].pct_change()

    episodes = metrics.drawdown_episodes(index, min_depth=-0.20)
    bear_markets = pd.DataFrame({
        "peak": episodes["peak"].dt.date,
        "trough": episodes["trough"].dt.date,
        "recovery": episodes["recovery"].dt.date,
        "fall": episodes["depth"],
        "years_peak_to_recovery": episodes["total_days"] / 365.25,
    })

    tables = {
        "dim_date": dates,
        "dim_stock": dim_stock,
        "dim_company": dim_company,
        "fact_index_daily": fact_index,
        "fact_stock_daily": fact_stock,
        "fact_benchmark_daily": fact_benchmark,
        "bear_markets": bear_markets,
    }
    for name, table in tables.items():
        table.to_csv(OUT / f"{name}.csv", index=False, date_format="%Y-%m-%d")
        print(f"{name}.csv: {len(table):,} rows")


if __name__ == "__main__":
    main()
