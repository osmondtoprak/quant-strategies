# Avellaneda–Lee · U.S. equities

**DIES. PCA lost less.** Over 6,276 trading sessions, the sector ETF book lost 40.91% relative to cash and the fixed PCA book lost 33.41%. Every one of the 24 pre-specified tests lost money after costs. The last 24 months stayed sealed. No orders were created.

[Paper and code audit](AUDIT.md) · [Frozen protocol](protocol.md) · [Reproduction](REPRODUCE.md) · [Test results](summary.csv) · [Gate](gate.csv) · [Holdout record](holdout.json)

![Net excess wealth above cash for both methods and their daily paths in the two stress months](comparison.png)

## Head-to-head comparison

**2000-01-03 through 2024-12-11** · 65 fixed U.S. stocks · 9 sector funds and SPY · 60 sessions · ±1.25 entry · 10 bp per side. The ETF book regresses each stock on one assigned fund and trades the corresponding hedge. PCA regresses stocks on the leading 15 eigenportfolios of the rolling correlation matrix. Following [§5.3](AUDIT.md#the-pca-hedge), the PCA portfolio trades SPY daily. The first possible fill is the close after the signal.

| Metric | Sector ETFs | PCA + SPY |
|---|---:|---:|
| Compounded net excess return | -40.91% | -33.41% |
| Net excess CAGR | -2.09% | -1.62% |
| Annual volatility | 2.09% | 1.91% |
| Annualized Sharpe | -1.002 | -0.846 |
| Maximum drawdown | -43.74% | -39.05% |
| Drawdown low | 2024-11-06 | 2024-08-12 |
| Monthly t-statistic | -5.26 | -3.90 |
| Stock round trips | 13,910 | 15,927 |
| Mean holding days | 10.05 | 8.73 |
| Median holding days | 8 | 6 |
| Annual turnover × equity | 31.63 | 26.63 |
| Stock turnover × | 17.24 | 19.73 |
| Hedge turnover × | 14.39 | 6.90 |
| Annual fee and slippage charge | 3.16% | 2.66% |
| Peak gross exposure | 94.67% | 78.91% |
| Separate hedge trades | 51,224 | 6,276 |
| Positive complete years | 4/24 | 4/24 |

Every return here is in excess of the daily cash rate, after commissions and slippage on both legs. Turnover counts purchases and sales, including the final closeout, as multiples of equity before trading. A full round trip counts twice. Holding days measure the number of trading intervals from a stock fill to its exit. Partial December enters the daily results. The t-statistic uses 299 complete monthly observations. The verdict uses development drawdown and t. Full-history and locked statistics are unavailable.

[Daily ETF book](ETF_daily.csv) · [Daily PCA book](PCA_daily.csv) · [ETF trades](ETF_trades.csv) · [PCA trades](PCA_trades.csv) · [ETF monthly](ETF_monthly.csv) · [PCA monthly](PCA_monthly.csv) · [Annual results](years.csv) · [Comparisons](comparison.csv)

### What separated the two books

Annual hedge turnover fell from 14.39× equity with sector funds to 6.90× with SPY. Stock turnover rose from 17.24× to 19.73×. Compared with the ETF book, PCA saved 75.0 bp in annual hedge costs and spent 24.9 bp more on stock trades. The net cost saving of 50.1 bp was close to the 47.7 bp difference in annualized mean daily net returns. The two books held different stocks, so this is an accounting comparison. It cannot isolate a causal hedge effect. [Cost breakdown](costs.csv) · [ETF hedge trades](ETF_hedge_trades.csv.gz) · [SPY hedge trades](PCA_hedge_trades.csv.gz).

Both books lost ground after the publication year. From 2011-01-03 the net Sharpe ratios were -1.561 for ETFs and -1.255 for PCA. The relative lead is uncertain. Resampling the same 299 complete months for both books in circular 12-month blocks gave a PCA-minus-ETF Sharpe gap of +0.151 with a 95% interval of [-0.233, +0.536]. The 10,000 draws measure sampling variation conditional on these stocks and assumptions. [Periods](eras.csv) · [Paired resampling](ranking_interval.csv).

## Stress months

| Month | Model | Net | Stock pp | Hedge pp | Max DD | Hold days | Turn × | Hedge × |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| August 2007 | ETF | -0.03% | +0.041 | -0.071 | -0.63% | 8.11 | 2.48 | 1.09 |
| August 2007 | PCA | -0.17% | +0.164 | -0.329 | -0.51% | 5.27 | 2.90 | 0.58 |
| March 2020 | ETF | +2.31% | +4.511 | -2.203 | -1.34% | 7.48 | 4.51 | 1.92 |
| March 2020 | PCA | -1.07% | -0.278 | -0.796 | -1.70% | 11.17 | 2.44 | 0.60 |

The stock and hedge contributions include costs. They sum to the compounded return before rounding. Drawdown restarts at the prior month-end. The holding column uses exits during that month. Turnover is for the month alone. In August both stock sleeves earned money and both hedges more than offset those gains. In March the sector book’s stocks earned 4.51 percentage points while the hedge cost 2.20 points including its trading charges. In March both PCA sleeves lost money. [Stress attribution](stress_months.csv) · [Every tested setting](crisis.csv).

## All requested attacks

Each cell gives **net CAGR / annualized Sharpe**. The entire grid combines both windows, three entry bands and both cost levels. Long and short exits stay at −0.50 and +0.75. The speed filter stays above 8.4 per year.

| Days | Open | ETF 10 bp | PCA 10 bp | ETF 20 bp | PCA 20 bp |
|---|---:|---:|---:|---:|---:|
| 60 | ±1.00 | -3.08% / -1.347 | -2.80% / -1.329 | -7.10% / -3.174 | -6.19% / -2.994 |
| 60 | ±1.25 | -2.09% / -1.002 | -1.62% / -0.846 | -5.14% / -2.511 | -4.20% / -2.236 |
| 60 | ±1.50 | -1.64% / -0.938 | -1.39% / -0.841 | -3.91% / -2.268 | -3.30% / -2.030 |
| 120 | ±1.00 | -2.87% / -1.342 | -2.36% / -1.197 | -5.87% / -2.788 | -4.85% / -2.497 |
| 120 | ±1.25 | -2.04% / -1.064 | -1.37% / -0.755 | -4.23% / -2.232 | -3.19% / -1.789 |
| 120 | ±1.50 | -1.54% / -0.924 | -1.15% / -0.733 | -3.07% / -1.865 | -2.47% / -1.589 |

Doubling fees and slippage reduced annual growth by 3.05 percentage points for the baseline ETF book and 2.58 for PCA. Both development t-statistics fall below the required 2.0. All 8 neighbor checks missed their literal half-Sharpe thresholds. The four ordinary-cost neighbors per model were 60/1.00, 60/1.50, 120/1.25 and 120/1.00. The tied alternative 120/1.50 also lost money. The losses at double costs alone prevent opening the holdout.

[Full grid with trade counts, durations, drawdowns and turnover](summary.csv) · [Monthly returns](monthly.csv) · [Daily returns](daily.csv.gz) · [Checks per case](gate.csv)

## What changes under other implementations?

| Separate diagnostic | Net CAGR | Sharpe | Max DD | Annual turn × |
|---|---:|---:|---:|---:|
| ETF daily reset | -2.07% | -0.987 | -43.53% | 32.54 |
| ETF same close | -1.73% | -0.834 | -40.73% | 31.59 |
| PCA daily reset | -1.70% | -0.888 | -39.97% | 27.61 |
| PCA same close | -1.61% | -0.860 | -37.01% | 26.64 |
| Variable PCA, 55% variance | -1.71% | -0.718 | -38.88% | 25.10 |
| 15 factors hedged in stocks, daily reset | -3.56% | -1.968 | -60.30% | 45.32 |

With same-close fills the ETF version ranks first by Sharpe. This timing assumes that a trader can both observe and trade the closing print. For the basket experiment, the hedge trades the stocks that make up all 15 factors, netting offsetting orders in each issuer. Compare that row to the daily-reset PCA run. The variable model chose a median of 6 components. The fixed 15 explained a median 72.4% of variance. These checks were excluded from the winner selection. [Estimation history](estimation_days.csv) · [Daily basket](Basket_daily.csv) · [All diagnostics including double costs](summary.csv).

### Scope and reliability

- The repo list and current sector assignments introduce selection bias. Requiring 252 valid returns in both models also delays eligibility. The paper’s broader, historically screened universe could produce different results. Rates use lagged FRED DGS3MO. Fractional execution at closing marks, reinvested distributions and equal borrowing and lending rates are assumptions. Hard-to-borrow charges, extra impact and taxes are omitted. [Universe](universe.csv) · [Input hashes](inputs.csv) · [Unavailable fills](blocked.csv).
- The prior study was known before the rebuild. Replaying its archived inputs matched its daily net returns within 6.51e-16. After the price refresh and volume screen, sizing only new positions changed annual growth by -2.17 bp for ETF and +8.23 bp for PCA. [Step-by-step reconciliation](reconciliation.csv).
- [Fit checks](fit_checks.csv) covered 6,277 signal dates and 389,083 eligible stock-days per specification. [Boundary cases](threshold_checks.csv) tested 81 state transitions. [Trade checks](book_checks.csv) recomputed costs and hedge fills independently using adjusted shares. [Public-file checks](published_checks.csv) reconciled 34 cases and 213,384 daily rows.

AVELLANEDA-LEE | DIES | SHARPE ALL / LOCKED N/A / N/A (PCA pre-lock -0.85) | MAX DD -39.05% | T-STAT -3.90 | all 24 lost after costs | NEXT TEST hedge rebalance bands
