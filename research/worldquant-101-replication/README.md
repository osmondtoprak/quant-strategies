# WorldQuant Run 4 · independent checks and development rebuild

**WORLDQUANT-101 | DIES | SHARPE ALL / LOCKED -3.96 / -2.41 | MAX DD -98.74% | T-STAT -17.97 | turnover and locked losses | NEXT TEST weekly rebalancing**

Both daily long-short portfolios failed all four [research checks](gates.csv). The S&P book lost **43.47%** in the single locked evaluation. The repo book lost **62.30%**. Neither qualifies for trading.

The December 14 rebuild reproduced [all 32 development artifacts](reconciliation.csv) byte for byte. The [original December 12 study](../worldquant-101-alphas/README.md) had already evaluated its frozen weights. This review verified those saved returns. It did not access the raw locked prices, move the cutoff, or generate a second out-of-sample observation.

## Signals that survived the screen

| Universe | Alpha | Years | IC 1d | IC 5d | IC 10d | IC > 0 | Turnover/day | Weight |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Repo 65 | 54 | 9/12 | 0.01619 | 0.01036 | 0.00789 | 52.86% | 179.15% | 100.000% |
| S&P 500 | 35 | 11/12 | 0.01592 | 0.01367 | 0.01390 | 54.52% | 141.85% | 37.281% |
| S&P 500 | 34 | 10/12 | 0.01370 | 0.01025 | 0.01006 | 54.62% | 172.50% | 32.075% |
| S&P 500 | 24 | 9/12 | 0.01308 | 0.01578 | 0.01624 | 55.66% | 56.04% | 30.644% |

[Survivors](survivors.csv) · [Annual observations](survivor_years.csv) · [All formulas and years](all_signals.csv) · [Selection decisions](selection.csv)

Each year required a mean daily Spearman IC above 0.01 with at least 126 valid sessions. A formula needed at least nine of twelve qualifying years to clear 70%. Removing the observation minimum [changed no qualifying IDs](annual_minimum.csv). Rank correlation between S&P alpha 38 and higher-IC alpha 35 averaged [**0.7321**](direct_pairs.csv), exceeding 0.70. Weights use the remaining positive pre-lock mean ICs, normalized within each universe. Each book holds equal dollars per stock within each decile, long 50% of equity and short 50%. Daily turnover counts both buys and sells.

