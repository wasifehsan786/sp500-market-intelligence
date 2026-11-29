"""Project paths and settings, read once from config.toml at the project root."""

import tomllib
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]

with open(PROJECT_ROOT / "config.toml", "rb") as f:
    SETTINGS = tomllib.load(f)

# Folders
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
CLEAN_DIR = DATA_DIR / "cleaned"
IMAGES_DIR = PROJECT_ROOT / "images"
NOTEBOOKS_DIR = PROJECT_ROOT / "notebooks"

# Analysis period
INDEX_START = SETTINGS["period"]["index_start"]
STOCKS_START = SETTINGS["period"]["stocks_start"]
TOTAL_RETURN_START = SETTINGS["period"]["total_return_start"]
END_DATE = SETTINGS["period"]["end"]

# Stocks and assumptions
TICKERS = SETTINGS["stocks"]["tickers"]
RISK_FREE_RATE = SETTINGS["analysis"]["risk_free_rate"]
TRADING_DAYS = SETTINGS["analysis"]["trading_days_per_year"]

CONSTITUENTS_URL = SETTINGS["sources"]["constituents_url"]

INDEX_FIRST_DATE = SETTINGS["validation"]["index_first_date"]
STOCKS_FIRST_DATE = SETTINGS["validation"]["stocks_first_date"]

TIMEZONE = "America/New_York"
