# Research log

## 2026-12-12 · AQR time series momentum · Run 1

Branch `research/aqr-tsmom-2026-12-12`. Read AGENTS.md and research/RESEARCH.md. Copied original at 0338f66. Reviewed the published paper, froze the protocol at dd1a7c6 and used daily adjusted yfinance and FRED DGS3MO observations only before the lock. All symbols loaded. Verified inputs and endpoint, eligible history, lagged execution, initial and exit fees, prior signals under truncation, monthly t, annual totals and drawdown.

See [line audit and changes](../research/aqr-tsmom/AUDIT.md), [input hashes](../research/aqr-tsmom/inputs.csv), [test rules](../research/aqr-tsmom/protocol.md), [results](../research/aqr-tsmom/README.md), [desk tests](../research/aqr-tsmom/desk.csv), [factor tests](../research/aqr-tsmom/factor.csv) and both sets of daily, monthly, target and yearly CSVs in that directory. The four neighbors, class omissions, doubled costs and extra delay passed their screens. Five grid cases lost money in both portfolios. Stopped before any locked fetch. No orders. All statistics in the verdict are pre-lock where available.

AQR-TSMOM | DIES | SHARPE ALL / LOCKED N/A / N/A (pre-lock 0.42) | MAX DD -26.26% | T-STAT 2.54 | 5 short-lookback losses | NEXT TEST common ETF history

## 2026-12-12 · Betting against beta · Run 2

Branch `research/aqr-betting-against-beta-2026-12-12` builds on the unmerged Run 1 branch to preserve the rules and journal. Read AGENTS.md and RESEARCH.md. Copied source, reviewed pp. 6, 8–9 and froze [protocol](../research/aqr-betting-against-beta/protocol.md) at 021d6ae before performance calculations.

[Audit and corrections](../research/aqr-betting-against-beta/AUDIT.md) · [Coverage](../research/aqr-betting-against-beta/coverage.csv) · [Summary](../research/aqr-betting-against-beta/summary.csv) · [Monthly betas](../research/aqr-betting-against-beta/monthly.csv) · [Supplement](../research/aqr-betting-against-beta/supplement.csv) · [Attribution and verdict](../research/aqr-betting-against-beta/README.md).

Corrected RF filename collision before analysis. Five names without pre-lock data were retried and excluded. Ran repo stocks first and the static S&P directory second. Both factors lost after costs and broke the exposure limit. Verified daily reconciliation, slope estimates, formation targets and worst-month contributions. Actual survivorship inflation cannot be identified from the available sources. Admission timing sensitivity reported separately. Holdout untouched, no orders.

AQR-BAB | DIES | SHARPE ALL / LOCKED N/A / N/A (65 pre-lock -0.19) | MAX DD -53.98% | T-STAT -0.57 | losses and beta breaches | NEXT TEST daily beta hedge

## 2026-12-12 · Avellaneda–Lee statistical arbitrage · Run 3

Branch `research/avellaneda-lee-stat-arb-2026-12-12` follows unmerged Run 2. Read AGENTS.md, research/AGENTS.md and RESEARCH.md. Copied the repo strategy and reviewed the journal PDF. Fixed the protocol at 43fe39f before simulating performance. See [source audit](../research/avellaneda-lee-stat-arb/AUDIT.md), [input hashes](../research/avellaneda-lee-stat-arb/inputs.csv) and [protocol](../research/avellaneda-lee-stat-arb/protocol.md).

Ran daily sector ETF and PCA signals with separate ETF and SPY hedge trading. Tested both windows, all opening bands and both cost levels. [Full grid](../research/avellaneda-lee-stat-arb/summary.csv) · [daily results](../research/avellaneda-lee-stat-arb/daily_grid.csv) · [stress months](../research/avellaneda-lee-stat-arb/crisis.csv) · [report](../research/avellaneda-lee-stat-arb/README.md). Reconciled cash, trade durations, hedge turnover, strict thresholds, sampled OU fits and portfolio statistics. PCA led at the next close. Sector ETFs led on same-close fills. Both failed throughout the grid. No locked market data accessed. No live orders.

