# AQR time series momentum · Run 1

AQR-TSMOM | DIES | SHARPE ALL / LOCKED N/A / N/A (pre-lock 0.42) | MAX DD -26.26% | T-STAT 2.54 | 5 short-lookback losses | NEXT TEST common ETF history

The annual signal earned positive net excess returns, but all one-month variants and two three-month variants lost money. The weaker result without equities also reflects the years when only equity ETFs were available. The failed robustness test leaves current performance unknown because the final two years stayed sealed.

**Development only** · 1994-02-01 through 2024-12-11, 370 complete months for t. The last partial month counts toward daily metrics and liquidation. No holdout, full-history inference, deployment or orders. All performance is net of trading costs and measured above the cash proxy.

[Source audit and reproduction](AUDIT.md) · [Frozen protocol](protocol.md) · [Input manifest](inputs.csv)

## Baselines and calendar years

Year lines show compounded return and within-year drawdown. Baselines show CAGR. Volatility and Sharpe are annualized.

| Series | Period | Return | Vol | Sharpe | Max DD | Monthly t |
|---|---|---:|---:|---:|---:|---:|
| desk | Pre-lock | 4.27% | 11.71% | 0.42 | -26.26% | 2.54 |
| desk | 2008 | 15.28% | 12.90% | 1.16 | -6.32% | 1.55 |
| desk | 2020 | 0.67% | 6.71% | 0.13 | -8.44% | 0.13 |
| desk | 2022 | 7.83% | 8.51% | 0.93 | -8.47% | 0.89 |
| factor | Pre-lock | 9.51% | 28.13% | 0.46 | -67.97% | 2.68 |
| factor | 2008 | 26.54% | 25.27% | 1.05 | -16.31% | 1.29 |
| factor | 2020 | 13.64% | 19.52% | 0.75 | -19.28% | 0.65 |
| factor | 2022 | 25.18% | 21.96% | 1.14 | -19.32% | 1.09 |

## Attack results

Rows give lookback months / annual instrument target in percent, then single changes to 12/40. The desk caps gross exposure at allocation, which makes many 40% and 60% results coincide. The factor column uses the original paper sizing on the same proxies without the desk cap.

| Test | Desk CAGR | Desk Sharpe | Desk t | Factor CAGR | Factor Sharpe | Desk screen |
|---|---:|---:|---:|---:|---:|---|
| 1/20 | -0.051% | 0.046 | 0.23 | -0.679% | 0.018 | Fail |
| 1/40 | -0.054% | 0.051 | 0.25 | -2.858% | 0.031 | Fail |
| 1/60 | -0.054% | 0.051 | 0.25 | -6.449% | 0.046 | Fail |
| 3/20 | 0.323% | 0.083 | 0.43 | 0.494% | 0.105 | Pass |
| 3/40 | -0.019% | 0.055 | 0.25 | -0.619% | 0.116 | Fail |
| 3/60 | -0.019% | 0.055 | 0.25 | -3.338% | 0.129 | Fail |
| 6/20 | 2.209% | 0.261 | 1.57 | 3.179% | 0.296 | Pass |
| 6/40 | 2.044% | 0.233 | 1.41 | 4.773% | 0.308 | Pass |
| 6/60 | 2.044% | 0.233 | 1.41 | 4.631% | 0.321 | Pass |
| 9/20 | 3.258% | 0.363 | 2.20 | 4.895% | 0.420 | Pass |
| 9/40 | 3.338% | 0.346 | 2.10 | 8.437% | 0.434 | Pass |
| 9/60 | 3.338% | 0.346 | 2.10 | 10.409% | 0.448 | Pass |
| 12/20 | 4.087% | 0.429 | 2.59 | 5.502% | 0.454 | Pass |
| 12/40 | 4.274% | 0.416 | 2.54 | 9.514% | 0.465 | Pass |
| 12/60 | 4.274% | 0.416 | 2.54 | 11.790% | 0.477 | Pass |
| no equities | 0.442% | 0.114 | 0.61 | 0.322% | 0.106 | Pass |
| no bonds | 5.185% | 0.463 | 2.84 | 11.105% | 0.503 | Pass |
| no commodities | 4.146% | 0.406 | 2.48 | 9.463% | 0.455 | Pass |
| no currencies | 4.691% | 0.432 | 2.66 | 9.948% | 0.477 | Pass |
| double cost | 3.950% | 0.390 | 2.37 | 8.267% | 0.424 | Pass |
| late | 4.128% | 0.404 | 2.45 | 9.588% | 0.467 | Pass |

All four neighbors cleared the half-Sharpe threshold of 0.208. The lowest was 0.346. A positive arithmetic Sharpe can coexist with a compound loss because volatility reduces compounded growth. The screen uses compounded net growth. No threshold was relaxed after seeing these results.

The no-equities test holds cash until a non-equity instrument qualifies. A common-start test would separate that calendar effect from the effect of removing a class. The fixed surviving ETF list also introduces selection risk. No conclusion about current profitability follows from these tests.

Files prefixed desk or factor contain summary statistics, calendar years, formation targets, daily net returns and costs, and monthly net returns for every variant. Decimal returns use 1.0 for 100%.
