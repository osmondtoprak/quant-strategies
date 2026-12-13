# Betting against beta · Run 2

AQR-BAB | DIES | SHARPE ALL / LOCKED N/A / N/A (65 pre-lock -0.19) | MAX DD -53.98% | T-STAT -0.57 | losses and beta breaches | NEXT TEST daily beta hedge

**Holdout closed.** Both base factors lost money and broke the beta band. The verdict fields refer to the repo 65 pre-lock sample. Full and locked statistics are unavailable. No orders.

[Audit and source reader](AUDIT.md) · [Frozen protocol](protocol.md) · [Monthly leg betas and returns](monthly.csv) · [Inputs](coverage.csv)

## Worst full month across both factors

**2023-01 · repo65 · -18.30% net.** The long contribution was -4.306 percentage points, the short contribution -13.967 and costs -0.024. Realized signed betas were +0.949 long and -1.403 short, with -0.453 net after costs. The book lost on both sides. The three largest losses were shorts in rising stocks. TSLA -2.49 pp, NVDA -1.79 pp, META -1.13 pp. See the security attribution CSV for contributions before the separately charged trading costs.

## Net results and beta control

Daily excess returns, February 1, 2013 through December 11, 2024. The incomplete last month is included in daily statistics and excluded from monthly inference. The first column of breach counts includes any month with a drift breach, including the partial month. The second counts full months with absolute realized beta above 0.1.

| Universe | Test | CAGR | Vol | Sharpe | Max DD | t | Drift breaches | Realized breaches |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| repo65 | base | -4.35% | 16.23% | -0.193 | -53.98% | -0.57 | 30 | 118/142 |
| repo65 | half | -3.59% | 15.88% | -0.151 | -47.47% | -0.38 | 25 | 114/142 |
| repo65 | double | -5.44% | 16.27% | -0.262 | -60.47% | -0.79 | 29 | 108/142 |
| repo65 | shrink50 | -5.55% | 16.47% | -0.264 | -59.41% | -0.81 | 30 | 119/142 |
| repo65 | shrink80 | -1.97% | 16.18% | -0.042 | -43.28% | -0.04 | 29 | 112/142 |
| repo65 | sector | -1.52% | 8.67% | -0.133 | -37.17% | -0.42 | 4 | 97/142 |
| repo65 | doubleCost | -4.72% | 16.24% | -0.216 | -55.51% | -0.64 | 30 | 118/142 |
| repo65 | drop5 | -2.75% | 12.99% | -0.150 | -41.53% | -0.39 | 11 | 111/142 |
| repo65 | admission | -2.74% | 16.14% | -0.091 | -46.43% | -0.22 | 25 | 118/142 |
| repo65 | desk | -1.60% | 7.88% | -0.165 | -27.46% | -0.46 | 3 | 98/142 |
| sp500 | base | -2.88% | 14.09% | -0.137 | -51.74% | -0.46 | 18 | 111/142 |
| sp500 | half | -2.36% | 14.06% | -0.100 | -49.11% | -0.29 | 18 | 106/142 |
| sp500 | double | -3.37% | 13.71% | -0.182 | -52.06% | -0.59 | 20 | 110/142 |
| sp500 | shrink50 | -3.98% | 14.30% | -0.212 | -54.40% | -0.73 | 18 | 118/142 |
| sp500 | shrink80 | -0.72% | 14.17% | 0.020 | -46.40% | 0.13 | 17 | 105/142 |
| sp500 | sector | -0.76% | 9.43% | -0.033 | -37.43% | -0.08 | 9 | 90/142 |
| sp500 | doubleCost | -3.23% | 14.09% | -0.163 | -52.72% | -0.55 | 18 | 112/142 |
| sp500 | drop5 | -2.46% | 13.38% | -0.119 | -48.85% | -0.39 | 15 | 113/142 |
| sp500 | admission | -2.14% | 14.70% | -0.074 | -48.88% | -0.21 | 17 | 113/142 |
| sp500 | desk | -1.02% | 6.82% | -0.117 | -26.95% | -0.34 | 2 | 85/142 |
| sp500 | excludeDHR | -2.98% | 14.09% | -0.144 | -51.99% | -0.48 | 19 | 111/142 |
| repo65 | sectorDollar | 2.22% | 8.61% | 0.299 | -24.20% | 1.06 | 2 | 78/142 |
| sp500 | sectorDollar | 0.98% | 5.45% | 0.206 | -26.62% | 0.70 | 9 | 43/142 |

Every base formation achieved +1 and −1 within numerical precision. Realized betas use an intercept and are noisy at monthly frequency. The direct drift test also failed, independently of estimation noise. The desk row caps gross at allocation. The remaining rows are mathematical factors.

## Survivorship and membership timing

Exact survivorship bias is unidentified in both universes. Current members omit former constituents, including failed companies. A fixed 65-name selection also lacks a historical selection rule. The following timing diagnostic excludes observations before each survivor’s recorded index entry. The differences are static minus entry-filtered, with no claim that either is bias-free.

| Universe | Eligible range | Static CAGR | Admission CAGR | Difference (pp/year) | Sharpe difference |
|---|---:|---:|---:|---:|---:|
| repo65 | 62–65 | -4.353% | -2.736% | -1.617 | -0.102 |
| sp500 | 417–491 | -2.883% | -2.142% | -0.740 | -0.063 |

Current sectors and recorded dates can reflect later reclassifications and reentries. Selection effects can have either sign in a long-short portfolio. The paper’s CRSP sample cannot be reconstructed from these inputs.

## Additional diagnostics

After the gate failed, I tested two sensitivity checks separately. The sectorDollar variant removes sector dollar imbalances and projects out aggregate beta before scaling. It can change the original rank signs. It earned positive returns but failed both t and beta limits. Removing DHR after flagging a large adjusted-price jump did not change the S&P conclusion. [Extra monthly results](supplement_monthly.csv).
