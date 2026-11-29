"""DuckDB analysis database: build it from the project data and run the SQL files in sql/.

    from sp500 import database
    con = database.build()                                  # creates data/sp500.duckdb
    df = database.run_query("01_index_yearly_returns", con)  # runs sql/01_index_yearly_returns.sql

Queries can use named parameters such as $risk_free_rate; values come from config.toml
unless passed explicitly.
"""

import re
from pathlib import Path

import duckdb
import pandas as pd

from . import config

SQL_DIR = config.PROJECT_ROOT / "sql"
DB_PATH = config.DATA_DIR / "sp500.duckdb"

DEFAULT_PARAMS = {
    "risk_free_rate": config.RISK_FREE_RATE,
    "trading_days": config.TRADING_DAYS,
}


def _sql_path(folder: Path) -> str:
    """A folder path as a SQL string literal body (forward slashes, quotes escaped)."""
    return folder.as_posix().replace("'", "''")


def build(path: Path = DB_PATH) -> duckdb.DuckDBPyConnection:
    """(Re)create the database from data/cleaned and data/raw, and return a connection."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(path))
    script = (SQL_DIR / "00_build_database.sql").read_text(encoding="utf-8")
    con.execute(script.format(clean_dir=_sql_path(config.CLEAN_DIR), raw_dir=_sql_path(config.RAW_DIR)))
    return con


def connect(path: Path = DB_PATH, read_only: bool = True) -> duckdb.DuckDBPyConnection:
    """Open an existing database (build() it first)."""
    return duckdb.connect(str(path), read_only=read_only)


def list_queries() -> list[str]:
    """Names of the analysis queries in sql/ (excluding the build script)."""
    return sorted(p.stem for p in SQL_DIR.glob("[0-9][0-9]_*.sql") if not p.stem.startswith("00_"))


def query_text(name: str) -> str:
    return (SQL_DIR / f"{name}.sql").read_text(encoding="utf-8")


def run_query(name: str, con: duckdb.DuckDBPyConnection, **params) -> pd.DataFrame:
    """Run sql/<name>.sql and return the result as a DataFrame.

    Only the $parameters that appear in the query are passed to it.
    """
    sql = query_text(name)
    used = set(re.findall(r"\$([a-z_]+)", sql))
    values = {**DEFAULT_PARAMS, **params}
    missing = used - values.keys()
    if missing:
        raise ValueError(f"{name}.sql needs parameters: {sorted(missing)}")
    return con.execute(sql, {k: values[k] for k in used}).df()


def table_summary(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Rows and columns of every table in the database."""
    tables = con.execute("SELECT table_name FROM information_schema.tables ORDER BY table_name").fetchall()
    rows = []
    for (table,) in tables:
        n_rows = con.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
        n_cols = con.execute(
            "SELECT COUNT(*) FROM information_schema.columns WHERE table_name = ?", [table]
        ).fetchone()[0]
        rows.append({"table": table, "rows": n_rows, "columns": n_cols})
    return pd.DataFrame(rows)
