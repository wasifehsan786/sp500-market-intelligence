-- Question: How does each sector's share of companies compare with its share of index value?
-- Techniques: LEFT JOIN, deduplicating share classes with QUALIFY ROW_NUMBER() OVER (PARTITION BY cik),
-- shares of total with SUM() OVER ()

WITH by_company AS (
    -- One row per company: GOOGL/GOOG, FOXA/FOX and NWSA/NWS share a company (CIK),
    -- and Yahoo reports the whole company's market cap for each class
    SELECT c.cik, c.gics_sector, m.market_cap
    FROM companies c
    LEFT JOIN market_caps m USING (symbol)
    QUALIFY ROW_NUMBER() OVER (PARTITION BY c.cik ORDER BY m.market_cap DESC NULLS LAST) = 1
),
company_counts AS (
    -- Company counts use every listed symbol, as in notebook 04
    SELECT gics_sector, COUNT(*) AS symbols FROM companies GROUP BY gics_sector
)
SELECT
    b.gics_sector                                              AS sector,
    cc.symbols                                                 AS companies,
    cc.symbols / SUM(cc.symbols) OVER ()                       AS share_of_companies,
    SUM(b.market_cap) / SUM(SUM(b.market_cap)) OVER ()         AS share_of_value,
    SUM(b.market_cap) / SUM(SUM(b.market_cap)) OVER () - cc.symbols / SUM(cc.symbols) OVER () AS difference
FROM by_company b
JOIN company_counts cc USING (gics_sector)
GROUP BY b.gics_sector, cc.symbols
ORDER BY share_of_value DESC;
