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
