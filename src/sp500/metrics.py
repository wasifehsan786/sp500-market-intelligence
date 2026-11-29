"""Return and risk calculations used across the analysis.

Conventions:
- Inputs are prices or simple daily returns as pandas Series (one asset) or DataFrames
  (one column per asset). DataFrame inputs give one result per column.
- Outputs are fractions (0.05 = 5%) unless the name ends in `_pct`.
"""

import numpy as np
import pandas as pd
from scipy import stats

from . import config


def years_between(start, end) -> float:
    """Exact length of a period in years (calendar days / 365.25)."""
    return (pd.Timestamp(end) - pd.Timestamp(start)).days / 365.25


def total_return(prices):
    """Change from the first to the last price: 1.0 = +100%."""
    return prices.iloc[-1] / prices.iloc[0] - 1


def cagr(growth_multiple, years: float):
    """Compound annual growth rate that turns 1 into `growth_multiple` over `years`."""
    return growth_multiple ** (1 / years) - 1


def annualized_return(daily_returns, periods: int = config.TRADING_DAYS):
    """Arithmetic mean daily return scaled to a year."""
    return daily_returns.mean() * periods


def annualized_volatility(daily_returns, periods: int = config.TRADING_DAYS):
    """Standard deviation of daily returns scaled by the square root of time."""
    return daily_returns.std() * np.sqrt(periods)


def downside_deviation(daily_returns, periods: int = config.TRADING_DAYS):
    """Annualized root-mean-square of the negative daily returns (target return 0)."""
    return np.sqrt((daily_returns.clip(upper=0) ** 2).mean()) * np.sqrt(periods)


def sharpe_ratio(daily_returns, risk_free_rate: float = config.RISK_FREE_RATE,
                 periods: int = config.TRADING_DAYS):
    """Excess annual return per unit of total volatility."""
    return (annualized_return(daily_returns, periods) - risk_free_rate) / annualized_volatility(daily_returns, periods)


def sortino_ratio(daily_returns, risk_free_rate: float = config.RISK_FREE_RATE,
                  periods: int = config.TRADING_DAYS):
    """Excess annual return per unit of downside volatility."""
    return (annualized_return(daily_returns, periods) - risk_free_rate) / downside_deviation(daily_returns, periods)


def risk_metrics(daily_returns: pd.DataFrame, growth_multiple, years: float,
                 risk_free_rate: float = config.RISK_FREE_RATE,
                 periods: int = config.TRADING_DAYS) -> pd.DataFrame:
    """CAGR, annualized volatility, Sharpe and Sortino for each column of `daily_returns`."""
    return pd.DataFrame({
        "cagr_pct": cagr(growth_multiple, years) * 100,
        "ann_volatility_pct": annualized_volatility(daily_returns, periods) * 100,
        "sharpe_ratio": sharpe_ratio(daily_returns, risk_free_rate, periods),
        "sortino_ratio": sortino_ratio(daily_returns, risk_free_rate, periods),
    })


def drawdown(prices):
    """Fall from the running peak at each date: 0 at a new high, -0.5 = 50% below the peak."""
    return prices / prices.cummax() - 1


def max_drawdown(prices):
    """Largest peak-to-trough fall (a negative number)."""
    return drawdown(prices).min()


def tail_days(daily_returns: pd.Series, n_std: float) -> tuple[int, float]:
    """Days beyond `n_std` standard deviations: (observed, expected if returns were normal)."""
    returns = daily_returns.dropna()
    z = (returns - returns.mean()) / returns.std()
    observed = int((z.abs() > n_std).sum())
    expected = len(returns) * 2 * stats.norm.sf(n_std)
    return observed, expected


def average_pairwise_correlation(corr: pd.DataFrame) -> float:
    """Mean of the correlations above the diagonal (each pair counted once)."""
    upper = np.triu(np.ones(corr.shape, dtype=bool), k=1)
    return corr.where(upper).stack().mean()


