-- Question: Are some calendar months better than others? (1950 onwards)
-- Techniques: month-end closes with arg_max, LAG across months, GROUP BY month, conditional averages

WITH month_end AS (
    SELECT
        date_trunc('month', date)  AS month,
        arg_max(close, date)       AS month_end_close
    FROM index_prices
    GROUP BY date_trunc('month', date)
),
monthly AS (
    SELECT
        month,
        month_end_close / LAG(month_end_close) OVER (ORDER BY month) - 1 AS monthly_return
    FROM month_end
)
SELECT
    month(month)                                              AS month_number,
    monthname(month)                                          AS month_name,
    COUNT(*)                                                  AS years,
    AVG(monthly_return)                                       AS avg_return,
    MEDIAN(monthly_return)                                    AS median_return,
    AVG(CASE WHEN monthly_return > 0 THEN 1.0 ELSE 0.0 END)  AS share_positive
FROM monthly
WHERE month >= DATE '1950-01-01' AND monthly_return IS NOT NULL
GROUP BY month_number, month_name
ORDER BY month_number;
