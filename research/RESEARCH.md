# Research rules

Read this file before every research run.

## Scope and files

- Research and paper trading only. No live order ever leaves this folder without the user's written `GO LIVE`.
- Work only in `research/`, `journal/`, `orders/` and `broker/`. These file rules replace the file rules in the repository's AGENTS.md for research runs.
- Copy a strategy into `research/` before changing it. Never edit `strategies/`, `bots/` or `skills/`.
- Study US ETFs and large US stocks only. Use only free daily data from yfinance, the Ken French library, FRED or Cboe.
- Stop and ask the user only for a missing data source or a rule you cannot follow. Decide everything else within these rules.

## Test protocol

1. Lock the last 24 months. Build and tune using only the preceding history. Freeze the strategy, parameters, four nearest settings and evaluation procedure before opening the locked months. Open them once, at the very end, for the final evaluation.
2. Charge 5 bps in fees plus 5 bps in slippage per side on every trade. Double both components for the cost stress test. Report every result after costs.
3. Never enter a price, return or result from memory. Every reported number must come from a file written by your own code. Record the supporting file paths in the run log.

## Pass bar

A strategy SURVIVES only if all four checks pass. Otherwise it DIES.

- The full-history t-statistic of the mean monthly return is strictly above 2.0.
- The locked period has a positive return after costs.
- The return remains positive with costs doubled.
- Each of the four nearest settings retains at least half the selected setting's Sharpe ratio.

## Journal and handoff

Append every run's log to `journal/research_log.md`. Preserve earlier entries. End every run with one verdict line in this format, choosing one verdict and filling in the fields.

```text
STRATEGY | SURVIVES or DIES | SHARPE ALL / LOCKED | MAX DD | T-STAT | WHAT HELD or WHAT KILLED IT | NEXT TEST
```

Use a new branch named `research/<strategy>-<date>` for each run. Commit `research/` and `journal/`, push the branch and open a pull request with the verdict line as its title. Never merge it.
