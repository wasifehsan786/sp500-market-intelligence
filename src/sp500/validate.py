"""Checks on the cleaned data before it is analysed.

`run_checks()` prints PASS or FAIL for every check and returns True only if all pass.
"""

from datetime import date

import pandas as pd

from . import config

GICS_SECTORS = {
    "Communication Services", "Consumer Discretionary", "Consumer Staples", "Energy",
    "Financials", "Health Care", "Industrials", "Information Technology",
    "Materials", "Real Estate", "Utilities",
}


class _Report:
    def __init__(self):
        self.results = []

    def check(self, name: str, passed: bool, detail: str = "") -> None:
        self.results.append(bool(passed))
        status = "PASS" if passed else "FAIL"
        print(f"  [{status}] {name}" + (f"  ({detail})" if detail else ""))


def _check_index(r: _Report) -> None:
    print("S&P 500 index")
    df = pd.read_parquet(config.CLEAN_DIR / "sp500_index_clean.parquet")
    prices = df[["Open", "High", "Low", "Close"]]
    first, last = df["Date"].min(), df["Date"].max()
    r.check("dates are unique", df["Date"].is_unique)
    r.check("dates are in order", df["Date"].is_monotonic_increasing)
    r.check("dates have no time of day", (df["Date"] == df["Date"].dt.normalize()).all())
    r.check(f"date range is {config.INDEX_FIRST_DATE} to {config.END_DATE}",
            first == pd.Timestamp(config.INDEX_FIRST_DATE) and last == pd.Timestamp(config.END_DATE),
            f"{first.date()} to {last.date()}")
    r.check("no missing prices", prices.notna().all().all())
    r.check("all prices are positive", (prices > 0).all().all())
    r.check("High >= Low on every day", (df["High"] >= df["Low"]).all(),
            f"{(df['High'] < df['Low']).sum()} bad rows")
    r.check("no negative volume", (df["Volume"] >= 0).all())


def _check_stocks(r: _Report) -> None:
    print("Top 20 stocks")
    df = pd.read_parquet(config.CLEAN_DIR / "top20_stocks_clean_long.parquet")
    prices = df[["open", "high", "low", "close", "adj_close"]]
    expected, tickers = set(config.TICKERS), set(df["ticker"].unique())
    first, last = df["date"].min(), df["date"].max()
    r.check(f"exactly the {len(expected)} expected tickers", tickers == expected,
            f"missing {sorted(expected - tickers)}, extra {sorted(tickers - expected)}")
    r.check("one row per ticker per date", not df.duplicated(["date", "ticker"]).any())
    rows = df.groupby("ticker").size()
    r.check("every ticker has the same number of days", rows.nunique() == 1, f"{rows.min()}-{rows.max()} rows")
    r.check(f"date range is {config.STOCKS_FIRST_DATE} to {config.END_DATE}",
            first == pd.Timestamp(config.STOCKS_FIRST_DATE) and last == pd.Timestamp(config.END_DATE),
            f"{first.date()} to {last.date()}")
    r.check("no missing prices", prices.notna().all().all())
    r.check("all prices are positive", (prices > 0).all().all())
    r.check("high >= low on every day", (df["high"] >= df["low"]).all())
    r.check("adjusted close <= close (dividends only lower it)", (df["adj_close"] <= df["close"] * 1.0001).all())


def _check_companies(r: _Report) -> None:
    print("S&P 500 constituents")
    df = pd.read_parquet(config.CLEAN_DIR / "sp500_companies_clean.parquet")
    r.check("about 500 constituents", 495 <= len(df) <= 510, f"{len(df)} rows")
    r.check("symbols are unique", df["symbol"].is_unique)
    r.check("every row has a symbol and sector", df[["symbol", "gics_sector"]].notna().all().all())
    sectors = set(df["gics_sector"].unique())
    r.check("sectors are the 11 GICS sectors", sectors == GICS_SECTORS, f"unexpected: {sorted(sectors - GICS_SECTORS)}")
    this_year = date.today().year
    r.check(f"founded years are plausible (1600-{this_year})", df["founded_year"].dropna().between(1600, this_year).all())
    r.check("date_added is a date", pd.api.types.is_datetime64_any_dtype(df["date_added"]))


def _check_extra_raw(r: _Report) -> None:
    """Files that the analysis reads directly from data/raw."""
    print("Extra raw data")
    for name, column in [("sp500_total_return.csv", "Close"), ("spy_total_return.csv", "adj_close")]:
        path = config.RAW_DIR / name
        if not path.exists():
            r.check(f"{name} exists", False, "run scripts/download_data.py")
            continue
        df = pd.read_csv(path, parse_dates=["Date"])
        r.check(f"{name}: unique dates, all values positive", df["Date"].is_unique and (df[column] > 0).all())
    caps_path = config.RAW_DIR / "sp500_market_caps.csv"
    if not caps_path.exists():
        r.check("sp500_market_caps.csv exists", False, "run scripts/download_data.py")
        return
    caps = pd.read_csv(caps_path)
    companies = pd.read_parquet(config.CLEAN_DIR / "sp500_companies_clean.parquet")
    covered = companies["symbol"].isin(caps.loc[caps["market_cap"] > 0, "symbol"]).mean()
    r.check("market caps cover at least 98% of constituents", covered >= 0.98, f"{covered:.1%}")


def run_checks() -> bool:
    report = _Report()
    _check_index(report)
    _check_stocks(report)
    _check_companies(report)
    _check_extra_raw(report)
    failed = report.results.count(False)
    print(f"\n{len(report.results) - failed} of {len(report.results)} checks passed.")
    return failed == 0
