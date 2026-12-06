# Data Dictionary

All tables are built by `run_pipeline.py` from the raw downloads in `data/raw` (Yahoo Finance and Wikipedia). Prices are in US dollars.

## Data model (Power BI star schema)

The Power BI report and `scripts/export_powerbi.py` use this model. Facts hold one row per trading day; dimensions describe dates, stocks and companies.

```mermaid
erDiagram
    dim_date ||--o{ fact_index_daily : date
    dim_date ||--o{ fact_stock_daily : date
    dim_date ||--o{ fact_benchmark_daily : date
    dim_stock ||--o{ fact_stock_daily : ticker
    dim_date {
        date date PK
        int year
        string quarter
        int month_number
        string month
        string year_month
        string decade
        string weekday
        bool is_trading_day
    }
    fact_index_daily {
        date date FK
        float close "S&P 500 price index"
        float total_return_close "with dividends, from 1988"
        float daily_return
        float drawdown "fall from the previous peak"
    }
    fact_stock_daily {
        date date FK
        string ticker FK
        float close
        float adj_close "adjusted for dividends and splits"
        float volume
        float daily_return
    }
    fact_benchmark_daily {
        date date FK
        float spy_adj_close "SPY with dividends reinvested"
        float daily_return
    }
    dim_stock {
        string ticker PK
        string company
        string sector
        string sub_industry
    }
    dim_company {
        string symbol PK
        string company
        string sector
        string sub_industry
        string headquarters
        date date_added
        int founded_year
        float market_cap
        float index_weight
        int size_rank
    }
```

`dim_company` (all 503 index members) stands alone: it feeds the sector and concentration pages. `bear_markets` is a small lookup table of every fall of 20% or more.

## Cleaned tables (`data/cleaned`)

### `sp500_index_clean` — S&P 500 price index, one row per trading day (24,850 rows, 30 Dec 1927 onward)

| Column | Type | Meaning |
|---|---|---|
| `Date` | date | Trading day |
| `Open`, `High`, `Low`, `Close` | float | Index level. Before 1962 many rows have only a close, copied into the other three |
| `Volume` | int | Shares traded; zero before 1950 (not recorded) |
| `Dividends`, `Stock Splits` | float | Always 0 for an index (kept from the source) |

### `top20_stocks_clean_long` — the 20 largest US stocks, one row per stock per trading day (59,980 rows, from 2 Jan 2015)

| Column | Type | Meaning |
|---|---|---|
| `date` | date | Trading day |
| `ticker` | string | Stock symbol, e.g. NVDA |
| `open`, `high`, `low`, `close` | float | Prices as traded |
| `adj_close` | float | Close adjusted for dividends and splits; all returns use this |
| `volume` | float | Shares traded |

`top20_stocks_clean_wide` holds the same `adj_close` values with one column per ticker.

### `sp500_companies_clean` — current index members, one row per share class (503 rows)

| Column | Type | Meaning |
|---|---|---|
| `symbol` | string | Ticker (GOOG and GOOGL are both listed) |
| `security` | string | Company name |
| `gics_sector`, `gics_sub_industry` | string | Global Industry Classification Standard sector and sub-industry |
| `headquarters_location` | string | City, state |
| `date_added` | date | When it joined the index |
| `cik` | int | SEC company identifier |
| `founded`, `founded_year` | string / int | Founding year as given, and as a number |

## Raw downloads (`data/raw`)

| File | Source | Notes |
|---|---|---|
| `sp500_index.csv` | Yahoo Finance `^GSPC` | Price index, daily |
| `sp500_total_return.csv` | Yahoo Finance `^SP500TR` | Total-return index, from 1988 |
| `spy_total_return.csv` | Yahoo Finance `SPY` | Adjusted close of the S&P 500 ETF, used as the investable benchmark |
| `top20_stocks.csv` | Yahoo Finance | 20 stocks, daily |
| `sp500_companies.csv` | Wikipedia | Current constituents |
| `sp500_market_caps.csv` | Yahoo Finance | Market cap of every constituent on the download date |
| `download_log.csv` | pipeline | When each file was downloaded and its row count |

## Key measures

| Measure | Definition |
|---|---|
| CAGR | (end value ÷ start value)^(1 ÷ years) − 1, with years = days ÷ 365.25 |
| Volatility | Standard deviation of daily returns × √252 |
| Sharpe ratio | (annualized return − risk-free rate) ÷ volatility; risk-free rate set in `config.toml` (2%) |
| Sortino ratio | As Sharpe, but dividing by downside volatility only |
| Drawdown | Fall from the highest close so far |
| Value at Risk (95%, 99%) | The daily loss exceeded on 5% / 1% of days, historical and normal-model versions |
| Beta, alpha | CAPM beta and annualized Jensen's alpha of each stock's daily returns against SPY's |
| Index weight | Company market cap ÷ total market cap of all members (approximates S&P's float-adjusted weights) |
