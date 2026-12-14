# Betting against beta · Run 2 replication

**DIES.** The two fixed lists lost money after costs. Both hit the intended beta targets when the portfolios were formed, then breached the ±0.1 band. The locked period remains sealed. No orders were created.

[Monthly leg table](MONTHLY.md) · [Download the CSV](monthly_legs.csv) · [Membership analysis](MEMBERSHIP.md) · [Source audit](AUDIT.md) · [Reproduction](REPRODUCE.md)

**2013-02-01 through 2024-12-11** · 2,986 sessions · 142 complete months · fees and slippage of 10 bp per side. Full and locked Sharpe are unavailable. Verdict metrics use the repo 65 development book.

| Universe | Net total | CAGR | Volatility | Sharpe | Max drawdown | Monthly t | Realized β breaches |
|---|---:|---:|---:|---:|---:|---:|---:|
| Repo 65 | -41.10% | -4.37% | 16.24% | -0.194 | -54.05% | -0.57 | 118/142 |
| S&P 500 | -30.77% | -3.05% | 14.18% | -0.148 | -52.47% | -0.49 | 113/142 |

The run evaluated the repo list first and then the December 13, 2026 [S&P directory](roster.csv). Of 503 current securities, 498 had pre-lock prices and 490 eventually carried weight. The unavailable names were FDXF, HONA, Q, SNDK, VYLR. Daily metrics include the partial last month and final liquidation. Inference and the worst-month search use complete months only. [Summary](summary.csv) · [coverage](sp_coverage.csv).

![Net wealth and monthly realized market exposures for both strategies](factor.png)

## Worst month across both unmodified books

**January 2023 · Repo 65 · -18.37% net.** Both legs lost. The low-beta longs contributed -4.334 percentage points and the high-beta shorts -14.034 points. Those amounts already include 0.025 points of trading costs. The largest losses came from shorts in rising stocks (TSLA -2.50 pp, NVDA -1.80 pp, META -1.14 pp). Signed realized betas were +0.950 long and -1.403 short, or -0.453 net. The attribution is [by stock](worst_holdings.csv) and [by leg](worst.csv).

## Why beta neutrality failed

The intended signed leg betas were +1 and −1. The maximum absolute net beta immediately after a scheduled trade was 0.00086 for the repo book and 0.00011 for the index book. Using fixed formation betas, marked positions breached the limit during 30 and 19 months. Re-estimating betas through each close produced breaches during 30 and 21 months. Those counts include the partial final month. See [first and largest breaches](breaches.csv) and [the monthly checks](monthly_legs.csv).

There is a second reason to question neutrality. The long leg used more dollars than the short leg. Adding the same prior to every beta makes the long side look more exposed and the shorts look less exposed. A zero using the shrunk betas can therefore coexist with negative exposure using the unshrunk estimates. The identity on the actual target weights is

    β_shrunk = 0.6 × β_raw + 0.4 × (long dollars − absolute short dollars) / equity

Over the 142 complete months the average unshrunk target betas were -0.301 and -0.294. The monthly realized slopes averaged -0.336 and -0.295. Even allowing for noisy short regressions, approximate 95% HC1 intervals lay wholly outside the band in 38 and 36 months. These are individual, unadjusted intervals. This post-test diagnostic did not change any trade. [Weights check](raw_exposures.csv) · [risk summary](risk_summary.csv).

## Attacks

Each cell reports net CAGR, daily annualized Sharpe and the count of complete months outside the realized beta band. All main tests use identical endpoints.

| Test | Repo 65 | S&P 500 |
|---|---:|---:|
| Half both beta windows | -3.61% / -0.152 / 114/142 | -2.47% / -0.106 / 107/142 |
| Double both windows | -5.45% / -0.263 / 109/142 | -3.49% / -0.188 / 110/142 |
| 50% weight on the raw beta | -5.56% / -0.265 / 119/142 | -4.13% / -0.221 / 116/142 |
| 80% weight on the raw beta | -1.97% / -0.042 / 112/142 | -0.94% / 0.005 / 106/142 |
| Zero beta within each sector | -1.52% / -0.133 / 97/142 | -1.02% / -0.061 / 89/142 |
| Zero dollars within each sector and zero target beta overall | +2.25% / 0.301 / 78/142 | +0.69% / 0.153 / 45/142 |
| Double costs to 20 bp per side | -4.73% / -0.217 / 118/142 | -3.41% / -0.173 / 113/142 |
| Remove five largest weights on each side | -2.76% / -0.150 / 111/142 | -2.54% / -0.125 / 112/142 |

**18 of 18 failed** including the baselines. Sector dollar neutrality gave positive net growth in both books, but neither kept beta within the band. Only the 80% shrinkage neighbor met the literal half-Sharpe test in each universe. The threshold is easy to pass when the starting Sharpe is negative. The negative base returns and beta violations independently rule out both books. [Pass conditions](gate.csv) · [holdout decision](holdout.json) · [daily and monthly statistics](summary.csv).

### Additional checks

| Test | Repo 65 | S&P 500 |
|---|---:|---:|
| Normalize target gross exposure to one | -1.60% / -0.165 / 98/142 | -1.10% / -0.126 / 86/142 |
| One-day-lagged daily SPY hedge | -4.34% / -0.196 / 119/142 | -3.06% / -0.154 / 111/142 |
| Share-count subset | -10.52% / -0.431 / 52/58 | -12.72% / -0.646 / 54/58 |
| Remove five largest market caps per leg | -11.07% / -0.443 / 53/58 | -12.90% / -0.653 / 54/58 |

The last two checks start on 2020-02-03 using histories with lagged shares available (494 symbols had some share records). Comparisons use matched dates. Share counts are revision-prone, so the size test is descriptive. The SPY diagnostic charges both hedge directions. The original unit-beta scaling uses leverage, and the research factor cannot go to the desk under its gross exposure limit. [Removed positions](removed_positions.csv) · [share coverage](size_coverage.csv) · [records for every case](monthly.csv).

## How much did today’s membership change the result?

The fixed lists underperformed the reconstructed comparisons. Fixed minus dated net CAGR was **-1.63 pp per year** for the repo names and **-3.28 pp** for the S&P. The paired complete-month 95% intervals were [-3.26, -0.12] and [-5.16, -1.41] pp. The repo comparison substitutes available S&P predecessors. The index reconstruction includes archived yfinance histories and priced 87.3% of recorded member-months. The original repo selection policy and some terminal losses are unknown. These are estimates conditional on the recovered names. [Complete analysis](MEMBERSHIP.md) · [all paired results](selection.csv).

## Audit trail

[Independent checks](output_checks.csv) reconciled 32 cases and 4,240 monthly rows, including allocated fees, signed OLS slopes, drawdowns and the gate. The [bridge](bridge.csv) reproduces the preceding BAB run on its archived inputs and separates price revisions, financing, the volume filter and execution. [Frozen protocol](protocol.md) · [original copy](upstream.py) · [verdict](verdict.txt).

AQR-BAB | DIES | SHARPE ALL / LOCKED N/A / N/A (65 pre-lock -0.19) | MAX DD -54.05% | T-STAT -0.57 | losses and beta breaches | NEXT TEST unshrunk beta limits
