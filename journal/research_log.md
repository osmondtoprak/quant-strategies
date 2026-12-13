# Research log

## 2026-12-12 · AQR time series momentum · Run 1

Branch `research/aqr-tsmom-2026-12-12`. Read AGENTS.md and research/RESEARCH.md. Copied original at 0338f66. Reviewed the published paper, froze the protocol at dd1a7c6 and used daily adjusted yfinance and FRED DGS3MO observations only before the lock. All symbols loaded. Verified inputs and endpoint, eligible history, lagged execution, initial and exit fees, prior signals under truncation, monthly t, annual totals and drawdown.

See [line audit and changes](../research/aqr-tsmom/AUDIT.md), [input hashes](../research/aqr-tsmom/inputs.csv), [test rules](../research/aqr-tsmom/protocol.md), [results](../research/aqr-tsmom/README.md), [desk tests](../research/aqr-tsmom/desk.csv), [factor tests](../research/aqr-tsmom/factor.csv) and both sets of daily, monthly, target and yearly CSVs in that directory. The four neighbors, class omissions, doubled costs and extra delay passed their screens. Five grid cases lost money in both portfolios. Stopped before any locked fetch. No orders. All statistics in the verdict are pre-lock where available.

AQR-TSMOM | DIES | SHARPE ALL / LOCKED N/A / N/A (pre-lock 0.42) | MAX DD -26.26% | T-STAT 2.54 | 5 short-lookback losses | NEXT TEST common ETF history
