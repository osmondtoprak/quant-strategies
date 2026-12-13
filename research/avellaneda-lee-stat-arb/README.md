# Statistical arbitrage · Run 3

AVELLANEDA-LEE | DIES | SHARPE ALL / LOCKED N/A / N/A (PCA pre-lock -0.88) | MAX DD -39.72% | T-STAT -4.24 | all 24 lost | NEXT TEST lower turnover

**PCA ranked first by next-close Sharpe. Both versions failed.** All 24 grid runs lost money above cash after costs. No locked data were opened. The verdict reports the leading baseline only.

[Paper audit](AUDIT.md) · [Frozen protocol](protocol.md) · [Daily net series](daily_grid.csv) · [All metrics](summary.csv)

## 2000-01-03 through 2024-12-11

| Model | CAGR | Vol | Sharpe | Max DD | Monthly t | Hold (days) | Turnover / yr | Hedge / yr | Trades |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| PCA | -1.68% | 1.92% | -0.877 | -39.72% | -4.24 | 8.73 | 27.65× | 6.89× | 15,952 |
| ETF | -2.06% | 2.10% | -0.981 | -43.38% | -5.23 | 10.05 | 32.55× | 14.30× | 13,915 |

![Net excess wealth and drawdowns](comparison.png)

Turnover sums every purchase and sale as a fraction of pre-trade NAV, including hedge changes. A round trip of the entire book counts twice. Holding time counts trading intervals per stock episode. Both models use the same 65-slot allocation and gross cap. Cash is removed before compounding each net return. This chart is an excess-return index.

- PCA trading charges averaged 2.77% of NAV per year, measured as mean daily cost times 252.
- ETF trading charges averaged 3.26% of NAV per year, measured as mean daily cost times 252.

## Stress months

| Month | Model | Net return | Within-month DD | Mean hold of exits | Monthly turnover |
|---|---|---:|---:|---:|---:|
| 2007-08 | ETF | -0.024% | -0.65% | 8.11 | 2.59× |
| 2007-08 | PCA | -0.175% | -0.53% | 5.27 | 2.99× |
| 2020-03 | ETF | +2.398% | -1.37% | 7.48 | 5.02× |
| 2020-03 | PCA | -0.930% | -1.71% | 11.17 | 3.01× |

## Opening bands and costs

Each cell gives after-cost CAGR and Sharpe. Exit bands remain fixed.

| Window | Entry | ETF 10 bp | ETF 20 bp | PCA 10 bp | PCA 20 bp |
|---:|---:|---:|---:|---:|---:|
| 60 | ±1.00 | -3.03% / -1.314 | -7.16% / -3.179 | -2.82% / -1.328 | -6.32% / -3.038 |
| 60 | ±1.25 | -2.06% / -0.981 | -5.19% / -2.526 | -1.68% / -0.877 | -4.36% / -2.314 |
| 60 | ±1.50 | -1.59% / -0.897 | -3.94% / -2.251 | -1.43% / -0.860 | -3.42% / -2.085 |
| 120 | ±1.00 | -2.92% / -1.351 | -6.01% / -2.831 | -2.37% / -1.202 | -4.96% / -2.552 |
| 120 | ±1.25 | -2.06% / -1.064 | -4.32% / -2.266 | -1.37% / -0.759 | -3.27% / -1.841 |
| 120 | ±1.50 | -1.55% / -0.919 | -3.14% / -1.885 | -1.15% / -0.730 | -2.53% / -1.619 |

The nearest-setting rule cannot rescue a negative baseline. The absolute profitability and t-statistic gates failed independently.

## Execution sensitivity

- Same-close ETF returned -1.66% annualized with Sharpe -0.788.
- Same-close PCA returned -1.71% annualized with Sharpe -0.904.

The ranking reverses under the paper’s same-close assumption. It requires trading on closing prices used to compute the signal. Rely on next-close execution for the verdict.

Daily grid columns identify model, window, opening threshold, one-way cost in basis points and fill lag. Individual model files contain daily cost and turnover, hedge targets and stock entry/exit dates. See [coverage](inputs.csv), [daily eligibility](universe.csv) and [verification](check.py).
