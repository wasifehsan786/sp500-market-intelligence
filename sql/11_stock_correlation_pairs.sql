-- Question: Which pairs of stocks move together most and least?
-- Techniques: self-join on date with a.ticker < b.ticker (each pair once), CORR aggregate

WITH daily AS (
    SELECT
        ticker,
        date,
        adj_close / LAG(adj_close) OVER (PARTITION BY ticker ORDER BY date) - 1 AS r
    FROM stock_prices
)
SELECT
    a.ticker            AS stock_a,
    b.ticker            AS stock_b,
    CORR(a.r, b.r)      AS correlation,
    COUNT(*)            AS days
FROM daily a
JOIN daily b ON a.date = b.date AND a.ticker < b.ticker
WHERE a.r IS NOT NULL AND b.r IS NOT NULL
GROUP BY a.ticker, b.ticker
ORDER BY correlation DESC;
