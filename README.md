# S&P 500 Market Intelligence

**What has owning the S&P 500 actually delivered since 1927, how concentrated is it today, and did picking today's biggest stocks beat simply owning the index?**

**Who it is for:** a wealth advisor deciding how to build a client's US equity allocation: a low-cost index fund at the core, a basket of today's mega-cap winners, or a mix of both. Every finding below is framed around that decision.

An end-to-end analytics project: a tested Python data pipeline, SQL analysis in DuckDB, an executive report, a five-page Streamlit app and a Power BI report, all built from one reproducible dataset.

[![tests](https://github.com/wasifehsan786/sp500-market-intelligence/actions/workflows/tests.yml/badge.svg)](https://github.com/wasifehsan786/sp500-market-intelligence/actions/workflows/tests.yml)
[![Open the dashboard](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://sp500-market-intelligence.streamlit.app)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

![Power BI report: market overview](images/powerbi_overview.png)

---

## Key Findings

| | Finding | Evidence |
|---|---|---|
| 1 | **The long-run return is real, and so are the falls.** | 6.3% a year on price since 1927, and 11.3% a year with dividends since 1988. Along the way: 12 bear markets, including an 86% fall in 1929–32 that took 25 years to recover. |
| 2 | **"500 companies" is far less diversified than it sounds.** | Information Technology is 15.1% of the companies but 33.1% of the value; the 10 largest companies hold 37.9%. |
| 3 | **Picking big winners mostly did not beat the index after risk.** | 14 of 20 of today's largest stocks beat the S&P 500 on total return since 2015, but only 10 did so per unit of risk (Sharpe ratio above 0.67). |
| 4 | **One stock drove most of the gain.** | In an equal-weight portfolio of the 20 stocks, NVIDIA produced 62% of the profit and grew from 5% to 60% of the portfolio. |
| 5 | **Diversification fails when it is needed most.** | The average correlation between the 20 stocks jumped from 0.30 to 0.71 in the March 2020 crash. |

## Recommendations

| # | Recommendation | Evidence |
|---|---|---|
| 1 | **Make a total-return index fund the core holding, and judge it on total return, not price.** | Dividends lifted the return from 9.0% to 11.3% a year since 1988, turning $10,000 into about $641,000 instead of $285,000. Only 10 of 20 of today's largest stocks beat the index per unit of risk. |
| 2 | **If the client wants stock picks, cap each position or rebalance at least once a year.** | Left alone, NVIDIA grew from 5% to 60% of an equal-weight portfolio. Rebalanced yearly over 2018–2026, the same 20 stocks had a Sharpe ratio of 1.12 against the index's 0.66, with a similar worst fall (-34.5% vs -33.7%). |
| 3 | **Check real technology exposure before adding more, and plan cash needs for a 50% fall.** | An S&P 500 fund is already 33.1% Information Technology and 37.9% in 10 companies. Four falls of 48% or more since 1928 each took 5 to 25 years to recover on price. |

The full write-up, with two further recommendations, is in the [executive report](notebooks/07_Executive_Report_And_Business_Insights.ipynb). For a one-page summary, see the [case study (PDF)](docs/case_study.pdf); the business requirements, user stories and KPI definitions are in the [requirements document](docs/requirements.md); every table, column and measure is described in the [data dictionary](docs/data_dictionary.md).

| The index since 1927 (log scale) | Total return by stock vs the S&P 500 |
|---|---|
| ![S&P 500 since 1927](images/01_sp500_historical_trend.png) | ![Total return by stock](images/06_total_return_by_stock.png) |
| **Share of companies vs share of value** | **Return vs risk** |
| ![Sector concentration](images/04b_sector_count_vs_weight.png) | ![Return vs risk](images/08_risk_vs_return.png) |

---

## What Is in the Project

| Part | What it shows |
|---|---|
| **Python pipeline** | One command (`python run_pipeline.py`) downloads the data, runs notebooks 01–07 in order and regenerates every chart. Reusable code lives in an installable package (`src/sp500`) rather than in the notebooks. |
| **Data quality** | An audit (notebook 01), 25 automated validation checks that stop the pipeline if they fail, and documented limitations, including a bad 1935 price that a SQL rule detected. |
| **Testing and CI** | 73 pytest tests covering the financial metrics, cleaning, SQL queries and the dashboard, run by GitHub Actions on every push. |
| **Financial analysis** | CAGR, volatility, Sharpe and Sortino ratios, drawdowns and recovery times, Value at Risk and Expected Shortfall, beta and alpha, rolling correlation, and portfolio backtests rebalanced without look-ahead (equal weight, minimum variance, efficient frontier). |
| **SQL** | 15 DuckDB queries (window functions, gaps-and-islands, `QUALIFY`) that answer the main questions again and are checked against the Python results. |
| **Streamlit app** | Five interactive pages, including a portfolio simulator. |
| **Power BI** | A four-page dark report on a star-schema model with 59 DAX measures. |
| **Executive report** | A short report whose headline figures are recalculated from the data every time it runs. |

```mermaid
flowchart LR
    A[Yahoo Finance<br/>Wikipedia] -->|download_data.py| B[data/raw<br/>fixed snapshot]
    B -->|01 audit<br/>02 clean<br/>03 model + 25 checks| C[data/cleaned<br/>Parquet]
    C --> D[04 EDA<br/>05 risk + portfolios]
    C --> E[06 SQL<br/>DuckDB, 15 queries]
    D --> F[07 executive report]
    E --> F
    C --> G[Streamlit app]
    C -->|export_powerbi.py| H[Power BI<br/>star schema]
```

---

## Dashboards

**Streamlit** ([live app](https://sp500-market-intelligence.streamlit.app)): market overview, sectors and concentration, stock comparison, risk, and a portfolio simulator that builds and backtests equal-weight, minimum-variance or custom portfolios against the index.

![Streamlit app walkthrough](images/streamlit_demo.gif)

![Streamlit portfolio simulator](images/dashboard_portfolio.png)

**Power BI** ([`powerbi/SP500_Market_Intelligence.pbix`](powerbi/SP500_Market_Intelligence.pbix)): four pages with sidebar navigation and filters, KPI tiles, a stock picker and colour-coded returns. The source is also saved in PBIP format (the `.Report` and `.SemanticModel` folders), so every page, visual and DAX measure can be reviewed as text. A [PDF](powerbi/SP500_Market_Intelligence.pdf) is included for anyone without Power BI. To refresh its data, run `python scripts/export_powerbi.py`.

| Sectors and concentration | Stock comparison | Risk |
|---|---|---|
| ![Sectors and concentration](images/powerbi_sectors.png) | ![Stock comparison](images/powerbi_stocks.png) | ![Risk](images/powerbi_risk.png) |

---

## Run It Yourself

```bash
python -m venv venv
venv\Scripts\activate              # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt    # installs src/sp500 and all dependencies

python run_pipeline.py             # notebooks 01-07, cleaned data and charts
pytest                             # 73 tests
streamlit run dashboard/app.py     # the dashboard, at http://localhost:8501
```

The raw data in `data/raw/` is a fixed snapshot, so results are reproducible; `data/raw/download_log.csv` records when each file was downloaded. Use `python run_pipeline.py --refresh` to download fresh data, or `--skip-download` to work offline. The analysis period, tickers and risk-free rate are set in `config.toml`.

---

## Project Structure

```text
├── notebooks/        01 audit · 02 cleaning · 03 modelling + validation · 04 EDA
│                     05 risk and portfolios · 06 SQL · 07 executive report
├── src/sp500/        config, data, clean, metrics, plots, validate, database
├── sql/              DuckDB build script + 15 analytical queries
├── dashboard/        Streamlit app (app.py + 5 pages in views/)
├── powerbi/          Power BI project, star-schema CSVs, DAX measures, theme, PDF
├── tests/            pytest suite
├── scripts/          download, validate and Power BI export scripts
├── data/raw/         downloaded snapshot        data/cleaned/  pipeline output
├── images/           every chart and dashboard screenshot
├── docs/             requirements, one-page case study (PDF), data dictionary with the data model, deployment guide
├── run_pipeline.py   one command for the whole analysis
└── config.toml       analysis period, tickers, risk-free rate
```

---

## My Decisions

The choices that shaped the results, and why I made them:

- **I named survivorship bias instead of hiding it.** The 20 stocks are today's largest companies, which flatters stock picking. I kept them because they are what an investor is tempted to buy now, but every stock result is read as a best case, and the conclusion (most did not beat the index after risk) holds even with that bias in their favour.
- **I kept the bad 1935 price and documented it.** A SQL rule (`sql/15_data_quality_price_spikes.sql`) flags one-day spikes that are more than 8 times the recent typical move and reversed the next day. It caught the 16 April 1935 close. Deleting or editing source data silently is worse than a documented, negligible error, so the row stays and the limitation is listed below.
- **I used DuckDB for the SQL layer.** It is a single file with no server, reads the cleaned Parquet files directly, and supports window functions and `QUALIFY`, so anyone can clone the repo and run all 15 queries. The SQL results are tested against the Python results, so the two cannot drift apart.
- **I report total return wherever dividends are available.** Price-only figures understate what investors earned by about 2.3 points a year, so the 1927 figures are labelled as price returns and the comparisons from 1988 and 2015 include dividends.
- **I rebalanced backtests without look-ahead.** Portfolio weights use only data available at each rebalance date, so the backtest results are not inflated by information from the future.

---

## Data and Limitations

| Dataset | Source | Coverage |
|---|---|---|
| S&P 500 price index (`^GSPC`) | Yahoo Finance | Daily, 30 Dec 1927 – 4 Dec 2026 |
| S&P 500 total-return index (`^SP500TR`) and SPY | Yahoo Finance | Daily, from 1988 and 2015 |
| 20 large stocks (adjusted for dividends and splits) | Yahoo Finance | Daily, 2 Jan 2015 – 4 Dec 2026 |
| Constituents, sectors and market caps | Wikipedia, Yahoo Finance | Current list of 503 index members (500 companies) |

- **Refresh.** A GitHub Actions workflow (`.github/workflows/refresh-data.yml`) re-downloads all the data on the 2nd of each month, re-runs the pipeline, tests and 25 data checks, and, only if everything passes, commits the new data, which updates the live app. The figures quoted in this README are as of 4 Dec 2026.

- **Dividends.** Long-run index figures are price returns; dividends are only available from 1988, when the total-return index starts.
- **Early history.** Data before March 1957 comes from a smaller predecessor index. Early rows have closing prices only, and volume is missing until 1949.
- **Survivorship bias.** The 20 stocks are the largest companies **today**, so their past returns overstate what an investor in 2015 could have expected.
- **Weights.** Sector and company weights use total market cap, which approximates S&P's official float-adjusted weights.
- **One bad price.** The 16 April 1935 close (8.22) is almost certainly an error in the source; it is kept and documented, and its effect on the results is negligible.

The data is used for educational analysis only. This project is not investment advice.

---

## Tools

Python (pandas, NumPy, SciPy, Matplotlib, seaborn) · DuckDB SQL · Streamlit and Plotly · Power BI (DAX, TMDL/PBIR) · pytest and GitHub Actions · Jupyter

## Author

**Wasif Ehsan** · Data and Business Analyst (MS Business Analytics) · [GitHub @wasifehsan786](https://github.com/wasifehsan786) · [LinkedIn](https://www.linkedin.com/in/wasif-ehsan/) · [wasifehsan2864@gmail.com](mailto:wasifehsan2864@gmail.com)

Licensed under the [MIT License](LICENSE).