AVELLANEDA-LEE | DIES | SHARPE ALL / LOCKED N/A / N/A (PCA pre-lock -0.88) | MAX DD -39.72% | T-STAT -4.24 | all 24 lost | NEXT TEST lower turnover

## 2026-12-12 · Run 1 repeated · AQR time series momentum

Read AGENTS.md and research/RESEARCH.md again. Branch `research/aqr-tsmom-replication-2026-12-12` is based on Run 3. Kept the same terminal boundary and study specification. Re-copied the upstream strategy, verified the paper and original data hashes, and rebuilt the result using independent calculations. [Line check](../research/aqr-tsmom/replication/line_audit.csv) · [reconciliation](../research/aqr-tsmom/replication/validation.csv) · [year results](../research/aqr-tsmom/replication/calendar_years.csv) · [original attack cases](../research/aqr-tsmom/replication/requested.csv) · [interactions](../research/aqr-tsmom/replication/all_cases.csv) · [report](../research/aqr-tsmom/replication/README.md).

The original output reproduced. Cross-checked actual ETF drift and cash financing, verified signal timing and compared the common ETF sample. This replication was conducted with prior knowledge of the first run. The same short-horizon tests failed and the holdout stayed sealed. No orders.

AQR-TSMOM | DIES | SHARPE ALL / LOCKED N/A / N/A (pre-lock 0.42) | MAX DD -26.26% | T-STAT 2.54 | 5 short-window losses | NEXT TEST independent ETF universe

## 2026-12-12 · WorldQuant 101 alphas · Run 4

Read AGENTS.md, research/AGENTS.md and RESEARCH.md. Branch `research/worldquant-101-alphas-2026-12-12` follows the unmerged Run 1 replication. Research and evaluation took place December 12 in Toronto. Verified the saved results and completed handoff December 13. Copied source at 8901e9d, specified the [protocol](../research/worldquant-101-alphas/protocol.md) at 62866f5 and published [the freeze](../research/worldquant-101-alphas/frozen.json) at 6246f92 before opening the holdout.

[Source audit](../research/worldquant-101-alphas/AUDIT.md) · [Formula dependencies](../research/worldquant-101-alphas/formula_audit.csv) · [Manual checks](../research/worldquant-101-alphas/manual_checks.csv) · [Development coverage](../research/worldquant-101-alphas/dev_coverage.csv) · [Repo screen](../research/worldquant-101-alphas/repo65_summary.csv) · [Repo years](../research/worldquant-101-alphas/repo65_annual.csv) · [S&P screen](../research/worldquant-101-alphas/sp500_summary.csv) · [S&P years](../research/worldquant-101-alphas/sp500_annual.csv) · [Daily files and results](../research/worldquant-101-alphas/README.md).

Compared 101 formulas with Appendix A and independently translated 10. Ran the repo first and then the current S&P roster. Free daily inputs lacked true stock VWAP. Under the user's instruction, tested both proxies separately and restricted the final portfolios to the 58 non-VWAP formulas before filtering. Current members and industry labels embed selection bias. Estimated share counts were incomplete for alpha 56. [Correlations](../research/worldquant-101-alphas/correlations.csv) · [Selection](../research/worldquant-101-alphas/selection.csv) · [Survivors](../research/worldquant-101-alphas/survivors.csv) · [Attacks](../research/worldquant-101-alphas/attacks.csv) · [Development checks](../research/worldquant-101-alphas/validation.csv).

