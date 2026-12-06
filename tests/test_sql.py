"""The SQL layer: every query runs, and key SQL results match the tested Python metrics.

Builds a temporary DuckDB database from the committed data in data/cleaned and data/raw.
"""

import numpy as np
import pandas as pd
import pytest

from sp500 import data, database, metrics


@pytest.fixture(scope="module")
def con(tmp_path_factory):
    path = tmp_path_factory.mktemp("db") / "test.duckdb"
    connection = database.build(path)
    yield connection
    connection.close()


@pytest.fixture(scope="module")
def prices():
    return data.load_stocks().pivot(index="date", columns="ticker", values="adj_close")


def test_tables_are_loaded(con):
    summary = database.table_summary(con).set_index("table")["rows"]
    # Counts come from the data files, not fixed numbers, so the test still passes after a data refresh
    stocks = data.load_stocks()
    assert summary["stock_prices"] == len(stocks) == 20 * stocks["date"].nunique()
    assert 495 <= summary["companies"] <= 510    # the index has about 503 members; the list changes over time
    assert summary["index_prices"] > 24000


@pytest.mark.parametrize("name", database.list_queries())
def test_every_query_runs_and_returns_rows(con, name):
    assert len(database.run_query(name, con)) > 0


def test_run_query_reports_missing_parameters(con, monkeypatch):
    monkeypatch.delitem(database.DEFAULT_PARAMS, "risk_free_rate")
    with pytest.raises(ValueError, match="risk_free_rate"):
        database.run_query("08_stock_risk_adjusted_returns", con)


def test_yearly_returns_match_python(con):
    sql = database.run_query("01_index_yearly_returns", con).set_index("year")["annual_return"]
    index = data.load_index().set_index("Date")["Close"]
    python = metrics.annual_returns(index)
    assert np.allclose(sql.loc[python.index], python)


def test_bear_markets_match_python(con):
    sql = database.run_query("04_index_bear_markets", con)
    index = data.load_index().set_index("Date")["Close"]
    python = metrics.drawdown_episodes(index, min_depth=-0.20)
    assert len(sql) == len(python) >= 12          # 12 bear markets up to Jul 2026; a refresh can only add more
    assert (pd.to_datetime(sql["peak"]).values == python["peak"].values).all()
    assert (pd.to_datetime(sql["trough"]).values == python["trough"].values).all()
    assert np.allclose(sql["depth"], python["depth"])


def test_sharpe_and_sortino_match_python(con, prices):
    sql = database.run_query("08_stock_risk_adjusted_returns", con).set_index("ticker")
    returns = prices.pct_change()
    assert np.allclose(sql["sharpe_ratio"], metrics.sharpe_ratio(returns).loc[sql.index])
    assert np.allclose(sql["sortino_ratio"], metrics.sortino_ratio(returns).loc[sql.index])


def test_total_returns_match_python(con, prices):
    sql = database.run_query("07_stock_total_returns_vs_benchmark", con).set_index("ticker")
    assert np.allclose(sql["total_return"], metrics.total_return(prices).loc[sql.index])


def test_correlations_match_python(con, prices):
    sql = database.run_query("11_stock_correlation_pairs", con)
    corr = prices.pct_change().corr()
    python = [corr.loc[a, b] for a, b in zip(sql["stock_a"], sql["stock_b"])]
    assert len(sql) == 190
    assert np.allclose(sql["correlation"], python)


def test_contribution_matches_python(con, prices):
    sql = database.run_query("14_portfolio_return_contribution", con).set_index("ticker")
    weights = pd.Series(1 / prices.shape[1], index=prices.columns)
    python = metrics.return_contribution(prices, weights)
    assert np.allclose(sql["share_of_gain"], python.loc[sql.index])
    assert sql["share_of_gain"].sum() == pytest.approx(1.0)
