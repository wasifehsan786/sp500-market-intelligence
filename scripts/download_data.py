"""
Download every raw dataset into data/raw/.

    python scripts/download_data.py               # download only missing files
    python scripts/download_data.py --refresh     # re-download everything (overwrites data/raw)
    python scripts/download_data.py --out data/raw_check   # download into another folder to compare

Re-downloading can change results: Yahoo recalculates adjusted prices when new dividends
are paid, and the constituents list and market caps reflect the day you run it.
Dates, tickers and sources are set in config.toml.
"""

import argparse
from pathlib import Path

from sp500 import config
from sp500.data import download_all


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--refresh", action="store_true", help="re-download files that already exist")
    parser.add_argument("--out", type=Path, default=config.RAW_DIR, help="output folder (default: data/raw)")
    args = parser.parse_args()
    out = args.out if args.out.is_absolute() else config.PROJECT_ROOT / args.out
    download_all(out, refresh=args.refresh)
    print("Done.")


if __name__ == "__main__":
    main()
