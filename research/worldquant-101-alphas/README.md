# WorldQuant 101 alphas · Run 4

**WORLDQUANT-101 | DIES | SHARPE ALL / LOCKED -3.96 / -2.41 | MAX DD -98.74% | T-STAT -17.97 | turnover and locked losses | NEXT TEST weekly rebalancing**

The frozen S&P 500 blend lost **43.47%** during the locked period. The single surviving signal for the smaller universe lost **62.30%**. Both portfolios failed every [pass criterion](criteria.csv). The S&P 500 was the primary test specified before selection.

Over the full history the S&P book traded **143.13%** of pre-trade equity a day, including both buys and sells. Its mean daily charge was **14.32 bp** and its mean daily return after charges was **-12.18 bp**. The filter rewarded positive next-day rank correlation. A position established at the following close misses that first return, and even next-open fills produced losses. [Cost reconciliation](trading_costs.csv)

![Locked returns and development rank IC each year](results.png)

## Final portfolios

Screened from 2013-01-02 through 2024-12-11, then evaluated once from 2024-12-12 through 2026-12-11 over 501 sessions. Both books use only signals whose formulas omit VWAP. Selections and weights were frozen in [6246f92](https://github.com/osmondtoprak/quant-strategies/commit/6246f92b4fe4e5d6512a529b79ef724f120168a2) before market data for the lock were requested. Each has equal dollars in the top and bottom deciles, half of equity per side.

| Book | Period | Compound net | CAGR | Volatility | Sharpe | Max DD | Monthly t | Turnover/day |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Repo 65 | all | -99.85% | -37.23% | 9.40% | -4.91 | -99.85% | -19.25 | 179.29% |
| Repo 65 | locked | -62.30% | -38.66% | 12.44% | -3.88 | -62.87% | -6.81 | 180.06% |
| S&P 500 | all | -98.66% | -26.63% | 7.74% | -3.96 | -98.74% | -17.97 | 143.13% |
| S&P 500 | locked | -43.47% | -24.86% | 11.63% | -2.41 | -46.79% | -4.21 | 142.48% |

All returns include 5 bp in fees and 5 bp in slippage on every dollar traded, including entry and liquidation. Each locked series carries prior positions into its opening session and resets the wealth index for its drawdown. The t-statistic uses 167 complete months for the full book and 23 for the locked slice. Partial months still contribute to all daily measures. [All cost cases](terminal_metrics.csv) · [Monthly ledger](monthly.csv) · [Pass criteria](criteria.csv)

## Non-VWAP survivors

A year counted if the mean next-day Spearman information coefficient (IC) exceeded 0.01 and the year contained at least 126 valid daily observations. The minimum was 9 of 12 years. Weights are proportional to the retained signals’ mean daily IC within each universe. The table shows development data only. IC at five and ten days uses cumulative returns. Positive days count only defined next-day ICs.

| Book | Alpha | Years | IC 1d | IC 5d | IC 10d | Positive days | Turnover/day | Weight |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Repo 65 | 54 | 9/12 | 0.01619 | 0.01036 | 0.00789 | 52.86% | 179.15% | 100.000% |
| S&P 500 | 35 | 11/12 | 0.01592 | 0.01367 | 0.01390 | 54.52% | 141.85% | 37.281% |
| S&P 500 | 34 | 10/12 | 0.01370 | 0.01025 | 0.01006 | 54.62% | 172.50% | 32.075% |
| S&P 500 | 24 | 9/12 | 0.01308 | 0.01578 | 0.01624 | 55.66% | 56.04% | 30.644% |

The S&P screen dropped alpha 38. Its mean daily rank correlation with higher-IC alpha 35 was 0.7321, exceeding the 0.70 ceiling. [All decisions](selection.csv) · [Pair comparisons](correlations.csv) · [Final coefficients](weights.json) · [Survivors](survivors.csv)

## Development tests after costs

| Test | Repo CAGR | Repo Sharpe | S&P CAGR | S&P Sharpe |
|---|---:|---:|---:|---:|
| Next close | -37.00% | -5.21 | -26.93% | -4.52 |
| Double costs | -59.89% | -10.33 | -49.07% | -9.72 |
| Next open | -34.73% | -4.75 | -24.76% | -3.89 |
| Same close, diagnostic | -32.19% | -4.12 | -24.40% | -3.93 |
| 8% tails | -37.23% | -4.91 | -27.87% | -4.46 |
| 9% tails | -37.23% | -4.91 | -27.70% | -4.54 |
| 11% tails | -36.48% | -5.43 | -26.56% | -4.59 |
| 12% tails | -36.48% | -5.43 | -25.90% | -4.54 |
| Proxy only, OHLC4 | -11.50% | -1.29 | -31.13% | -5.58 |
| Proxy only, typical price | -11.49% | -1.29 | -31.19% | -5.63 |

At 20 bp per side, locked returns were -84.72% for the repo and -72.33% for the S&P 500. Both fee schedules used one target stream in the same evaluation. All four neighboring Sharpe ratios were below half of the baseline value in each universe. A negative baseline makes the ratio uninformative. Integer rounding makes some small-universe neighbors identical. The same-close diagnostic lets a trade depend on its own closing print. [All attacks](attacks.csv)

**Proxy comparison.** The 43 formulas requiring true VWAP were screened separately using the average of open, high, low and close (OHLC4) and the typical price (the average of high, low and close). For the controlled replacement test both rows use the same OHLC4-fitted coefficients. Repo 65 uses alpha 32 (100.00%). S&P 500 uses alpha 83 (51.36%), alpha 25 (48.64%). No proxy formula entered either final book. The difference between these proxies cannot establish the result with real traded VWAP.

## Evidence and limitations

The comparison with [Appendix A](https://arxiv.org/pdf/1601.00991#page=8) matched all 101 formula strings after normalizing whitespace, case and dashes. The 10 independent hand translations covered 270,243 overlapping values with 0 mask mismatches and 0 errors over the tolerance. The manual test measures parser consistency under stated conventions. [Source and data audit](AUDIT.md) · [Parser checks](manual_checks.csv) · [Formula dependencies](formula_audit.csv)

The [current constituent list](members.csv) and its industry labels select survivors using later information. The test cannot establish a historical point-in-time index return. Share counts for alpha 56 were incomplete. It failed the annual screen in both universes. The study omits tax, stock-loan expense, additional financing and market impact beyond fixed slippage. In-sample selection across many formulas can overstate the edge. The two universes overlap, so the smaller book is a sensitivity check.

The independent cash-and-shares replay checked 24,056 development observations across timing and fee choices. The largest daily net discrepancy was 6.66e-16. Recomputing the terminal metrics from published ledgers produced an absolute discrepancy of at most 7.11e-15. [Initial checks](validation.csv) · [Terminal checks](terminal_validation.csv) · [Frozen plan](frozen.json) · [Evaluation record](evaluation.json)

## Data for review

| Book | Screen | Forward IC | Isolated IC | Daily by signal | Final ledgers |
|---|---:|---:|---:|---:|---:|
| Repo 65 | [All signals](repo65_summary.csv) · [Years](repo65_annual.csv) | [1d](repo65_ic1.csv.gz) · [5d](repo65_ic5.csv.gz) · [10d](repo65_ic10.csv.gz) | [Day 5](repo65_day5.csv.gz) · [Day 10](repo65_day10.csv.gz) | [Turnover](repo65_turnover.csv.gz) · [Net returns](repo65_net.csv.gz) | [10 bp](repo65_continuous_10.csv) · [20 bp](repo65_continuous_20.csv) |
| S&P 500 | [All signals](sp500_summary.csv) · [Years](sp500_annual.csv) | [1d](sp500_ic1.csv.gz) · [5d](sp500_ic5.csv.gz) · [10d](sp500_ic10.csv.gz) | [Day 5](sp500_day5.csv.gz) · [Day 10](sp500_day10.csv.gz) | [Turnover](sp500_turnover.csv.gz) · [Net returns](sp500_net.csv.gz) | [10 bp](sp500_continuous_10.csv) · [20 bp](sp500_continuous_20.csv) |

The daily signal files are gzip-compressed CSVs. Read them with pandas.read_csv. A column such as A035_direct is a non-VWAP signal. Suffixes OHLC4 and HLC3 mark proxy calculations. Undefined ICs are blank. Review the saved tables with the [offline verification steps](AUDIT.md#verification) without reopening any market data.
