-- Question: What was each stock's worst fall from a peak, and when did it bottom?
-- Techniques: running maximum partitioned by ticker, arg_min to find the trough date and the peak before it

WITH running AS (
    SELECT
        ticker,
        date,
        adj_close,
        MAX(adj_close) OVER (PARTITION BY ticker ORDER BY date
                             ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_peak
    FROM stock_prices
),
worst AS (
    SELECT
        ticker,
        min(adj_close / running_peak - 1)               AS max_drawdown,
        arg_min(date, adj_close / running_peak - 1)     AS trough_date,
        arg_min(running_peak, adj_close / running_peak - 1) AS peak_price
    FROM running
    GROUP BY ticker
)
SELECT
    w.ticker,
    w.max_drawdown,
    (SELECT max(r.date) FROM running r
      WHERE r.ticker = w.ticker AND r.date <= w.trough_date AND r.adj_close = w.peak_price) AS peak_date,
    w.trough_date
FROM worst w
ORDER BY max_drawdown;
