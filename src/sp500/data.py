"""Downloading raw data, and reading and writing raw and cleaned datasets.

Raw files in data/raw/ are a snapshot: downloads skip files that already exist
unless `refresh=True`, and the files are never edited by hand.
"""

import time
from datetime import date
from io import StringIO
from pathlib import Path

import pandas as pd

from . import config

HTTP_HEADERS = {"User-Agent": "sp500-portfolio-project/1.0 (educational data analysis)"}


def _download_end() -> str:
    """yfinance treats `end` as exclusive, so ask for the day after the last day wanted."""
    return (pd.Timestamp(config.END_DATE) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")


# ------------------------------------------------------------------ downloads
def download_index() -> pd.DataFrame:
    """S&P 500 price index (^GSPC), daily, with Yahoo's original Date index."""
    import yfinance as yf
    return yf.Ticker("^GSPC").history(start=config.INDEX_START, end=_download_end())


def download_top20() -> pd.DataFrame:
    """Daily OHLC, Close and Adj Close for the analysed stocks, grouped by ticker."""
    import yfinance as yf
    return yf.download(
        config.TICKERS,
        start=config.STOCKS_START,
        end=_download_end(),
        group_by="ticker",
        auto_adjust=False,
        progress=False,
    )


def download_constituents() -> pd.DataFrame:
    """Current S&P 500 constituents table from Wikipedia."""
    import requests
    response = requests.get(config.CONSTITUENTS_URL, headers=HTTP_HEADERS, timeout=30)
    response.raise_for_status()
    return pd.read_html(StringIO(response.text), attrs={"id": "constituents"})[0]


def download_adjusted_close(ticker: str, start: str, column: str) -> pd.DataFrame:
    """Dividend-adjusted daily closes for one ticker, as a Date + value table."""
    import yfinance as yf
    history = yf.Ticker(ticker).history(start=start, end=_download_end(), auto_adjust=True)
    if history.empty:
        raise RuntimeError(f"No data returned for {ticker}")
    history.index = history.index.tz_localize(None).normalize()
    return history[["Close"]].rename(columns={"Close": column}).rename_axis("Date").reset_index()


def download_market_caps(constituents_path: Path) -> pd.DataFrame:
    """Market cap of each constituent on the day the download runs."""
    import yfinance as yf
    symbols = pd.read_csv(constituents_path)["Symbol"].tolist()
    rows = []
    for i, symbol in enumerate(symbols, start=1):
        market_cap = None
        try:
            market_cap = yf.Ticker(symbol.replace(".", "-")).fast_info["marketCap"]
        except Exception as error:  # keep going if one ticker fails
            print(f"    could not fetch {symbol}: {error}")
        rows.append({"symbol": symbol, "market_cap": market_cap})
        if i % 100 == 0:
            print(f"    {i}/{len(symbols)} done")
        time.sleep(0.2)
    caps = pd.DataFrame(rows)
    caps["as_of"] = date.today().isoformat()
    return caps


def download_all(raw_dir: Path = config.RAW_DIR, refresh: bool = False) -> None:
    """Download every raw dataset that is missing (or all of them with refresh=True)."""
    raw_dir = Path(raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    constituents_path = raw_dir / "sp500_companies.csv"
    log = []

    def to_csv(df, path):
        df.to_csv(path)  # keep the date index

    def to_csv_no_index(df, path):
        df.to_csv(path, index=False)

    jobs = [
        ("S&P 500 price index (^GSPC)", "sp500_index.csv", download_index, to_csv),
        ("Top 20 stocks", "top20_stocks.csv", download_top20, to_csv),
        ("S&P 500 constituents (Wikipedia)", "sp500_companies.csv", download_constituents, to_csv_no_index),
        ("S&P 500 total return index (^SP500TR)", "sp500_total_return.csv",
         lambda: download_adjusted_close("^SP500TR", config.TOTAL_RETURN_START, "Close"), to_csv_no_index),
        ("SPY with dividends reinvested", "spy_total_return.csv",
         lambda: download_adjusted_close("SPY", config.STOCKS_START, "adj_close"), to_csv_no_index),
        ("Constituent market caps", "sp500_market_caps.csv",
         lambda: download_market_caps(constituents_path), to_csv_no_index),
    ]

    for name, filename, fetch, write in jobs:
        path = raw_dir / filename
        if path.exists() and not refresh:
            print(f"[skip] {name}: {filename} already exists (use --refresh to re-download)")
            continue
        print(f"[get ] {name} ...")
        df = fetch()
        write(df, path)
        log.append({"dataset": name, "file": filename, "downloaded_on": date.today().isoformat(), "rows": len(df)})
        print(f"       saved {len(df):,} rows to {path}")

    if log:
        log_path = raw_dir / "download_log.csv"
        new = pd.DataFrame(log)
        if log_path.exists():
            old = pd.read_csv(log_path)
            new = pd.concat([old[~old["file"].isin(new["file"])], new], ignore_index=True)
        new.to_csv(log_path, index=False)


# ------------------------------------------------------------------ raw files
def read_raw_index() -> pd.DataFrame:
    return pd.read_csv(config.RAW_DIR / "sp500_index.csv")


def read_raw_companies() -> pd.DataFrame:
    return pd.read_csv(config.RAW_DIR / "sp500_companies.csv")


def read_raw_stocks() -> pd.DataFrame:
    """The yfinance wide table: two header rows (ticker, field) and a 'Date' metadata row."""
    return pd.read_csv(config.RAW_DIR / "top20_stocks.csv", header=[0, 1])


def load_total_return():
    """S&P 500 total return index (^SP500TR) as a Series, or None if not downloaded."""
    path = config.RAW_DIR / "sp500_total_return.csv"
    if not path.exists():
        return None
    return pd.read_csv(path, parse_dates=["Date"]).set_index("Date")["Close"].dropna()


def load_spy():
    """SPY with dividends reinvested as a Series, or None if not downloaded."""
    path = config.RAW_DIR / "spy_total_return.csv"
    if not path.exists():
        return None
    return pd.read_csv(path, parse_dates=["Date"]).set_index("Date")["adj_close"]


def load_market_caps():
    """Constituent market caps (symbol, market_cap, as_of), or None if not downloaded."""
    path = config.RAW_DIR / "sp500_market_caps.csv"
    if not path.exists():
        return None
    return pd.read_csv(path)


# ------------------------------------------------------------------ cleaned files
def save_clean(df: pd.DataFrame, name: str, parquet: bool = True) -> None:
    """Write data/cleaned/<name>.csv, plus <name>.parquet, which keeps the data types."""
    config.CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(config.CLEAN_DIR / f"{name}.csv", index=False)
    if parquet:
        df.to_parquet(config.CLEAN_DIR / f"{name}.parquet", index=False)


def load_index() -> pd.DataFrame:
    return pd.read_parquet(config.CLEAN_DIR / "sp500_index_clean.parquet")


def load_companies() -> pd.DataFrame:
    return pd.read_parquet(config.CLEAN_DIR / "sp500_companies_clean.parquet")


def load_stocks() -> pd.DataFrame:
    return pd.read_parquet(config.CLEAN_DIR / "top20_stocks_clean_long.parquet")


def load_stocks_wide() -> pd.DataFrame:
    return pd.read_csv(config.CLEAN_DIR / "top20_stocks_clean_wide.csv", header=[0, 1])