# ------------------------------------------------------------------ drawdowns
def drawdown_episodes(prices: pd.Series, min_depth: float = -0.20) -> pd.DataFrame:
    """Every fall from a peak that reached `min_depth` or worse, with its recovery.

    Columns: peak, trough, recovery (NaT if the price has not yet regained the peak),
    depth (negative fraction), days_to_trough and days_to_recover (calendar days,
    recovery measured from the trough), total_days (peak to recovery).
    """
    dd = drawdown(prices)
    # Each group starts on a new high and runs until the next one
    group = (dd == 0).cumsum()
    rows = []
    for _, segment in prices.groupby(group):
        seg_dd = dd.loc[segment.index]
        depth = seg_dd.min()
        if depth > min_depth:
            continue
        peak = segment.index[0]
        trough = seg_dd.idxmin()
        next_high = dd.loc[segment.index[-1]:].iloc[1:]
        recovery = next_high.index[0] if len(next_high) else pd.NaT
        rows.append({
            "peak": peak,
            "trough": trough,
            "recovery": recovery,
            "depth": depth,
            "days_to_trough": (trough - peak).days,
            "days_to_recover": (recovery - trough).days if pd.notna(recovery) else np.nan,
            "total_days": (recovery - peak).days if pd.notna(recovery) else np.nan,
        })
    return pd.DataFrame(rows)


def rebased_path(prices: pd.Series, start, n_days: int, base: float = 100.0) -> pd.Series:
    """Prices for `n_days` trading days from `start`, rebased so the start equals `base`.

    The index is trading days since start (0, 1, 2, ...), so paths from different
    dates can be drawn on one chart.
    """
    window = prices.loc[pd.Timestamp(start):].iloc[: n_days + 1]
    path = window / window.iloc[0] * base
    return pd.Series(path.values, index=range(len(path)))


# ------------------------------------------------------------------ period returns and rolling risk
def annual_returns(prices: pd.Series) -> pd.Series:
    """Calendar-year returns from year-end closes; the first year is measured from the first price."""
    year_end = prices.groupby(prices.index.year).last()
    previous = year_end.shift(1)
    previous.iloc[0] = prices.iloc[0]
    return year_end / previous - 1


def rolling_volatility(daily_returns, window: int = config.TRADING_DAYS,
                       periods: int = config.TRADING_DAYS):
    """Annualized volatility over a trailing window of trading days."""
    return daily_returns.rolling(window).std() * np.sqrt(periods)


def rolling_average_correlation(daily_returns: pd.DataFrame, window: int = 126) -> pd.Series:
    """Average pairwise correlation across all columns over a trailing window."""
    n = daily_returns.shape[1]
    corr = daily_returns.rolling(window).corr()
    # Sum of each date's correlation matrix, minus the diagonal of ones, over the number of off-diagonal cells
    total = corr.groupby(level=0).sum().sum(axis=1)
    average = (total - n) / (n * (n - 1))
    return average.where(daily_returns.rolling(window).count().min(axis=1) >= window)


# ------------------------------------------------------------------ market risk
def beta_alpha(asset_returns: pd.DataFrame, market_returns: pd.Series,
               risk_free_rate: float = config.RISK_FREE_RATE,
               periods: int = config.TRADING_DAYS) -> pd.DataFrame:
    """CAPM beta, annualized Jensen's alpha and R-squared of each asset against the market.

    Uses daily excess returns over a constant daily risk-free rate.
    """
    data = asset_returns.join(market_returns.rename("_market"), how="inner").dropna()
    daily_rf = risk_free_rate / periods
    excess = data - daily_rf
    market = excess.pop("_market")
    beta = excess.apply(lambda col: col.cov(market)) / market.var()
    alpha = (excess.mean() - beta * market.mean()) * periods
    r_squared = excess.apply(lambda col: col.corr(market)) ** 2
    return pd.DataFrame({"beta": beta, "alpha_pct": alpha * 100, "r_squared": r_squared})


def historical_var(daily_returns, level: float = 0.95):
    """One-day Value at Risk: the loss not exceeded on `level` of days (a positive number)."""
    return -daily_returns.quantile(1 - level)


def conditional_var(daily_returns, level: float = 0.95):
    """Expected shortfall: the average loss on the worst (1 - level) of days (a positive number)."""
    cutoff = daily_returns.quantile(1 - level)
    return -daily_returns[daily_returns <= cutoff].mean()


