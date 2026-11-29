-- Question: In an equal-weight buy-and-hold portfolio of the 20 stocks (2015-2026),
-- how much of the total gain did each stock contribute, and what weight did it end at?
-- Techniques: first/last prices with arg_min/arg_max, window totals over the whole result

WITH growth AS (
    SELECT
        ticker,
        arg_max(adj_close, date) / arg_min(adj_close, date) AS growth_multiple
    FROM stock_prices
    GROUP BY ticker
),
portfolio AS (
    SELECT
        ticker,
        growth_multiple,
        (1.0 / COUNT(*) OVER ())                              AS start_weight,
        (1.0 / COUNT(*) OVER ()) * growth_multiple            AS end_value,
        (1.0 / COUNT(*) OVER ()) * (growth_multiple - 1)      AS gain
    FROM growth
)
SELECT
    ticker,
    start_weight,
    end_value / SUM(end_value) OVER ()        AS end_weight,
    gain / SUM(gain) OVER ()                  AS share_of_gain,
    SUM(gain) OVER (ORDER BY gain DESC) / SUM(gain) OVER () AS cumulative_share_of_gain
FROM portfolio
ORDER BY share_of_gain DESC;