Evaluated both frozen portfolios together once, using a single signal path per universe with standard and doubled charges. No refit or proxy evaluation on the locked data. The locked S&P 500 result was -43.47% and the repo result was -62.30%. Both failed the desk criteria. No orders. [Evaluation log](../research/worldquant-101-alphas/evaluation.json) · [Locked coverage](../research/worldquant-101-alphas/locked_coverage.csv) · [Terminal metrics](../research/worldquant-101-alphas/terminal_metrics.csv) · [Cost reconciliation](../research/worldquant-101-alphas/trading_costs.csv) · [Validation](../research/worldquant-101-alphas/terminal_validation.csv) · [Pass checks](../research/worldquant-101-alphas/criteria.csv).

WORLDQUANT-101 | DIES | SHARPE ALL / LOCKED -3.96 / -2.41 | MAX DD -98.74% | T-STAT -17.97 | turnover and locked losses | NEXT TEST weekly rebalancing

## 2026-12-13 · Betting against beta · Run 2 replication

Branch `research/aqr-betting-against-beta-2026-12-13`. [Research memo](../research/aqr-betting-against-beta/replication/README.md) · [original and paper audit](../research/aqr-betting-against-beta/replication/AUDIT.md) · [frozen tests](../research/aqr-betting-against-beta/replication/protocol.md). Kept the earlier embargo date. The repo 65 ran before today's S&P directory. All returns are after fees, slippage and financing. No orders.

From 2013-02-01 to 2024-12-11, net CAGR was -4.37% and -3.05%, Sharpe -0.194 and -0.148. Realized beta breached ±0.1 in 118/142 and 113/142 full months. [Results](../research/aqr-betting-against-beta/replication/summary.csv) · [monthly leg betas](../research/aqr-betting-against-beta/replication/monthly_legs.csv) · [unshrunk exposures](../research/aqr-betting-against-beta/replication/raw_exposures.csv).

Across both base books the worst month was January 2023 in Repo 65, -18.37% net. Both sides lost. The shorts contributed -14.034 points, led by TSLA, NVDA, META. [Monthly attribution](../research/aqr-betting-against-beta/replication/worst.csv) · [names](../research/aqr-betting-against-beta/replication/worst_holdings.csv).

After checking online membership records and archived yfinance histories, the measured fixed-minus-dated CAGR differences were -1.63 and -3.28 percentage points a year. These conditional estimates cannot recover an unrecorded stock rule or every missing delisting. [Intervals](../research/aqr-betting-against-beta/replication/selection.csv) · [data limitations](../research/aqr-betting-against-beta/replication/MEMBERSHIP.md) · [coverage](../research/aqr-betting-against-beta/replication/selection_coverage.csv).

All 18 main checks failed their combined conditions. The [gate](../research/aqr-betting-against-beta/replication/gate.csv) kept the [locked period closed](../research/aqr-betting-against-beta/replication/holdout.json). [Output checks](../research/aqr-betting-against-beta/replication/output_checks.csv) · [replay of prior run](../research/aqr-betting-against-beta/replication/bridge.csv). The verdict uses the repo 65 pre-lock metrics.

AQR-BAB | DIES | SHARPE ALL / LOCKED N/A / N/A (65 pre-lock -0.19) | MAX DD -54.05% | T-STAT -0.57 | losses and beta breaches | NEXT TEST unshrunk beta limits

## 2026-12-13 · Avellaneda–Lee · Run 3 replication

Branch research/avellaneda-lee-stat-arb-2026-12-13. Read the desk and research instructions. Copied the [strategy](../research/avellaneda-lee-stat-arb/replication/upstream.py) and [skill](../research/avellaneda-lee-stat-arb/replication/SKILL.md), mapped [paper passages](../research/avellaneda-lee-stat-arb/replication/source_index.csv) in the [code audit](../research/avellaneda-lee-stat-arb/replication/AUDIT.md), and froze the [protocol](../research/avellaneda-lee-stat-arb/replication/protocol.md) before evaluation. Kept the earlier embargo. No orders.

