-- Question: How often did the 50-day moving average cross the 200-day ("golden" and "death" crosses),
-- and how did the index do in the following year?
-- Techniques: moving averages with ROWS BETWEEN, LAG to detect crossings, LEAD for forward returns

WITH averages AS (
    SELECT
        date,
        close,
        AVG(close) OVER (ORDER BY date ROWS BETWEEN 49 PRECEDING AND CURRENT ROW)  AS ma_50,
        AVG(close) OVER (ORDER BY date ROWS BETWEEN 199 PRECEDING AND CURRENT ROW) AS ma_200,
        ROW_NUMBER() OVER (ORDER BY date) AS day_number,
        LEAD(close, 252) OVER (ORDER BY date) / close - 1 AS next_year_return
    FROM index_prices
),
signals AS (
    SELECT
        *,
        CASE WHEN ma_50 > ma_200 THEN 'above' ELSE 'below' END AS position,
        LAG(CASE WHEN ma_50 > ma_200 THEN 'above' ELSE 'below' END) OVER (ORDER BY date) AS previous_position
    FROM averages
    WHERE day_number >= 200          -- the 200-day average needs 200 days of history
)
SELECT
    CASE position WHEN 'above' THEN 'Golden cross (50-day rises above 200-day)'
                  ELSE 'Death cross (50-day falls below 200-day)' END AS signal,
    COUNT(*)                         AS occurrences,
    AVG(next_year_return)            AS avg_return_next_year,
    AVG(CASE WHEN next_year_return > 0 THEN 1.0 ELSE 0.0 END) AS share_positive_next_year,
    max(date)                        AS most_recent
FROM signals
WHERE previous_position IS NOT NULL AND position <> previous_position
GROUP BY position
ORDER BY signal DESC;
