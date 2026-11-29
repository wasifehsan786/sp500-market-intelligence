-- Question: Which of the 20 stocks was the best and worst performer in each year?
-- Techniques: yearly returns per ticker, RANK within each year (PARTITION BY year), QUALIFY to keep the extremes

WITH year_end AS (
    SELECT
        ticker,
        year(date)                AS year,
        arg_max(adj_close, date)  AS close,
        arg_min(adj_close, date)  AS first_close_of_year
    FROM stock_prices
    GROUP BY ticker, year(date)
),
yearly AS (
    -- The first year (2015) is measured from its first trading day; 2026 runs to 20 July
    SELECT
        ticker,
        year,
        close / coalesce(LAG(close) OVER (PARTITION BY ticker ORDER BY year), first_close_of_year) - 1 AS annual_return
    FROM year_end
),
ranked AS (
    SELECT
        *,
        RANK() OVER (PARTITION BY year ORDER BY annual_return DESC) AS best_rank,
        RANK() OVER (PARTITION BY year ORDER BY annual_return ASC)  AS worst_rank
    FROM yearly
    WHERE annual_return IS NOT NULL
)
SELECT
    year,
    max(CASE WHEN best_rank = 1 THEN ticker END)          AS best_stock,
    max(CASE WHEN best_rank = 1 THEN annual_return END)   AS best_return,
    max(CASE WHEN worst_rank = 1 THEN ticker END)         AS worst_stock,
    max(CASE WHEN worst_rank = 1 THEN annual_return END)  AS worst_return,
    median(annual_return)                                 AS median_return
FROM ranked
GROUP BY year
ORDER BY year;