The IC columns use cumulative forward returns. IC > 0 is the fraction of defined one-day coefficients above zero. [Daily panels](../worldquant-101-alphas/README.md#data-for-review) also provide separate day-five and day-ten coefficients, turnover and net returns. Statistical correlations are unitless. All simulated performance includes charges.

## Why positive IC did not translate into returns

| Universe | Dates | Next close IC | Next open to close IC | Second close IC |
| --- | ---: | ---: | ---: | ---: |
| Repo 65 | 3005 | 0.01608 | 0.00006 | -0.00215 |
| S&P 500 | 3005 | 0.01869 | 0.00619 | 0.00811 |

[Timing comparison](timing.csv) · [By year](timing_years.csv) · [Independent signal definitions](alignment.py)

The screen compares today's signal with the move from today's close to tomorrow's close. By the time the baseline trades at tomorrow's close, that move has ended. The last column measures the following close-to-close move, the first full day the book could earn. All three columns use the same valid signal dates, so they omit the last otherwise usable next-day observation. We used this matched-date comparison only for diagnosis. The original fit used every available next-day IC.

Over the full history, the S&P portfolio traded **143.13%** of equity per day on average. Daily fees and slippage averaged **14.32 basis points**, and mean net return was **-12.18 basis points**. Moving execution to the next open still lost money. The paper identifies alpha 54 as a same-day signal in [footnote 11](https://arxiv.org/pdf/1601.00991#page=4). The repo's same-close diagnostic assumes access to the closing print used to construct the signal and also fails after costs.

## Development attacks

| Development test | Repo CAGR | Repo Sharpe | S&P CAGR | S&P Sharpe |
| --- | ---: | ---: | ---: | ---: |
| Next close | -37.00% | -5.21 | -26.93% | -4.52 |
| Double fees and slippage | -59.89% | -10.33 | -49.07% | -9.72 |
| Next open | -34.73% | -4.75 | -24.76% | -3.89 |
| Same close, diagnostic | -32.19% | -4.12 | -24.40% | -3.93 |
| 8% tails | -37.23% | -4.91 | -27.87% | -4.46 |
| 9% tails | -37.23% | -4.91 | -27.70% | -4.54 |
| 11% tails | -36.48% | -5.43 | -26.56% | -4.59 |
| 12% tails | -36.48% | -5.43 | -25.90% | -4.54 |
| Proxy book, OHLC4 | -11.50% | -1.29 | -31.13% | -5.58 |
| Proxy book, typical price | -11.49% | -1.29 | -31.19% | -5.63 |

[Attack ledger summary](attacks.csv) · [Independent cash and position checks](validation.csv)

The standard charge is 5 bp in fees plus 5 bp in slippage on every dollar traded. Doubling raises the total to 20 bp per side. All four adjacent tail settings fail the frozen half-Sharpe criterion. A negative starting Sharpe also makes a retention ratio hard to interpret. Small books can produce identical integer decile sizes.

Daily OHLCV does not contain true traded VWAP. The 43 VWAP formulas were each evaluated twice, using OHLC4 and typical price (high, low and close averaged). The last two rows hold OHLC4-fitted proxy weights fixed. These proxy results cannot establish actual VWAP performance. The 58 direct formulas alone were eligible for the final blends, so swapping VWAP inputs cannot affect them.

## Single-use locked results

| Book | Period | Net | Double costs | Sharpe | Max drawdown | Monthly t |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Repo 65 | all | -99.85% | -99.99972% | -4.91 | -99.85% | -19.25 |
| Repo 65 | locked | -62.30% | -84.72% | -3.88 | -62.87% | -6.81 |
| S&P 500 | all | -98.66% | -99.99% | -3.96 | -98.74% | -17.97 |
| S&P 500 | locked | -43.47% | -72.33% | -2.41 | -46.79% | -4.21 |

[Ledger verification](ledger_check.csv) · [Original freeze](../worldquant-101-alphas/frozen.json) · [Evaluation record](../worldquant-101-alphas/evaluation.json)

The daily screen covers 2013-01-02 through 2024-12-11, with 2011–2012 used for warmup. The locked period spans 2024-12-12 through 2026-12-11 (501 sessions). Full-history Sharpe uses daily net returns annualized at 252 sessions. The monthly t-statistic uses 167 complete calendar months for the full history and 23 for the locked slice. Locked drawdown restarts at the boundary while inherited positions carry over. Full history includes the fitted period.

## Source and limits

The [current S&P directory](https://en.wikipedia.org/wiki/List_of_S%26P_500_companies) matched all 503 frozen tickers, sectors and subindustries. The repo's 65 names were checked first. 498 S&P securities had pre-lock price data. Missing price histories were FDXF, HONA, Q, SNDK, VYLR. Share histories for alpha 56 were incomplete, including MRSH, SKYD, VMRK, XYZ. Static membership and industry labels introduce survivorship and look-ahead bias. Stock borrowing fees, financing and taxes are omitted. [Input record](inputs.json)

All 101 expression strings matched the downloaded [Appendix A](https://arxiv.org/pdf/1601.00991#page=8) after normalization. The upstream and research parsers compiled them identically. A fresh draw with seed 20261214 yielded 5, 10, 11, 12, 22, 31, 39, 40, 44, 88. Independent translations reproduced 365,105 paired values across the last 504 development sessions, including both proxies for 5 and 11. No missing masks or cross-sectional ranks differed. The largest absolute error was 6.66e-16. The test checks the documented operator conventions and cannot resolve unspecified choices in the paper. [Translations](manual.py) · [Checks](translations.csv)

## Verify from the repo root

Run `python -B research/worldquant-101-replication/offline.py` using only the standard library and tracked files. It compares manifests, annual ICs, selections, ledger hashes and Sharpes. The existing [Run 4 review](../worldquant-101-alphas/AUDIT.md#verification) contains the original validation steps.

The full development rebuild requires the original trusted yfinance cache under `research/worldquant-101-alphas/local/dev`, the [frozen package versions](../worldquant-101-alphas/frozen.json), PyMuPDF and lxml. Place the source PDF and constituent directory in this folder's ignored `local/` as `paper.pdf` and `today.html`. If the directory changes, keep the original snapshot for replication. Start with an empty `local/rebuild` folder. From the repository root run each script with `python -B` in order, using the path `research/worldquant-101-replication/` before each filename.

1. [rebuild.py](rebuild.py) checks inputs and rebuilds the pre-lock screens and stress tests.
2. [manual.py](manual.py) checks the independent sample against the research parser.
3. [alignment.py](alignment.py) checks all direct candidates, pairwise pruning and signal timing.
4. [reconcile.py](reconcile.py) checks development files and reads the existing portfolio ledgers.
5. [offline.py](offline.py) validates the evidence, then [report.py](report.py) renders this note.

[Predeclared verification plan](plan.md) · [Original portfolio protocol](../worldquant-101-alphas/protocol.md)
