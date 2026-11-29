-- Question: What did each stock return from 2015 to 2026, and did it beat the S&P 500 (SPY)?
-- Techniques: arg_min / arg_max for first and last prices, CROSS JOIN to a one-row benchmark CTE,
-- exact-period CAGR

WITH stock AS (
    SELECT
        ticker,
        arg_min(adj_close, date) AS start_price,
        arg_max(adj_close, date) AS end_price,
        min(date)                AS start_date,
        max(date)                AS end_date
    FROM stock_prices
    GROUP BY ticker
),
benchmark AS (
    SELECT arg_max(adj_close, date) / arg_min(adj_close, date) - 1 AS spy_total_return
    FROM benchmark_spy
    WHERE date BETWEEN (SELECT min(date) FROM stock_prices) AND (SELECT max(date) FROM stock_prices)
)
SELECT
    ticker,
    end_price / start_price - 1                                                AS total_return,
    pow(end_price / start_price, 365.25 / datediff('day', start_date, end_date)) - 1 AS cagr,
    spy_total_return,
    end_price / start_price - 1 > spy_total_return                             AS beat_benchmark
FROM stock CROSS JOIN benchmark
ORDER BY total_return DESC;
