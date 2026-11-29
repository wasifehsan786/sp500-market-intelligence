-- Question: List every bear market (a fall of 20% or more), with its peak, trough and recovery.
-- Techniques: gaps-and-islands. Each new all-time high starts a new "island"; a running SUM
-- of new-high flags numbers the islands. Each island's deepest point is a drawdown episode,
-- and the next island's first day is the recovery date (LEAD).

WITH drawdowns AS (
    SELECT
        date,
        close / MAX(close) OVER (ORDER BY date ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) - 1 AS drawdown
    FROM index_prices
),
islands AS (
    SELECT
        *,
        SUM(CASE WHEN drawdown = 0 THEN 1 ELSE 0 END) OVER (ORDER BY date) AS island
    FROM drawdowns
),
episodes AS (
    SELECT
        island,
        min(date)                 AS peak,
        arg_min(date, drawdown)   AS trough,
        min(drawdown)             AS depth,
        max(date)                 AS last_day_below_peak,
        max(drawdown)             AS highest_point
    FROM islands
    GROUP BY island
)
SELECT
    peak,
    trough,
    -- recovery = the next new high, unless the index has not recovered yet
    LEAD(peak) OVER (ORDER BY peak)                      AS recovery,
    depth,
    datediff('day', peak, trough)                         AS days_to_trough,
    datediff('day', peak, LEAD(peak) OVER (ORDER BY peak)) AS days_peak_to_recovery
FROM episodes
QUALIFY depth <= -0.20
ORDER BY peak;
