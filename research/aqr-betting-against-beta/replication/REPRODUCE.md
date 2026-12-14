# Reproduction guide

[Research note](README.md) · [Audit](AUDIT.md) · [Protocol](protocol.md) · [Archive protocol](archives_protocol.md) · [Post-test explanations](diagnostic_protocol.md)

Run from the repository root with Python and the libraries in [environment.txt](environment.txt). Do not disable assertions. The standard report review needs only NumPy and pandas, plus Matplotlib for the chart. The saved artifacts permit an offline review without obtaining market data. Run scripts individually, stopping at the first failed check.

```sh
d=research/aqr-betting-against-beta/replication
export MPLCONFIGDIR="$d/local/mpl" OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
python -B "$d/check_outputs.py"
python -B "$d/exposure.py"
python -B "$d/selection.py"
python -B "$d/report.py"
python -B "$d/chart.py"
```

The two compressed all-daily files are ordinary gzipped CSV. The compact [monthly table](MONTHLY.md) contains each signed leg and the net factor. Full rows in [monthly.csv](monthly.csv) give the unscaled betas, target and actual exposures, contributions and risk checks. Costs are already allocated to the two sides. Do not subtract the cost column again.

## Source text

```sh
python -B "$d/source_pdf.py"
python -B "$d/paper_map.py"
```

Open the generated file at `local/paper-with-rule-locations.pdf` in the study folder. Select a bookmark to see the authors’ exact sentence and surrounding equations. The PDF stays off GitHub. The [rule index](source_index.csv) also links to the corresponding pages of the original.

## Development data

Use a separate research copy for a fresh download. The [frozen roster](roster.csv), [events](events.csv) and [identity table](identity.csv) fix membership independently of future website changes. The live directory parser is unnecessary for a replay. The local input cache, the raw daily bars and third-party archives are excluded from version control. The comparison study never retrieves a price on or after December 12, 2024. The procedure retains one extra day of embargo from the earlier study.

```sh
python -B "$d/inputs.py" repo sp removed alias rate
python -B "$d/universes.py"
python -B "$d/size_inputs.py"
python -B "$d/panel.py"
python -B "$d/study.py"
python -B "$d/verify_estimators.py"
```

Compare the source and coverage hashes with this branch before interpreting a rerun. Current vendor revisions, delistings and unavailable share records can change the panel, even under a fixed date limit. The archived baseline comparison in [bridge.py](bridge.py) additionally needs the original research cache in the parent directory. It reconstructs that earlier account from hashed stock prices and cash observations. Never load binary caches from an untrusted source.

## Historical membership supplement

```sh
python -B "$d/archives.py"
python -B "$d/archived_bars.py" 2020 2021
python -B "$d/dated.py" fetch
python -B "$d/diagnostics.py"
python -B "$d/vintage_check.py"
```

The [vintage inventory](archive_inventory.csv) includes price-file hashes and endpoints. [Reference hashes](reference.csv) are Git blob IDs. The program refuses different membership content. Compare the diagnostics with [selection.csv](selection.csv), [archive decisions](archive_decisions.csv) and [archive checks](archive_check.csv). The annual snapshots and historical event lists supply identities only. All price archives must document yfinance and predate the embargo. No missing terminal value is supplied by another vendor.

## Reading the statistics

Daily Sharpe and volatility use 252 sessions. Calendar CAGR uses the actual date span in years. Drawdown includes initial wealth. To agree with Eq. 17 at month ends, the daily index inside each calendar month is one plus the funded return since month start minus the compounded cash return over those days. Daily ratios of that index form the chain. The t-statistic uses the sample standard error of complete monthly net factor returns. The HC1 intervals concern market beta, independently of that t-statistic.

The [decision record](holdout.json) hashes the frozen protocol, net statistics and monthly series. Any required failure blocks access to the locked data. Nothing in these commands requests a terminal test. Research code contains no broker connection.
