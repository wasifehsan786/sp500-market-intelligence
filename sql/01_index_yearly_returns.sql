-- Question: What was the S&P 500's price return in each calendar year?
-- Techniques: GROUP BY with arg_max (year-end close), LAG window function
-- Note: the first year (1927) has a single trading day, so it is measured from the first close.

WITH year_end AS (
    SELECT
        year(date)            AS year,
        arg_max(close, date)  AS year_end_close,
        count(*)              AS trading_days
    FROM index_prices
    GROUP BY year(date)
)
SELECT
    year,
    trading_days,
    round(year_end_close, 2) AS year_end_close,
    year_end_close
        / coalesce(LAG(year_end_close) OVER (ORDER BY year),
                   (SELECT close FROM index_prices ORDER BY date LIMIT 1))
        - 1 AS annual_return
FROM year_end
ORDER BY year;