**PCA lost less.** From 2000-01-03 to 2024-12-11 the ETF and PCA books had Sharpe ratios of -1.002 and -0.846, drew down -43.74% and -39.05%, held stocks for 10.05 and 8.73 sessions on average, and traded 31.63× and 26.63× equity per year. Both the sector funds and SPY traded at the next close with fees and slippage. [Memo](../research/avellaneda-lee-stat-arb/replication/README.md) · [All cases](../research/avellaneda-lee-stat-arb/replication/summary.csv) · [Costs](../research/avellaneda-lee-stat-arb/replication/costs.csv) · [Hedge audit](../research/avellaneda-lee-stat-arb/replication/book_checks.csv).

- August 2007 — ETF -0.03%, PCA -0.17%.
- March 2020 — ETF +2.31%, PCA -1.07%.

[Stress months](../research/avellaneda-lee-stat-arb/replication/stress_months.csv) · [Daily books](../research/avellaneda-lee-stat-arb/replication/daily.csv.gz) · [Monthly results](../research/avellaneda-lee-stat-arb/replication/monthly.csv) · [Reconciliation](../research/avellaneda-lee-stat-arb/replication/reconciliation.csv) · [Verification](../research/avellaneda-lee-stat-arb/replication/published_checks.csv). The fixed list and sector assignments carry survivorship bias. The paired 95% interval for PCA’s Sharpe advantage was [-0.23, +0.54] on complete months. [Resampling](../research/avellaneda-lee-stat-arb/replication/ranking_interval.csv).

All 24 main tests lost money. With costs doubled, the two baseline Sharpe ratios were -2.511 and -2.236. The [checks](../research/avellaneda-lee-stat-arb/replication/gate.csv) kept the [holdout sealed](../research/avellaneda-lee-stat-arb/replication/holdout.json). Drawdown and t in the verdict use the pre-lock PCA portfolio.

AVELLANEDA-LEE | DIES | SHARPE ALL / LOCKED N/A / N/A (PCA pre-lock -0.85) | MAX DD -39.05% | T-STAT -3.90 | all 24 lost after costs | NEXT TEST hedge rebalance bands

## 2026-12-14 · Run 4 · WorldQuant 101 replication

Read the research and root instructions and the WorldQuant skill. The [plan](../research/worldquant-101-replication/plan.md) follows the [frozen study](../research/worldquant-101-alphas/protocol.md) in PR #5. Rebuilt the 65 repo stocks before the current S&P directory on branch `research/worldquant-101-alphas-2026-12-14` using the original pre-lock yfinance inputs. [Source and roster](../research/worldquant-101-replication/inputs.json) · [Parser checks](../research/worldquant-101-replication/translations.csv) · [Daily panels](../research/worldquant-101-alphas/README.md#data-for-review) · [Reconstructed file digests](../research/worldquant-101-replication/reconciliation.csv).

The ten independently translated IDs yielded 365,105 paired comparisons with matching ranks and missing masks. The [annual screens](../research/worldquant-101-replication/all_signals.csv) reproduced the [survivors](../research/worldquant-101-replication/survivors.csv) after [correlation pruning](../research/worldquant-101-replication/direct_pairs.csv). The matched-date S&P rank IC fell from 0.01869 over the next day to 0.00811 over the first full day following next-close entry. [Timing](../research/worldquant-101-replication/timing.csv) · [Attacks, including the separate OHLC4 and typical-price books](../research/worldquant-101-replication/attacks.csv) · [Execution checks](../research/worldquant-101-replication/validation.csv).

The [first and only frozen evaluation](../research/worldquant-101-alphas/evaluation.json) was already complete. Checked its saved [return ledgers](../research/worldquant-101-replication/ledger_check.csv) without reloading raw locked prices. Locked net returns were -43.47% for the S&P and -62.30% for the repo. Both failed all [four requirements](../research/worldquant-101-replication/gates.csv). The [report](../research/worldquant-101-replication/README.md) details survivor bias, missing histories and VWAP limitations. No orders or paper-system changes.

