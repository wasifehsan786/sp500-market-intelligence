"""
Move the analysis end date in config.toml to the last completed US trading day.

    python scripts/set_end_date.py            # update config.toml
    python scripts/set_end_date.py --check    # only print the date it would use

The date comes from the S&P 500 index itself (^GSPC on Yahoo Finance), so weekends and
market holidays are skipped automatically. Today's session is ignored even if the market
is open, because its prices are not final yet.

Used by the monthly refresh workflow (.github/workflows/refresh-data.yml). Prints the new
date, and writes `end_date` and `changed` to $GITHUB_OUTPUT when run inside GitHub Actions.
"""

import argparse
import os
import re

import pandas as pd

from sp500 import config

CONFIG_PATH = config.PROJECT_ROOT / "config.toml"


def last_completed_trading_day() -> pd.Timestamp:
    import yfinance as yf
    history = yf.Ticker("^GSPC").history(period="1mo")
    if history.empty:
        raise RuntimeError("Yahoo Finance returned no recent ^GSPC data")
    days = history.index.tz_convert(config.TIMEZONE).normalize().tz_localize(None)
    today = pd.Timestamp.now(tz=config.TIMEZONE).normalize().tz_localize(None)
    completed = days[days < today]
    return completed.max()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="print the date without changing config.toml")
    args = parser.parse_args()

    new_end = last_completed_trading_day().strftime("%Y-%m-%d")
    changed = new_end != config.END_DATE
    print(f"Current end date: {config.END_DATE}. Last completed trading day: {new_end}.")

    if changed and not args.check:
        text = CONFIG_PATH.read_text(encoding="utf-8")
        text, count = re.subn(r'^(end\s*=\s*)"\d{4}-\d{2}-\d{2}"', rf'\g<1>"{new_end}"', text, count=1, flags=re.M)
        if count != 1:
            raise RuntimeError("Could not find the end date line in config.toml")
        CONFIG_PATH.write_text(text, encoding="utf-8")
        print("config.toml updated.")

        # The README's data sources table states the date range, e.g. "30 Dec 1927 – 20 Jul 2026"
        readme = config.PROJECT_ROOT / "README.md"
        old_label = f"{pd.Timestamp(config.END_DATE).day} {pd.Timestamp(config.END_DATE):%b %Y}"
        new_label = f"{pd.Timestamp(new_end).day} {pd.Timestamp(new_end):%b %Y}"
        readme_text = readme.read_text(encoding="utf-8")
        if f"– {old_label}" in readme_text:
            readme.write_text(readme_text.replace(f"– {old_label}", f"– {new_label}"), encoding="utf-8")
            print(f"README.md data period updated to {new_label}.")

    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"end_date={new_end}\nchanged={'true' if changed else 'false'}\n")


if __name__ == "__main__":
    main()
