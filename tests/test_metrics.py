"""Unit tests for sp500.metrics, using small inputs with answers worked out by hand."""

import numpy as np
import pandas as pd
import pytest

from sp500 import metrics


def test_years_between_uses_exact_days():
    assert metrics.years_between("2000-01-01", "2001-01-01") == pytest.approx(366 / 365.25)
    assert metrics.years_between("1927-12-30", "2026-07-20") == pytest.approx(98.55, abs=0.01)


def test_total_return():
    prices = pd.Series([100.0, 50.0, 250.0])
    assert metrics.total_return(prices) == pytest.approx(1.5)  # +150%


def test_total_return_per_column():
    prices = pd.DataFrame({"A": [10.0, 20.0], "B": [10.0, 5.0]})
    result = metrics.total_return(prices)
    assert result["A"] == pytest.approx(1.0)
    assert result["B"] == pytest.approx(-0.5)


@pytest.mark.parametrize("multiple, years, expected", [
    (2.0, 1, 1.0),                # doubling in a year = 100% a year
    (4.0, 2, 1.0),                # 4x in two years = 100% a year
    (2.0, 2, np.sqrt(2) - 1),     # doubling in two years = 41.4% a year
    (1.0, 10, 0.0),               # no change
])
def test_cagr(multiple, years, expected):
    assert metrics.cagr(multiple, years) == pytest.approx(expected)


def test_cagr_reproduces_sp500_price_cagr():
    # 17.66 -> 7,443.28 over 98.55 years is the 6.32% price CAGR in the report
    assert metrics.cagr(7443.28 / 17.66, 98.55) == pytest.approx(0.0632, abs=0.0001)


def test_annualized_volatility_scales_with_square_root_of_time():
    returns = pd.Series([0.01, -0.01] * 50)
    daily_std = returns.std()
    assert metrics.annualized_volatility(returns, periods=252) == pytest.approx(daily_std * np.sqrt(252))


def test_constant_returns_have_zero_volatility():
    assert metrics.annualized_volatility(pd.Series([0.001] * 20)) == pytest.approx(0.0)


def test_sharpe_ratio_by_hand():
    returns = pd.Series([0.02, 0.0, 0.02, 0.0])           # mean 1%, sample std 1.1547%
    periods, rf = 4, 0.01
    expected = (0.01 * 4 - rf) / (returns.std() * np.sqrt(4))
    assert metrics.sharpe_ratio(returns, risk_free_rate=rf, periods=periods) == pytest.approx(expected)


def test_sortino_uses_only_negative_returns():
    returns = pd.Series([0.03, -0.01, 0.03, -0.01])
    periods, rf = 4, 0.0
    downside = np.sqrt(((returns.clip(upper=0)) ** 2).mean()) * np.sqrt(periods)  # sqrt(0.00005)*2
    assert metrics.downside_deviation(returns, periods) == pytest.approx(downside)
    assert metrics.sortino_ratio(returns, rf, periods) == pytest.approx(0.01 * 4 / downside)


def test_sortino_higher_than_sharpe_when_upside_dominates():
    returns = pd.Series([0.05, -0.01, 0.05, -0.01, 0.05, -0.01])
    assert metrics.sortino_ratio(returns, 0.0, 252) > metrics.sharpe_ratio(returns, 0.0, 252)


def test_risk_metrics_table():
    returns = pd.DataFrame({"A": [0.01, -0.005, 0.02], "B": [0.0, 0.01, -0.01]})
    growth = pd.Series({"A": 1.25, "B": 1.0})
    table = metrics.risk_metrics(returns, growth, years=1.0, risk_free_rate=0.0, periods=252)
    assert list(table.columns) == ["cagr_pct", "ann_volatility_pct", "sharpe_ratio", "sortino_ratio"]
    assert table.loc["A", "cagr_pct"] == pytest.approx(25.0)
    assert table.loc["B", "cagr_pct"] == pytest.approx(0.0)
    assert table.loc["A", "sharpe_ratio"] == pytest.approx(metrics.sharpe_ratio(returns["A"], 0.0, 252))


def test_drawdown_and_max_drawdown():
    prices = pd.Series([100.0, 120.0, 60.0, 90.0, 130.0])
    expected = [0.0, 0.0, -0.5, -0.25, 0.0]
    assert metrics.drawdown(prices).tolist() == pytest.approx(expected)
    assert metrics.max_drawdown(prices) == pytest.approx(-0.5)


def test_max_drawdown_is_zero_for_rising_prices():
    assert metrics.max_drawdown(pd.Series([1.0, 2.0, 3.0])) == 0.0


def test_tail_days_counts_extreme_moves():
    returns = pd.Series([0.0] * 98 + [0.5, -0.5])
    observed, expected = metrics.tail_days(returns, n_std=3)
    assert observed == 2
    assert expected == pytest.approx(100 * 0.0026998, rel=1e-3)


def test_average_pairwise_correlation_counts_each_pair_once():
    corr = pd.DataFrame(
        [[1.0, 0.2, 0.4], [0.2, 1.0, 0.6], [0.4, 0.6, 1.0]],
        index=list("ABC"), columns=list("ABC"),
    )
    assert metrics.average_pairwise_correlation(corr) == pytest.approx(0.4)
