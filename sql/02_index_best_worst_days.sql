-- Question: What were the ten best and ten worst days in S&P 500 history?
-- Techniques: LAG for daily returns, ROW_NUMBER ranking in both directions, QUALIFY

WITH daily AS (
    SELECT date, close, close / LAG(close) OVER (ORDER BY date) - 1 AS daily_return
    FROM index_prices
),
ranked AS (
    SELECT
        *,
        ROW_NUMBER() OVER (ORDER BY daily_return ASC)  AS worst_rank,
        ROW_NUMBER() OVER (ORDER BY daily_return DESC) AS best_rank
    FROM daily
    WHERE daily_return IS NOT NULL
)
SELECT
    CASE WHEN worst_rank <= 10 THEN 'Worst' ELSE 'Best' END AS kind,
    least(worst_rank, best_rank)                            AS rank,
    date,
    daily_return
FROM ranked
WHERE worst_rank <= 10 OR best_rank <= 10
ORDER BY kind DESC, rank;
