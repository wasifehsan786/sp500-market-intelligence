# Business Requirements: S&P 500 Market Intelligence

This document sets out what the project had to deliver, for whom, and how each requirement was met. The stakeholder is an illustrative client role used to frame the analysis; the data and results are real.

## 1. Background and decision

A wealth advisor is building the US equity allocation for a client with a long horizon. There are three options:

1. **Index core:** a low-cost S&P 500 index fund.
2. **Stock picks:** a basket of today's largest companies.
3. **Mix:** an index core with a capped set of stock picks.

The advisor needs evidence on long-run returns, the size and length of falls, how diversified the index really is, and whether picking big stocks has beaten the index once risk is counted.

**Out of scope:** tax, fees of specific funds, non-US equities, bonds and individual client suitability. Nothing here is investment advice.

## 2. Stakeholders

| Stakeholder | Interest | What they need from the project | Influence |
|---|---|---|---|
| Wealth advisor (primary user) | Recommend an allocation they can defend | Clear answer, key numbers, charts for client meetings | High |
| Client | Grow savings without unbearable losses | Plain-language summary of return and worst-case falls | High |
| Investment committee / compliance | Advice is evidence-based and not misleading | Documented method, data sources, limitations, reproducibility | Medium |
| Analyst (project owner) | Maintain the analysis | Automated refresh, tests, data checks | Medium |

## 3. Business questions

| # | Question | Answered in |
|---|---|---|
| Q1 | What has owning the S&P 500 delivered since 1927, with and without dividends? | Notebook 04, Streamlit *Market*, Power BI *Market Overview* |
| Q2 | How deep and how long were the falls, and how long did recovery take? | Notebook 05, Streamlit *Risk*, Power BI *Risk* |
| Q3 | How concentrated is the index by sector and by company today? | Notebook 04, Streamlit *Sectors*, Power BI *Sectors & Concentration* |
| Q4 | Did today's 20 largest stocks beat the index since 2015, before and after risk? | Notebook 05, Streamlit *Stocks*, Power BI *Stock Comparison* |
| Q5 | Does a basket of those stocks need rebalancing, and does diversification hold in a crash? | Notebook 05, Streamlit *Portfolio* |

## 4. User stories and acceptance criteria

**US-1: Long-run return.** As an advisor, I want the index's long-run growth with and without dividends, so that I can show the client what the core holding has delivered.
- Price CAGR is shown from 30 Dec 1927 and total-return CAGR from 1988, both to the latest trading day.
- "Growth of $10,000" is shown for both, and the user can change the start and end year.
- Figures match the Python results to within 0.01 percentage points (checked by tests).

**US-2: Worst-case falls.** As an advisor, I want every bear market with its depth and recovery time, so that the client can plan cash needs for a large fall.
- Every fall of 20% or more from a peak is listed with peak date, trough date, depth and years to recover.
- Bear markets are shaded on the long-run chart.

**US-3: Concentration.** As an advisor, I want sector and company weights compared with company counts, so that I can explain the index's real technology exposure.
- Each sector shows its share of companies and its share of index value.
- The share held by the top N companies is shown, with N selectable.

**US-4: Stock picks vs index.** As an advisor, I want each large stock compared with the S&P 500 on return and risk, so that I can judge whether picking beats owning the index.
- Each stock shows total return, CAGR, volatility, Sharpe ratio, Sortino ratio and beta against SPY over the same period.
- A stock "beats" the index only when its Sharpe ratio is above the index's, not just its return.
- Survivorship bias is stated next to the comparison.

**US-5: Portfolio behaviour.** As an advisor, I want to see a portfolio of the stocks with and without rebalancing, so that I can recommend position caps.
- Back-tests use only data available at each rebalance date (no look-ahead).
- Weight drift of a buy-and-hold portfolio is shown, as well as the share of profit from each stock.

**US-6: Trustworthy and current.** As compliance, I want the data checked and refreshed on a schedule, so that client material is never based on stale or broken data.
- The pipeline stops if any of the 25 data checks fails.
- Data refreshes automatically each month and the app updates only when all tests pass.
- Sources and limitations are documented in the README.

