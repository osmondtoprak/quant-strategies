# Time series momentum · replication of Run 1

AQR-TSMOM | DIES | SHARPE ALL / LOCKED N/A / N/A (pre-lock 0.42) | MAX DD -26.26% | T-STAT 2.54 | 5 short-window losses | NEXT TEST independent ETF universe

The annual trend earned 4.27% annualized above cash after costs, but all one-month settings and two three-month settings lost money. With all funds eligible from 2008-05-01, Sharpe fell from 0.42 to 0.16 and the monthly t-statistic fell to 0.64. The failures kept the last two years sealed, so current profitability is unknown.

**1994-02-01 through 2024-12-11.** The replay reconciled 58,534 target weights, daily returns, daily costs and monthly attack returns to a maximum absolute discrepancy of 6.88e-15. The prior results were known. No parameter was optimized. The archived run also reproduced without a tracked change.

[Protocol](protocol.md) · [Source audit](../AUDIT.md) · [Each upstream line](line_audit.csv) · [Monthly comparison checks](validation.csv) · [Results](requested.csv)

## Performance after 10 bp per side

Base rows use calendar CAGR. Year rows show compounded calendar returns and drawdowns with the peak reset at the start of the year. Volatility and Sharpe use 252 sessions. The t-statistic uses complete monthly observations only.

| Portfolio | Period | Net return | Volatility | Sharpe | Max DD | Monthly t |
|---|---|---:|---:|---:|---:|---:|
| desk | Pre-lock | 4.27% | 11.71% | 0.416 | -26.26% | 2.54 |
| desk | 2008 | 15.28% | 12.90% | 1.162 | -6.32% | 1.55 |
| desk | 2020 | 0.67% | 6.71% | 0.132 | -8.44% | 0.13 |
| desk | 2022 | 7.83% | 8.51% | 0.932 | -8.47% | 0.89 |
| factor | Pre-lock | 9.51% | 28.13% | 0.465 | -67.97% | 2.68 |
| factor | 2008 | 26.54% | 25.27% | 1.054 | -16.31% | 1.29 |
| factor | 2020 | 13.64% | 19.52% | 0.749 | -19.28% | 0.65 |
| factor | 2022 | 25.18% | 21.96% | 1.137 | -19.32% | 1.09 |

## Requested comparisons

Grid rows give months / per-asset risk in percent. The desk caps gross at one when setting targets. Factor estimates use uncapped mathematical sizing. The funded case independently marks the ETFs at their adjusted returns, accrues cash including financing, subtracts trading costs and reports excess returns. The common case starts flat when every asset has a 12-month history.

| Setting | Desk CAGR | Desk Sharpe | Factor CAGR | Funded CAGR | Common CAGR | Desk screen |
|---|---:|---:|---:|---:|---:|---|
| 1/20 | -0.051% | 0.046 | -0.679% | -0.051% | -1.760% | Fail |
| 1/40 | -0.054% | 0.051 | -2.858% | -0.054% | -1.763% | Fail |
| 1/60 | -0.054% | 0.051 | -6.449% | -0.054% | -1.763% | Fail |
| 3/20 | 0.323% | 0.083 | 0.494% | 0.323% | -0.324% | Pass |
| 3/40 | -0.019% | 0.055 | -0.619% | -0.019% | -0.201% | Fail |
| 3/60 | -0.019% | 0.055 | -3.338% | -0.019% | -0.201% | Fail |
| 6/20 | 2.209% | 0.261 | 3.179% | 2.209% | 1.332% | Pass |
| 6/40 | 2.044% | 0.233 | 4.773% | 2.044% | 1.315% | Pass |
| 6/60 | 2.044% | 0.233 | 4.631% | 2.044% | 1.315% | Pass |
| 9/20 | 3.258% | 0.363 | 4.895% | 3.258% | 0.405% | Pass |
| 9/40 | 3.338% | 0.346 | 8.437% | 3.338% | 0.201% | Pass |
| 9/60 | 3.338% | 0.346 | 10.409% | 3.338% | 0.201% | Pass |
| 12/20 | 4.087% | 0.429 | 5.502% | 4.087% | 0.866% | Pass |
| 12/40 | 4.274% | 0.416 | 9.514% | 4.274% | 0.813% | Pass |
| no equities | 0.442% | 0.114 | 0.322% | 0.442% | 0.608% | Pass |
| no bonds | 5.185% | 0.463 | 11.105% | 5.185% | 0.410% | Pass |
| no commodities | 4.146% | 0.406 | 9.463% | 4.145% | 0.724% | Pass |
| no currencies | 4.691% | 0.432 | 9.948% | 4.691% | 1.658% | Pass |
| 12/60 | 4.274% | 0.416 | 11.790% | 4.274% | 0.813% | Pass |
| double cost | 3.950% | 0.390 | 8.267% | 3.950% | 0.463% | Pass |
| late | 4.128% | 0.404 | 9.588% | 4.128% | 0.611% | Pass |

The four specified neighbors retained at least half of the base Sharpe. Annualized trading charges, measured as mean daily cost times 252, rose from 0.31% at 12/40 to 1.23% at 1/40. A slightly positive arithmetic Sharpe can accompany a compound loss.

Excluding equities reduced CAGR to 0.44% over the baseline calendar, including years without any eligible non-equity. Over the common period the comparable figures were 0.81% with equities and 0.61% without. Moving the date also changes market conditions, so the difference cannot be assigned solely to breadth.

## Combined attacks

The [interaction grid](all_cases.csv) crosses every lookback, risk target, class omission, fee and delay. The original single-change gate alone determines the verdict. The additional cases overlap and are not independent evidence.

| Sample | Sizing | Positive | Nonpositive | Total |
|---|---|---:|---:|---:|
| common | desk | 147 | 153 | 300 |
| common | factor | 153 | 147 | 300 |
| funded | desk | 198 | 102 | 300 |
| funded | factor | 173 | 127 | 300 |
| matched | desk | 198 | 102 | 300 |
| matched | factor | 173 | 127 | 300 |

## Reading the source

See the [published paper](https://fairmodel.econ.yale.edu/ec439/mosk.pdf) and [audit](../AUDIT.md). Run source_map.py on the local PDF to preserve the original typeset sentences and equations with these labeled bookmarks. The original PDF and annotated copy stay local. No paper sentence specifies the desk limits, ETF proxies, execution delay or fees.

| Bookmarks | Page | Decision |
|---|---|---|
| A, B | 230–231 | Universe, daily excess returns, compounding |
| C, D | 233 | Exponential variance, decay, annualization, observation timing |
| E, F, G | 233–234 | Sign, inverse volatility, formation and return timing |
| H, I | 236 | Published sample, lookback and holding period |
| J, K, L | 236 | Annual risk target, single-instrument and diversified returns |

From repository root after setting up the [original inputs](../AUDIT.md), run the following. A changed input hash requires a separate data-vintage analysis.

```sh
r=research/aqr-tsmom/replication
python -B "$r/source_map.py"
python -B "$r/line_check.py"
python -B "$r/replay.py"
python -B "$r/make_report.py"
```

The script verifies the original hashes and never requests data. The ETF histories are fixed survivors and the US Treasury yield approximates cash. Tradable ETFs differ from the paper’s futures, including roll, currency and borrowing effects. No additional borrow charges or taxes are modeled.