def normal_var(daily_returns, level: float = 0.95):
    """Value at Risk if returns were normally distributed with the same mean and volatility."""
    return -(daily_returns.mean() + daily_returns.std() * stats.norm.ppf(1 - level))


# ------------------------------------------------------------------ portfolios
def buy_and_hold(prices: pd.DataFrame, weights: pd.Series) -> tuple[pd.Series, pd.DataFrame]:
    """Invest 1 with `weights` on the first date and never rebalance.

    Returns (portfolio value over time, each holding's weight over time).
    """
    units = weights / prices.iloc[0]
    holdings = prices * units
    value = holdings.sum(axis=1)
    return value, holdings.div(value, axis=0)


def return_contribution(prices: pd.DataFrame, weights: pd.Series) -> pd.Series:
    """Share of a buy-and-hold portfolio's total gain contributed by each holding (sums to 1)."""
    gains = weights * total_return(prices)
    return gains / gains.sum()


def min_variance_weights(daily_returns: pd.DataFrame, max_weight: float = 1.0) -> pd.Series:
    """Long-only weights that minimize portfolio variance, each between 0 and `max_weight`."""
    from scipy.optimize import minimize

    cov = daily_returns.cov().values
    cov = cov / np.diag(cov).mean()   # rescale: daily variances (~1e-4) are too small for the optimizer
    n = cov.shape[0]
    result = minimize(
        lambda w: w @ cov @ w,
        x0=np.full(n, 1 / n),
        method="SLSQP",
        bounds=[(0.0, max_weight)] * n,
        constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1}],
        options={"ftol": 1e-12, "maxiter": 500},
    )
    weights = np.clip(result.x, 0, None)
    return pd.Series(weights / weights.sum(), index=daily_returns.columns)


def efficient_frontier(daily_returns: pd.DataFrame, n_points: int = 40,
                       periods: int = config.TRADING_DAYS) -> pd.DataFrame:
    """Long-only minimum-volatility portfolio for a range of target returns (annualized)."""
    from scipy.optimize import minimize

    mean = daily_returns.mean().values * periods
    cov = daily_returns.cov().values * periods
    n = len(mean)
    w_min = min_variance_weights(daily_returns).values
    targets = np.linspace(w_min @ mean, mean.max(), n_points)
    scale = 1 / np.diag(cov).mean()
    rows, x0 = [], w_min
    for target in targets:
        result = minimize(
            lambda w: w @ cov @ w * scale,
            x0=x0,
            method="SLSQP",
            bounds=[(0.0, 1.0)] * n,
            constraints=[
                {"type": "eq", "fun": lambda w: w.sum() - 1},
                {"type": "eq", "fun": lambda w, t=target: w @ mean - t},
            ],
            options={"ftol": 1e-12, "maxiter": 500},
        )
        if result.success:
            x0 = result.x
            rows.append({"ann_return": target, "ann_volatility": np.sqrt(result.x @ cov @ result.x)})
    return pd.DataFrame(rows)


def rebalanced_backtest(prices: pd.DataFrame, weight_rule, lookback_days: int,
                        start, frequency: str = "YS") -> pd.Series:
    """Portfolio value (starting at 1) rebalanced at the start of each period.

    `weight_rule(trailing_daily_returns)` returns the target weights, using only the
    `lookback_days` of returns before each rebalance date (no look-ahead).
    """
    returns = prices.pct_change()
    dates = returns.loc[pd.Timestamp(start):].index
    rebalance_dates = set(pd.Series(dates, index=dates).resample(frequency).first().dropna())
    value, values, holdings = 1.0, [], None
    for date in dates:
        if holdings is not None:
            value = float((holdings * (1 + returns.loc[date])).sum())
            holdings = holdings * (1 + returns.loc[date])
        if date in rebalance_dates or holdings is None:
            history = returns.loc[:date].iloc[:-1].dropna(how="all").tail(lookback_days).dropna(axis=1)
            weights = weight_rule(history).reindex(prices.columns, fill_value=0.0)
            holdings = weights * value
        values.append(value)
    return pd.Series(values, index=dates)