## 5. KPI definitions

The same definitions are used in Python (`src/sp500`), SQL and Power BI (`powerbi/measures.dax`). The full list of 59 measures is in the [data dictionary](data_dictionary.md).

| KPI | Definition | Unit | Used for |
|---|---|---|---|
| Price CAGR | (Last close / first close)^(1 / years) − 1 | % a year | Q1 |
| Total-return CAGR | CAGR of the total-return index (dividends reinvested) | % a year | Q1 |
| Growth of $10,000 | 10,000 × last value / first value | $ | Q1 |
| Annualised volatility | Standard deviation of daily returns × √252 | % | Q2, Q4 |
| Maximum drawdown | Largest fall from a running peak to a later trough | % | Q2 |
| Years to recover | Years from a peak until the index closes above it again | years | Q2 |
| Sharpe ratio | (Annualised mean return − 2% risk-free rate) / annualised volatility | ratio | Q4, Q5 |
| Sortino ratio | (Annualised mean return − 2%) / annualised downside deviation | ratio | Q4 |
| Beta | Covariance of stock and SPY daily returns / variance of SPY returns | ratio | Q4 |
| Share of index value | Company or sector market cap / total index market cap | % | Q3 |
| Top-N share | Combined share of index value of the N largest companies | % | Q3 |
| Average pairwise correlation | Mean correlation across all pairs of the 20 stocks over a trailing 126 trading days (about six months) | ratio | Q5 |

## 6. Process: before and after

**Before (manual):** the advisor gathers prices by hand, builds one-off spreadsheets, and repeats the work each time the market moves.

```mermaid
flowchart LR
    A[Download prices<br/>by hand] --> B[Paste into<br/>spreadsheet] --> C[Calculate returns<br/>by hand] --> D[Make charts] --> E[Client meeting]
    E -. data goes stale .-> A
```

**After (this project):** one automated pipeline feeds every output, with checks that stop bad data reaching the advisor.

```mermaid
flowchart LR
    A[Monthly schedule<br/>GitHub Actions] --> B[Download prices,<br/>constituents, market caps]
    B --> C{25 data checks<br/>+ 73 tests pass?}
    C -- no --> X[Stop: nothing<br/>published]
    C -- yes --> D[Cleaned data<br/>Parquet]
    D --> E[Streamlit app]
    D --> F[Power BI report]
    D --> G[Executive report]
    E --> H[Advisor and<br/>client meeting]
    F --> H
    G --> H
```

## 7. Requirements traceability

| Requirement | Delivered by | Verified by |
|---|---|---|
| US-1 Long-run return | `src/sp500/metrics.py`, notebook 04, Streamlit *Market*, Power BI *Market Overview* | `tests/test_metrics.py`, SQL cross-check in notebook 06 |
| US-2 Worst-case falls | Drawdown functions, notebook 05, Streamlit *Risk*, Power BI *Risk* | `tests/test_risk_portfolio.py`, SQL gaps-and-islands query |
| US-3 Concentration | Notebook 04, Streamlit *Sectors*, Power BI *Sectors & Concentration* | `tests/test_sql.py` (SQL results match Python) |
| US-4 Stock picks vs index | Notebook 05, Streamlit *Stocks*, Power BI *Stock Comparison* | `tests/test_metrics.py` (Sharpe, Sortino, beta) |
| US-5 Portfolio behaviour | Back-test functions, Streamlit *Portfolio* | `tests/test_risk_portfolio.py` (no look-ahead) |
| US-6 Trustworthy and current | `scripts/validate_data.py`, `.github/workflows/` | CI runs on every push |

## 8. Assumptions and limitations

- Risk-free rate is a constant 2% a year.
- Weights use total market cap, which approximates S&P's float-adjusted weights.
- The 20 stocks are today's largest, so their past returns carry survivorship bias.
- Index data before 1957 is from a smaller predecessor index; dividends are only available from 1988.
