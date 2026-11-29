"""Cleaning and reshaping steps used by notebooks 02 and 03."""

import pandas as pd

from . import config

# yfinance writes the stock dates under this two-level column label
STOCK_DATE_COLUMN = ("Ticker", "Price")

STOCK_FIELDS = {
    "Open": "open",
    "High": "high",
    "Low": "low",
    "Close": "close",
    "Adj Close": "adj_close",
    "Volume": "volume",
}


def to_trading_date(timestamps: pd.Series) -> pd.Series:
    """Yahoo timestamps (midnight New York time, with offset) -> plain trading dates.

    Converting to UTC instead would shift every date to 04:00 or 05:00.
    """
    return (
        pd.to_datetime(timestamps, utc=True)
        .dt.tz_convert(config.TIMEZONE)
        .dt.tz_localize(None)
        .dt.normalize()
    )


def parse_dates(values: pd.Series) -> pd.Series:
    """Parse YYYY-MM-DD dates, falling back to DD/MM/YYYY (a file re-saved in Excel)."""
    try:
        return pd.to_datetime(values, format="%Y-%m-%d")
    except ValueError:
        return pd.to_datetime(values, format="%d/%m/%Y")


def standardize_columns(columns: pd.Index) -> pd.Index:
    """Lower-case snake_case names.

    Wikipedia headers contain non-breaking spaces ("GICS\\xa0Sector") and hyphens
    ("Sub-Industry"), so every run of characters other than letters and digits becomes "_".
    """
    return (
        pd.Index(columns)
        .str.strip()
        .str.lower()
        .str.replace(r"[^a-z0-9]+", "_", regex=True)
    )


def founded_year(founded: pd.Series) -> pd.Series:
    """First four-digit year in the `founded` text, e.g. "2025 (Paramount Pictures 1912)" -> 2025."""
    return founded.astype(str).str.extract(r"(\d{4})")[0].astype("Int64")


def stocks_wide_to_long(wide: pd.DataFrame) -> pd.DataFrame:
    """Reshape the (ticker, field) wide table into one row per date and ticker.

    Output columns: date, ticker, open, high, low, close, adj_close, volume.
    Rows are grouped by ticker in the original column order, then by date.
    """
    ticker_order = list(dict.fromkeys(t for t, _ in wide.columns if (t, _) != STOCK_DATE_COLUMN))

    long = (
        wide.set_index(STOCK_DATE_COLUMN)
        .rename_axis(index="date", columns=["ticker", "field"])
        .stack(level="ticker")
        .reset_index()
        .rename(columns=STOCK_FIELDS)
    )
    long["date"] = pd.to_datetime(long["date"])
    long["ticker"] = pd.Categorical(long["ticker"], categories=ticker_order, ordered=True)
    long = long.sort_values(["ticker", "date"], kind="stable").reset_index(drop=True)
    long["ticker"] = long["ticker"].astype(str)
    long.columns.name = None
    return long[["date", "ticker", *STOCK_FIELDS.values()]]
