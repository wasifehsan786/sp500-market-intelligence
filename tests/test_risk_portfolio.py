"""Unit tests for the drawdown, risk and portfolio functions in sp500.metrics."""

import numpy as np
import pandas as pd
import pytest

from sp500 import metrics

DATES = pd.date_range("2020-01-01", periods=8, freq="D")


def test_drawdown_episodes_finds_peak_trough_and_recovery():
    prices = pd.Series([100, 110, 80, 60, 90, 115, 100, 120.0], index=DATES)
    episodes = metrics.drawdown_episodes(prices, min_depth=-0.2)
    assert len(episodes) == 1
    e = episodes.iloc[0]
    assert e["peak"] == DATES[1] and e["trough"] == DATES[3] and e["recovery"] == DATES[5]
    assert e["depth"] == pytest.approx(60 / 110 - 1)
    assert e["days_to_trough"] == 2 and e["days_to_recover"] == 2 and e["total_days"] == 4


def test_drawdown_episodes_ignores_shallow_falls_and_flags_no_recovery():
    prices = pd.Series([100, 95, 101, 120, 70, 80, 90, 100.0], index=DATES)
    episodes = metrics.drawdown_episodes(prices, min_depth=-0.2)
    assert len(episodes) == 1                    # the 5% dip is ignored
    assert pd.isna(episodes.iloc[0]["recovery"])  # still below the 120 peak
    assert np.isnan(episodes.iloc[0]["days_to_recover"])


def test_rebased_path_starts_at_base_and_counts_trading_days():
    prices = pd.Series([50, 100, 75, 150.0], index=DATES[:4])
    path = metrics.rebased_path(prices, DATES[1], n_days=2)
    assert path.tolist() == [100.0, 75.0, 150.0]
    assert path.index.tolist() == [0, 1, 2]


def test_annual_returns_uses_year_end_closes():
    idx = pd.to_datetime(["2020-01-02", "2020-12-31", "2021-06-30", "2021-12-31"])
    prices = pd.Series([100, 110, 99, 121.0], index=idx)
    result = metrics.annual_returns(prices)
    assert result.loc[2020] == pytest.approx(0.10)
    assert result.loc[2021] == pytest.approx(0.10)


def test_rolling_volatility_window():
    returns = pd.Series([0.01, -0.01] * 5)
    vol = metrics.rolling_volatility(returns, window=4, periods=252)
    assert vol.iloc[:3].isna().all()
    assert vol.iloc[3] == pytest.approx(returns.iloc[:4].std() * np.sqrt(252))


def test_rolling_average_correlation_identical_series_is_one():
    rng = np.random.default_rng(0)
    x = rng.normal(size=50)
    returns = pd.DataFrame({"A": x, "B": x, "C": x})
    avg = metrics.rolling_average_correlation(returns, window=20)
    assert avg.iloc[:19].isna().all()
    assert avg.iloc[19:].to_numpy() == pytest.approx(1.0)


def test_beta_alpha_recovers_known_beta():
    rng = np.random.default_rng(1)
    market = pd.Series(rng.normal(0.0005, 0.01, 2000))
    asset = pd.DataFrame({"X": 2 * market})          # exactly twice the market
    result = metrics.beta_alpha(asset, market, risk_free_rate=0.0)
    assert result.loc["X", "beta"] == pytest.approx(2.0)
    assert result.loc["X", "alpha_pct"] == pytest.approx(0.0, abs=1e-9)
    assert result.loc["X", "r_squared"] == pytest.approx(1.0)


def test_var_and_cvar():
    returns = pd.Series(np.arange(-10, 10) / 100)   # -10% ... +9%, 20 days
    # 5th percentile (linear interpolation) is -9.05%
    assert metrics.historical_var(returns, 0.95) == pytest.approx(0.0905)
    assert metrics.conditional_var(returns, 0.95) == pytest.approx(0.10)   # only the -10% day is beyond it
    assert metrics.conditional_var(returns, 0.95) >= metrics.historical_var(returns, 0.95)


def test_normal_var_formula():
    returns = pd.Series([0.01, -0.01, 0.02, -0.02])
    expected = -(returns.mean() + returns.std() * -1.6448536269514722)
    assert metrics.normal_var(returns, 0.95) == pytest.approx(expected)


def test_buy_and_hold_weights_drift_and_contributions():
    prices = pd.DataFrame({"A": [10, 30.0], "B": [10, 10.0]})
    weights = pd.Series({"A": 0.5, "B": 0.5})
    value, drift = metrics.buy_and_hold(prices, weights)
    assert value.tolist() == pytest.approx([1.0, 2.0])               # 0.5*3 + 0.5*1
    assert drift.iloc[-1].tolist() == pytest.approx([0.75, 0.25])
    contribution = metrics.return_contribution(prices, weights)
    assert contribution.tolist() == pytest.approx([1.0, 0.0])        # all the gain came from A


def test_min_variance_prefers_the_less_volatile_uncorrelated_asset():
    rng = np.random.default_rng(2)
    returns = pd.DataFrame({"calm": rng.normal(0, 0.01, 3000), "wild": rng.normal(0, 0.02, 3000)})
    w = metrics.min_variance_weights(returns)
    assert w.sum() == pytest.approx(1.0)
    # Uncorrelated: weights proportional to 1/variance -> 0.8 / 0.2
    assert w["calm"] == pytest.approx(0.8, abs=0.03)


def test_rebalanced_backtest_equal_weight_without_lookahead():
    idx = pd.date_range("2021-01-01", periods=6, freq="D")
    prices = pd.DataFrame({"A": [1, 1, 1, 2, 2, 2.0], "B": [1, 1, 1, 1, 1, 1.0]}, index=idx)
    equal = lambda r: pd.Series(1 / r.shape[1], index=r.columns)
    value = metrics.rebalanced_backtest(prices, equal, lookback_days=1, start=idx[2])
    # Starts at the close of day 3 with half in A, which doubles on day 4 -> value 1.5
    assert value.iloc[0] == 1.0
    assert value.iloc[-1] == pytest.approx(1.5)
