-- Question: Are there one-day price spikes that look like data errors rather than real market moves?
-- Rule: flag a day when (1) the move is more than 8 times the typical daily move of the previous
-- 20 trading days, and (2) the next close undoes it, returning within 1.5% of the previous close.
-- Real crashes happen in already-volatile markets and are rarely fully reversed the next day,
-- so they are not flagged; a single bad price in a calm market is.
-- Techniques: LAG/LEAD over a named WINDOW, rolling STDDEV over the preceding 20 rows

WITH daily AS (
    SELECT
        date,
        close,
        LAG(close)  OVER w AS previous_close,
        LEAD(close) OVER w AS next_close,
        close / LAG(close) OVER w - 1 AS r
    FROM index_prices
    WINDOW w AS (ORDER BY date)
),
with_context AS (
    SELECT
        *,
        STDDEV_SAMP(r) OVER (ORDER BY date ROWS BETWEEN 20 PRECEDING AND 1 PRECEDING) AS prior_volatility
    FROM daily
)
SELECT
    date,
    previous_close,
    close,
    next_close,
    r                                AS move,
    r / prior_volatility             AS move_in_prior_std_devs,
    next_close / previous_close - 1  AS net_two_day_move
FROM with_context
WHERE abs(r / prior_volatility) > 8
  AND abs(next_close / previous_close - 1) < 0.015
ORDER BY date;
