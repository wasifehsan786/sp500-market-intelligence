"""Unit tests for sp500.clean, including the bugs found in earlier versions of the notebooks."""

import pandas as pd
import pytest

from sp500 import clean


def test_to_trading_date_keeps_the_new_york_date():
    # Converting these to UTC would give 05:00 and 04:00, not midnight
    raw = pd.Series(["1927-12-30 00:00:00-05:00", "2026-07-20 00:00:00-04:00"])
    result = clean.to_trading_date(raw)
    assert result.tolist() == [pd.Timestamp("1927-12-30"), pd.Timestamp("2026-07-20")]
    assert result.dt.tz is None


def test_parse_dates_iso():
    result = clean.parse_dates(pd.Series(["2015-01-02", "2026-07-20"]))
    assert result.tolist() == [pd.Timestamp("2015-01-02"), pd.Timestamp("2026-07-20")]


def test_parse_dates_excel_day_first():
    # A file re-saved in Excel: 02/01/2015 is 2 January, not 1 February
    result = clean.parse_dates(pd.Series(["02/01/2015", "20/07/2026"]))
    assert result.tolist() == [pd.Timestamp("2015-01-02"), pd.Timestamp("2026-07-20")]


def test_standardize_columns_handles_non_breaking_spaces_and_hyphens():
    raw = pd.Index(["Symbol", "GICS\xa0Sector", "GICS Sub-Industry", " Date added ", "CIK"])
    assert clean.standardize_columns(raw).tolist() == [
        "symbol", "gics_sector", "gics_sub_industry", "date_added", "cik",
    ]


@pytest.mark.parametrize("text, year", [
    ("1976", 1976),
    ("2025 (Paramount Pictures 1912)", 2025),
    ("2022 (Johnson & Johnson spinoff)", 2022),
    ("1888/1902", 1888),
])
def test_founded_year(text, year):
    assert clean.founded_year(pd.Series([text])).iloc[0] == year


def test_founded_year_missing_stays_missing():
    assert clean.founded_year(pd.Series(["unknown"])).isna().all()


def test_stocks_wide_to_long():
    columns = pd.MultiIndex.from_tuples([
        ("Ticker", "Price"),
        *[("BBB", f) for f in ["Open", "High", "Low", "Close", "Adj Close", "Volume"]],
        *[("AAA", f) for f in ["Open", "High", "Low", "Close", "Adj Close", "Volume"]],
    ])
    wide = pd.DataFrame(
        [
            ["2015-01-02", 1, 2, 0.5, 1.5, 1.4, 100, 10, 20, 5, 15, 14, 1000],
            ["2015-01-05", 2, 3, 1.5, 2.5, 2.4, 200, 11, 21, 6, 16, 15, 2000],
        ],
        columns=columns,
    )
    long = clean.stocks_wide_to_long(wide)

    assert list(long.columns) == ["date", "ticker", "open", "high", "low", "close", "adj_close", "volume"]
    assert len(long) == 4
    # Tickers stay in their original column order (BBB first), dates in order within each
    assert long["ticker"].tolist() == ["BBB", "BBB", "AAA", "AAA"]
    assert long["date"].tolist() == [pd.Timestamp("2015-01-02"), pd.Timestamp("2015-01-05")] * 2
    row = long[(long["ticker"] == "AAA") & (long["date"] == "2015-01-05")].iloc[0]
    assert (row["close"], row["adj_close"], row["volume"]) == (16, 15, 2000)
