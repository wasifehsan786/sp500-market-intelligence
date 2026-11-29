-- Question: What was the deepest fall in each decade, measured from that decade's own running peak?
-- Techniques: running maximum restarted each decade with MAX() OVER (PARTITION BY decade ...), arg_min

WITH by_decade AS (
    SELECT date, close, (year(date) // 10) * 10 AS decade
    FROM index_prices
),
drawdowns AS (
    SELECT
        decade,
        date,
        close / MAX(close) OVER (PARTITION BY decade ORDER BY date
                                 ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) - 1 AS drawdown
    FROM by_decade
)
SELECT
    decade,
    min(drawdown)              AS max_drawdown,
    arg_min(date, drawdown)    AS trough_date
FROM drawdowns
GROUP BY decade
ORDER BY decade;
