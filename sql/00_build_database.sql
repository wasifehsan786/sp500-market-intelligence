-- Build the analysis database from the cleaned and raw files.
-- Run by sp500.database.build(); {clean_dir} and {raw_dir} are filled in with the project's folders.

-- S&P 500 price index, one row per trading day (1927-2026)
CREATE OR REPLACE TABLE index_prices AS
SELECT
    CAST("Date" AS DATE) AS date,
    "Open"   AS open,
    "High"   AS high,
    "Low"    AS low,
    "Close"  AS close,
    "Volume" AS volume
FROM read_parquet('{clean_dir}/sp500_index_clean.parquet')
ORDER BY date;

-- S&P 500 total return index (dividends reinvested), 1988-2026
CREATE OR REPLACE TABLE index_total_return AS
SELECT CAST("Date" AS DATE) AS date, "Close" AS close
FROM read_csv('{raw_dir}/sp500_total_return.csv')
ORDER BY date;

-- The 20 stocks, one row per stock per trading day (2015-2026)
CREATE OR REPLACE TABLE stock_prices AS
SELECT CAST(date AS DATE) AS date, ticker, open, high, low, close, adj_close, volume
FROM read_parquet('{clean_dir}/top20_stocks_clean_long.parquet')
ORDER BY ticker, date;

-- SPY with dividends reinvested: the benchmark for the stocks
CREATE OR REPLACE TABLE benchmark_spy AS
SELECT CAST("Date" AS DATE) AS date, adj_close
FROM read_csv('{raw_dir}/spy_total_return.csv')
ORDER BY date;

-- S&P 500 constituents
CREATE OR REPLACE TABLE companies AS
SELECT symbol, security, gics_sector, gics_sub_industry, headquarters_location,
       CAST(date_added AS DATE) AS date_added, cik, founded, founded_year
FROM read_parquet('{clean_dir}/sp500_companies_clean.parquet');

-- Market cap of each constituent (snapshot on the download date)
CREATE OR REPLACE TABLE market_caps AS
SELECT symbol, market_cap, CAST(as_of AS DATE) AS as_of
FROM read_csv('{raw_dir}/sp500_market_caps.csv');