WORLDQUANT-101 | DIES | SHARPE ALL / LOCKED -3.96 / -2.41 | MAX DD -98.74% | T-STAT -17.97 | turnover and locked losses | NEXT TEST weekly rebalancing

## 2026-12-14 · Run 5 · Variance risk premium

On `research/bollerslev-variance-risk-premium-2026-12-14` I read the repo and research rules, copied the [desk strategy](../research/bollerslev-variance-risk-premium/original.py) and reproduced the [published horizon table](../research/bollerslev-variance-risk-premium/paper_regressions.csv) before testing SPY. Over January 1990 to December 2007 the quarterly slope was 0.421 versus 0.47 in [Bollerslev, Tauchen and Zhou](https://public.econ.duke.edu/~get/wpapers/btz.pdf#page=18), with adjusted R² of 4.56% versus 6.82%. The desk used daily squared log returns. The paper used intraday and overnight returns. [Source extraction](../research/bollerslev-variance-risk-premium/publication.json) · [Paper inputs](../research/bollerslev-variance-risk-premium/paper_inputs.csv) · [Monthly values](../research/bollerslev-variance-risk-premium/paper_months.csv) · [Means](../research/bollerslev-variance-risk-premium/paper_means.csv) · [Total-return sensitivity](../research/bollerslev-variance-risk-premium/paper_total_return.csv).

The [protocol](../research/bollerslev-variance-risk-premium/protocol.md) fixed monthly refits with matured outcomes, next-close execution, 63/21 as primary and 10 or 20 bp per side. From 2008-01-02 through 2024-12-13 the primary returned 10.60% annualized against 10.84% for SPY. The [full grid](../research/bollerslev-variance-risk-premium/development.csv) retained positive growth across the six primary combinations at both costs. [Series coverage](../research/bollerslev-variance-risk-premium/dev_inputs.csv) · [Forecasts](../research/bollerslev-variance-risk-premium/forecasts.csv) · [Closing decisions](../research/bollerslev-variance-risk-premium/decisions.csv) · [Daily net](../research/bollerslev-variance-risk-premium/daily_net.csv.gz) · [Fees](../research/bollerslev-variance-risk-premium/daily_cost.csv.gz) · [Net months](../research/bollerslev-variance-risk-premium/monthly.csv) · [Paired intervals](../research/bollerslev-variance-risk-premium/paired_months.csv).

- 2008 — -21.41%. The nine-day index was unavailable.
- 2018 — -1.22%.
- 2020 — -4.84%.

On matched dates, VIX3M minus VIX9D increased mean squared error by 3.39% and lowered Sharpe from 0.944 to 0.700. [Prediction tests](../research/bollerslev-variance-risk-premium/predictive_tests.csv) · [VIX and mean controls](../research/bollerslev-variance-risk-premium/benchmarks.csv) · [Regressions](../research/bollerslev-variance-risk-premium/regressions.csv) · [Timing attribution](../research/bollerslev-variance-risk-premium/episodes.csv). The premium looks more like a gauge of fear than a dependable timing signal.

The [annual losses](../research/bollerslev-variance-risk-premium/crisis.csv) failed the predeclared [attacks](../research/bollerslev-variance-risk-premium/checks.csv). The [holdout](../research/bollerslev-variance-risk-premium/gate.json) remained sealed. The [offline checks](../research/bollerslev-variance-risk-premium/validation.json) verified 4,200 refits and the [independent replay](../research/bollerslev-variance-risk-premium/source_audit.csv) covered 199,576 account-days. See the [report and chart](../research/bollerslev-variance-risk-premium/README.md) for limits and reproduction. No orders or desk changes.

BOLLERSLEV-VRP | DIES | SHARPE ALL / LOCKED N/A / N/A (pre-lock 0.67) | MAX DD -42.47% (pre-lock) | T-STAT 3.10 (pre-lock) | losses in 2008, 2018 and 2020 | NEXT TEST exposure-matched SPY
