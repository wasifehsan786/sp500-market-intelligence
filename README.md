# S&P 500 Market Intelligence

**What has owning the S&P 500 actually delivered since 1927, how concentrated is it today, and did picking today's biggest stocks beat simply owning the index?**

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
| 1 | **The long-run return is real, and so are the falls.** | 6.3% a year on price since 1927, and 11.4% a year with dividends since 1988. Along the way: 12 bear markets, including an 86% fall in 1929–32 that took 25 years to recover. |
| 2 | **"500 companies" is far less diversified than it sounds.** | Information Technology is 14.7% of the companies but 33.6% of the value; the 10 largest companies hold 38.8%. |
| 3 | **Picking big winners mostly did not beat the index after risk.** | 13 of 20 of today's largest stocks beat the S&P 500 on total return since 2015, but only 9 did so per unit of risk (Sharpe ratio above 0.70). |
| 4 | **One stock drove most of the gain.** | In an equal-weight portfolio of the 20 stocks, NVIDIA produced 71% of the profit and grew from 5% to 69% of the portfolio. |
| 5 | **Diversification fails when it is needed most.** | The average correlation between the 20 stocks jumped from 0.30 to 0.71 in the March 2020 crash. |

The full write-up, with recommendations, is in the [executive report](notebooks/07_Executive_Report_And_Business_Insights.ipynb).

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

![Streamlit portfolio simulator](images/dashboard_portfolio.png)

**Power BI** (`powerbi/SP500_Market_Intelligence.pbip`): four pages with sidebar navigation and filters, KPI tiles, a stock picker and colour-coded returns. A [PDF](powerbi/SP500_Market_Intelligence.pdf) is included for anyone without Power BI. To open or rebuild it, see the [Power BI guide](docs/powerbi_guide.md).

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
├── docs/             Power BI guide, dashboard deployment guide
├── run_pipeline.py   one command for the whole analysis
└── config.toml       analysis period, tickers, risk-free rate
```

---

## Data and Limitations

| Dataset | Source | Coverage |
|---|---|---|
| S&P 500 price index (`^GSPC`) | Yahoo Finance | Daily, 30 Dec 1927 – 20 Jul 2026 |
| S&P 500 total-return index (`^SP500TR`) and SPY | Yahoo Finance | Daily, from 1988 and 2015 |
| 20 large stocks (adjusted for dividends and splits) | Yahoo Finance | Daily, 2 Jan 2015 – 20 Jul 2026 |
| Constituents, sectors and market caps | Wikipedia, Yahoo Finance | Current list of 503 index members (500 companies) |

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

**Wasif Ehsan** · Business Analytics · [GitHub @wasifehsan786](https://github.com/wasifehsan786)

Licensed under the [MIT License](LICENSE).
