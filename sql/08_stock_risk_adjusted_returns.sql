-- Question: Which stocks had the best return per unit of risk (Sharpe and Sortino ratios)?
-- Techniques: LAG partitioned by ticker, STDDEV_SAMP, conditional aggregation for downside deviation,
-- named parameters ($risk_free_rate, $trading_days) supplied from config.toml

WITH daily AS (
    SELECT
        ticker,
        adj_close / LAG(adj_close) OVER (PARTITION BY ticker ORDER BY date) - 1 AS r
    FROM stock_prices
),
stats AS (
    SELECT
        ticker,
        AVG(r) * $trading_days                                          AS ann_return,
        STDDEV_SAMP(r) * sqrt($trading_days)                            AS ann_volatility,
        sqrt(AVG(CASE WHEN r < 0 THEN r * r ELSE 0 END)) * sqrt($trading_days) AS downside_deviation
    FROM daily
    WHERE r IS NOT NULL
    GROUP BY ticker
)
SELECT
    ticker,
    ann_return,
    ann_volatility,
    (ann_return - $risk_free_rate) / ann_volatility     AS sharpe_ratio,
    (ann_return - $risk_free_rate) / downside_deviation AS sortino_ratio,
    RANK() OVER (ORDER BY (ann_return - $risk_free_rate) / ann_volatility DESC) AS sharpe_rank
FROM stats
ORDER BY sharpe_rank;
