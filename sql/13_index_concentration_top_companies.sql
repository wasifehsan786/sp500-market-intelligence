-- Question: How much of the index's value sits in its largest companies?
-- Techniques: deduplication with QUALIFY, ranking, running (cumulative) share with SUM() OVER (ORDER BY ...)

WITH by_company AS (
    SELECT c.cik, c.symbol, c.security, c.gics_sector, m.market_cap
    FROM companies c
    JOIN market_caps m USING (symbol)
    WHERE m.market_cap > 0
    QUALIFY ROW_NUMBER() OVER (PARTITION BY c.cik ORDER BY m.market_cap DESC) = 1
),
ranked AS (
    SELECT
        *,
        ROW_NUMBER() OVER (ORDER BY market_cap DESC)                 AS size_rank,
        market_cap / SUM(market_cap) OVER ()                         AS weight,
        SUM(market_cap) OVER (ORDER BY market_cap DESC) / SUM(market_cap) OVER () AS cumulative_weight
    FROM by_company
)
SELECT size_rank, symbol, security, gics_sector, market_cap / 1e9 AS market_cap_billions, weight, cumulative_weight
FROM ranked
WHERE size_rank <= 25
ORDER BY size_rank;
