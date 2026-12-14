# Verifying the replication

[Memo](README.md) · [Source map](AUDIT.md) · [Frozen plan](protocol.md) · [Direct dependency versions](requirements.txt)

Run from the repository root. Read [AGENTS.md](../../../AGENTS.md), [the research instructions](../../AGENTS.md) and [RESEARCH.md](../../RESEARCH.md) first. Use Python with assertions enabled. This study used CPython 3.13.7 and the versions in requirements.txt. Run each step only if the previous step succeeds.

## Review from GitHub without prices

Only NumPy and pandas are required for the calculations below. Matplotlib produces the optional chart. This path reads the included ledgers, makes no external requests and leaves the journal unchanged.

```sh
d=research/avellaneda-lee-stat-arb/replication
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MPLCONFIGDIR="$d/local/mpl"
python -B "$d/review.py"
python -B "$d/comparison.py"
python -B "$d/costs.py"
python -B "$d/report.py"
python -B "$d/chart.py"
```

[review.py](review.py) checks the recorded SHA-256 hashes, recompounds every case using log returns, recalculates stock holding durations, matches hedge trades to daily costs and positions, and independently verifies the grid, stress months and decision. The [check file](published_checks.csv) records maximum absolute discrepancies. The [comparison](comparison.py) pairs both strategies in every resampling draw. The report uses the recorded decision and asserts the expected outcome. If inputs change enough to reverse any finding, investigate before relying on the narrative. The optional journal flag appends this entry once in the original checkout.

## Locate each rule in the paper

```sh
python -B "$d/passages.py"
```

With requests and PyMuPDF installed this retrieves the public journal PDF when the local copy is absent. The program checks the publisher-copy hash, creates the bookmarks and margin marks in `local/paper-with-rule-locations.pdf`, and verifies page text before and after annotation. The [public index](source_index.csv) identifies the exact passages even without the local reader. The source PDF and renderings stay outside Git.

## Recompute the signals and trades

Use a separate research copy when downloading fresh data. The following steps write a new [input manifest](inputs.csv) and calculated outputs. Archive the committed hashes first so you can detect a vendor revision. The daily price source is yfinance with explicit start and exclusive end arguments. The rate is [FRED DGS3MO](https://fred.stlouisfed.org/series/DGS3MO). The downloader stops at December 11, 2024. The same price and rate boundary from the previous study keeps an extra day under embargo. There is no locked-period loader.

```sh
python -B "$d/data.py"
python -B "$d/signals.py"
python -B "$d/study.py"
python -B "$d/verify_books.py"
python -B "$d/verify_signals.py"
python -B "$d/boundaries.py"
```

Then follow the offline review steps. Rebuilding from a saved cache requires the matching `local/bars/daily_SYMBOL.csv` files and `local/rate.csv`. With matching caches, the frozen universe and input manifest allow starting at signals.py. Every market input is checked against the manifest. Re-downloads can differ owing to revisions, and different linear algebra libraries can change the final digits. [prior_check.py](prior_check.py) is optional and needs the previous study's local price vintage as well. Its saved [reconciliation](reconciliation.csv) accompanies this run. The public check does not claim independent price verification.

## Reading the files

- [summary.csv](summary.csv) has one row per case. The case name gives model, regression length, entry magnitude, basis points per side, stock sizing and execution lag. A lag of one means the next trading close. Only rows with grid set to True count for [the decision](gate.csv). The [holdout record](holdout.json) pins the protocol, key ledgers and result hashes.
- [daily.csv.gz](daily.csv.gz) and [monthly.csv](monthly.csv) contain all cases. For ETF, PCA and Basket, the named daily files show realized net asset value before and after fills, cash and excess returns. Fees, slippage and net contributions are fractions of opening equity. Net returns already include costs. Cash accrues at the previous trading session’s available rate times elapsed calendar days divided by 36,500.
- Closing weights use equity after costs. Hedge columns begin with `hedge_`. For Basket, combine the two columns of each stock before measuring gross or trades. [ETF weights](ETF_weights.csv.gz) · [PCA weights](PCA_weights.csv.gz) · [Basket weights](Basket_weights.csv.gz).
- For the primary models each hedge file shows signed changes divided by pre-trade equity and total charges divided by opening equity. The stock files record each episode, signal values, entry speed and exit reason. Comparing adjusted shares across closes verifies the no-resize convention. [ETF fills](ETF_hedge_trades.csv.gz) · [SPY fills](PCA_hedge_trades.csv.gz) · [Book checks](book_checks.csv).
- [Estimation dates](estimation_days.csv) give the oldest eligible return and the next execution date. [Fit examples](fit_examples.csv) include rejected names. [Independent fits](fit_checks.csv) use singular value decomposition, separate OLS and a direct comparison to the isolated estimator in the untouched source. [Threshold tests](threshold_checks.csv) cover equality, invalid scores and signals crossing the entire interval.
- Reported drawdowns include initial wealth. Sharpe and volatility annualize daily observations with 252 sessions. Net CAGR uses elapsed calendar time. The monthly t-statistic is the sample mean divided by its ordinary estimated standard error. Annual turnover sums both sides and divides by the number of 252-session years. The last partial month is excluded from inference. [Crisis observations](crisis.csv) · [Paired ranking](ranking_interval.csv).
