"""Write the memo, verdict and optional append-only journal entry from the checked evidence."""

from pathlib import Path
import argparse
import json
import pandas as pd

D = Path(__file__).resolve().parent
ROOT = D.parents[2]
BRANCH = "research/avellaneda-lee-stat-arb-2026-12-13"
PREFIX = "../research/avellaneda-lee-stat-arb/replication/"
HEADING = "## 2026-12-13 · Avellaneda–Lee · Run 3 replication"


def read(name):
    return pd.read_csv(D / (name + ".csv"))


def table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|---|" + "---:|" * (len(header) - 1)]
    for line in rows:
        assert len(line) == len(header)
        out.append("| " + " | ".join(str(i) for i in line) + " |")
    return "\n".join(out)


def main(journal=False):
    s = read("summary")
    gate = read("gate")
    ev = json.loads((D / "holdout.json").read_text())
    grid = s[s.grid]
    base = s[s.baseline].set_index("model")
    doubled = grid[(grid.window == 60) & (grid.entry == 1.25) & (grid.bps == 20)].set_index("model")
    x, p = base.loc["ETF"], base.loc["PCA"]
    leader = ev["leader"]
    b = base.loc[leader]
    near = gate[gate.neighbor]
    assert leader == "PCA" and p.sharpe > x.sharpe and ev["loss_count"] == len(grid) == ev["grid_cases"]
    assert not ev["permitted"] and not ev["locked_accessed"] and not gate.passed.any()
    assert not near.retains_half.any() and len(near) == 8
    assert (s.net < 0).all() and (base.t < 0).all() and (base.cap_days == 0).all()
    assert len(s.start.unique()) == len(s.end.unique()) == 1
    stats = read("comparison").set_index("model")
    ribbon = read("ranking_interval").iloc[0]
    fees = read("costs").set_index("model")
    delta = fees.loc["PCA minus ETF"]
    assert (
        delta.stock_cost_bp > 0 and delta.hedge_cost_bp < 0 and delta.cost_bp < 0 and delta.net_bp > 0
    )
    crisis = read("stress_months").set_index(["period", "model"])
    aug, mar = "2007-08", "2020-03"
    ax, ap, mx, mp = [
        crisis.loc[key] for key in [(aug, "ETF"), (aug, "PCA"), (mar, "ETF"), (mar, "PCA")]
    ]
    assert ax.net > ap.net and mx.net > mp.net and mx.net > 0 and mp.net < 0
    steps = read("reconciliation").set_index(["model", "step"])
    prior = steps.xs("earlier convention", level="step")
    entry = steps.xs("entry sizing", level="step")
    tested = read("published_checks")
    books = read("book_checks").set_index("model")
    fits = read("fit_checks")
    thresholds = read("threshold_checks")
    eras = read("eras").query("period=='from 2011'").set_index("model")
    same = s[s.lag == 0].set_index("model")
    assert same.at["ETF", "sharpe"] > same.at["PCA", "sharpe"]
    counts = read("universe").groupby("asset").size()
    estimation = read("estimation_days")
    verdict = (
        f"AVELLANEDA-LEE | DIES | SHARPE ALL / LOCKED N/A / N/A ({leader} pre-lock {b.sharpe:.2f}) "
        f"| MAX DD {b.dd:.2%} | T-STAT {b.t:.2f} | all {len(grid)} lost after costs | NEXT TEST hedge rebalance bands"
    )
    baseline = table(
        ["Metric", "Sector ETFs", "PCA + SPY"],
        [
            [label, format(x[k], fmt), format(p[k], fmt)]
            for label, k, fmt in [
                ("Compounded net excess return", "net", ".2%"),
                ("Net excess CAGR", "cagr", ".2%"),
                ("Annual volatility", "vol", ".2%"),
                ("Annualized Sharpe", "sharpe", ".3f"),
                ("Maximum drawdown", "dd", ".2%"),
                ("Drawdown low", "trough", ""),
                ("Monthly t-statistic", "t", ".2f"),
                ("Stock round trips", "trades", ",d"),
                ("Mean holding days", "mean_days", ".2f"),
                ("Median holding days", "median_days", ".0f"),
                ("Annual turnover × equity", "turnover", ".2f"),
                ("Stock turnover ×", "stock_turn", ".2f"),
                ("Hedge turnover ×", "hedge_turn", ".2f"),
                ("Annual fee and slippage charge", "annual_charge", ".2%"),
                ("Peak gross exposure", "peak_gross", ".2%"),
            ]
        ]
        + [
            ["Separate hedge trades", *(f'{books.at[u,"hedge_adjustments"]:,}' for u in base.index)],
            [
                "Positive complete years",
                *(f'{stats.at[u,"positive_years"]}/{stats.at[u,"complete_years"]}' for u in base.index),
            ],
        ],
    )
    rows = []
    for win in [60, 120]:
        for band in [1.0, 1.25, 1.5]:
            block = grid[(grid.window == win) & (grid.entry == band)].set_index(["model", "bps"])
            values = [block.loc[(u, c)] for c in [10, 20] for u in ["ETF", "PCA"]]
            rows.append([win, f"±{band:.2f}", *(f"{r.cagr:.2%} / {r.sharpe:.3f}" for r in values)])
    attack = table(["Days", "Open", "ETF 10 bp", "PCA 10 bp", "ETF 20 bp", "PCA 20 bp"], rows)
    stress = table(
        ["Month", "Model", "Net", "Stock pp", "Hedge pp", "Max DD", "Hold days", "Turn ×", "Hedge ×"],
        [
            [
                pd.Period(month).strftime("%B %Y"),
                u,
                f"{r.net:+.2%}",
                f"{r.net_stock*100:+.3f}",
                f"{r.net_hedge*100:+.3f}",
                f"{r.drawdown:.2%}",
                f"{r.mean_days:.2f}",
                f"{r.turnover:.2f}",
                f"{r.hedge_turn:.2f}",
            ]
            for (month, u), r in crisis.iterrows()
        ],
    )
    checks = s[(~s.grid) & (s.bps == 10)]
    diag = table(
        ["Separate diagnostic", "Net CAGR", "Sharpe", "Max DD", "Annual turn ×"],
        [
            [
                (
                    "15 factors hedged in stocks, daily reset"
                    if r.model == "Basket"
                    else (
                        "Variable PCA, 55% variance"
                        if r.model == "P55"
                        else r.model + (" same close" if r.lag == 0 else " daily reset")
                    )
                ),
                f"{r.cagr:.2%}",
                f"{r.sharpe:.3f}",
                f"{r.dd:.2%}",
                f"{r.turnover:.2f}",
            ]
            for r in checks.itertuples()
        ],
    )
    body = f"""# Avellaneda–Lee · U.S. equities

**DIES. PCA lost less.** Over {b.sessions:,} trading sessions, the sector ETF book lost {abs(x.net):.2%} relative to cash and the fixed PCA book lost {abs(p.net):.2%}. Every one of the {len(grid)} pre-specified tests lost money after costs. The last 24 months stayed sealed. No orders were created.

[Paper and code audit](AUDIT.md) · [Frozen protocol](protocol.md) · [Reproduction](REPRODUCE.md) · [Test results](summary.csv) · [Gate](gate.csv) · [Holdout record](holdout.json)

![Net excess wealth above cash for both methods and their daily paths in the two stress months](comparison.png)

## Head-to-head comparison

**{b.start} through {b.end}** · {counts.stock} fixed U.S. stocks · {counts.sector} sector funds and SPY · {b.window} sessions · ±{b.entry} entry · {b.bps} bp per side. The ETF book regresses each stock on one assigned fund and trades the corresponding hedge. PCA regresses stocks on the leading 15 eigenportfolios of the rolling correlation matrix. Following [§5.3](AUDIT.md#the-pca-hedge), the PCA portfolio trades SPY daily. The first possible fill is the close after the signal.

{baseline}

Every return here is in excess of the daily cash rate, after commissions and slippage on both legs. Turnover counts purchases and sales, including the final closeout, as multiples of equity before trading. A full round trip counts twice. Holding days measure the number of trading intervals from a stock fill to its exit. Partial December enters the daily results. The t-statistic uses {b.months} complete monthly observations. The verdict uses development drawdown and t. Full-history and locked statistics are unavailable.

[Daily ETF book](ETF_daily.csv) · [Daily PCA book](PCA_daily.csv) · [ETF trades](ETF_trades.csv) · [PCA trades](PCA_trades.csv) · [ETF monthly](ETF_monthly.csv) · [PCA monthly](PCA_monthly.csv) · [Annual results](years.csv) · [Comparisons](comparison.csv)

### What separated the two books

Annual hedge turnover fell from {x.hedge_turn:.2f}× equity with sector funds to {p.hedge_turn:.2f}× with SPY. Stock turnover rose from {x.stock_turn:.2f}× to {p.stock_turn:.2f}×. Compared with the ETF book, PCA saved {abs(delta.hedge_cost_bp):.1f} bp in annual hedge costs and spent {delta.stock_cost_bp:.1f} bp more on stock trades. The net cost saving of {abs(delta.cost_bp):.1f} bp was close to the {delta.net_bp:.1f} bp difference in annualized mean daily net returns. The two books held different stocks, so this is an accounting comparison. It cannot isolate a causal hedge effect. [Cost breakdown](costs.csv) · [ETF hedge trades](ETF_hedge_trades.csv.gz) · [SPY hedge trades](PCA_hedge_trades.csv.gz).

Both books lost ground after the publication year. From {eras.at['ETF','start']} the net Sharpe ratios were {eras.at['ETF','sharpe']:.3f} for ETFs and {eras.at['PCA','sharpe']:.3f} for PCA. The relative lead is uncertain. Resampling the same {ribbon.complete} complete months for both books in circular {ribbon.months_per_block}-month blocks gave a PCA-minus-ETF Sharpe gap of {ribbon.point:+.3f} with a 95% interval of [{ribbon.low:+.3f}, {ribbon.high:+.3f}]. The {ribbon.draws:,} draws measure sampling variation conditional on these stocks and assumptions. [Periods](eras.csv) · [Paired resampling](ranking_interval.csv).

## Stress months

{stress}

The stock and hedge contributions include costs. They sum to the compounded return before rounding. Drawdown restarts at the prior month-end. The holding column uses exits during that month. Turnover is for the month alone. In August both stock sleeves earned money and both hedges more than offset those gains. In March the sector book’s stocks earned {100*mx.net_stock:.2f} percentage points while the hedge cost {abs(100*mx.net_hedge):.2f} points including its trading charges. In March both PCA sleeves lost money. [Stress attribution](stress_months.csv) · [Every tested setting](crisis.csv).

## All requested attacks

Each cell gives **net CAGR / annualized Sharpe**. The entire grid combines both windows, three entry bands and both cost levels. Long and short exits stay at −0.50 and +0.75. The speed filter stays above 8.4 per year.

{attack}

Doubling fees and slippage reduced annual growth by {abs(stats.at['ETF','change_cagr_pp']):.2f} percentage points for the baseline ETF book and {abs(stats.at['PCA','change_cagr_pp']):.2f} for PCA. Both development t-statistics fall below the required 2.0. All {len(near)} neighbor checks missed their literal half-Sharpe thresholds. The four ordinary-cost neighbors per model were 60/1.00, 60/1.50, 120/1.25 and 120/1.00. The tied alternative 120/1.50 also lost money. The losses at double costs alone prevent opening the holdout.

[Full grid with trade counts, durations, drawdowns and turnover](summary.csv) · [Monthly returns](monthly.csv) · [Daily returns](daily.csv.gz) · [Checks per case](gate.csv)

## What changes under other implementations?

{diag}

With same-close fills the ETF version ranks first by Sharpe. This timing assumes that a trader can both observe and trade the closing print. For the basket experiment, the hedge trades the stocks that make up all 15 factors, netting offsetting orders in each issuer. Compare that row to the daily-reset PCA run. The variable model chose a median of {estimation.count_55.median():.0f} components. The fixed 15 explained a median {estimation.explained_15.median():.1%} of variance. These checks were excluded from the winner selection. [Estimation history](estimation_days.csv) · [Daily basket](Basket_daily.csv) · [All diagnostics including double costs](summary.csv).

### Scope and reliability

- The repo list and current sector assignments introduce selection bias. Requiring 252 valid returns in both models also delays eligibility. The paper’s broader, historically screened universe could produce different results. Rates use lagged FRED DGS3MO. Fractional execution at closing marks, reinvested distributions and equal borrowing and lending rates are assumptions. Hard-to-borrow charges, extra impact and taxes are omitted. [Universe](universe.csv) · [Input hashes](inputs.csv) · [Unavailable fills](blocked.csv).
- The prior study was known before the rebuild. Replaying its archived inputs matched its daily net returns within {prior.max_daily_reproduction_error.max():.2e}. After the price refresh and volume screen, sizing only new positions changed annual growth by {entry.at['ETF','cagr_change_bp']:+.2f} bp for ETF and {entry.at['PCA','cagr_change_bp']:+.2f} bp for PCA. [Step-by-step reconciliation](reconciliation.csv).
- [Fit checks](fit_checks.csv) covered {fits.dates.iloc[0]:,} signal dates and {fits.fits.iloc[0]:,} eligible stock-days per specification. [Boundary cases](threshold_checks.csv) tested {len(thresholds)} state transitions. [Trade checks](book_checks.csv) recomputed costs and hedge fills independently using adjusted shares. [Public-file checks](published_checks.csv) reconciled {len(tested)} cases and {tested.sessions.sum():,} daily rows.

{verdict}
"""
    (D / "README.md").write_text(body)
    (D / "verdict.txt").write_text(verdict + "\n")
    text = f"""{HEADING}

Branch {BRANCH}. Read the desk and research instructions. Copied the [strategy]({PREFIX}upstream.py) and [skill]({PREFIX}SKILL.md), mapped [paper passages]({PREFIX}source_index.csv) in the [code audit]({PREFIX}AUDIT.md), and froze the [protocol]({PREFIX}protocol.md) before evaluation. Kept the earlier embargo. No orders.

**PCA lost less.** From {b.start} to {b.end} the ETF and PCA books had Sharpe ratios of {x.sharpe:.3f} and {p.sharpe:.3f}, drew down {x.dd:.2%} and {p.dd:.2%}, held stocks for {x.mean_days:.2f} and {p.mean_days:.2f} sessions on average, and traded {x.turnover:.2f}× and {p.turnover:.2f}× equity per year. Both the sector funds and SPY traded at the next close with fees and slippage. [Memo]({PREFIX}README.md) · [All cases]({PREFIX}summary.csv) · [Costs]({PREFIX}costs.csv) · [Hedge audit]({PREFIX}book_checks.csv).

- August 2007 — ETF {ax.net:+.2%}, PCA {ap.net:+.2%}.
- March 2020 — ETF {mx.net:+.2%}, PCA {mp.net:+.2%}.

[Stress months]({PREFIX}stress_months.csv) · [Daily books]({PREFIX}daily.csv.gz) · [Monthly results]({PREFIX}monthly.csv) · [Reconciliation]({PREFIX}reconciliation.csv) · [Verification]({PREFIX}published_checks.csv). The fixed list and sector assignments carry survivorship bias. The paired 95% interval for PCA’s Sharpe advantage was [{ribbon.low:+.2f}, {ribbon.high:+.2f}] on complete months. [Resampling]({PREFIX}ranking_interval.csv).

All {ev['loss_count']} main tests lost money. With costs doubled, the two baseline Sharpe ratios were {doubled.at['ETF','sharpe']:.3f} and {doubled.at['PCA','sharpe']:.3f}. The [checks]({PREFIX}gate.csv) kept the [holdout sealed]({PREFIX}holdout.json). Drawdown and t in the verdict use the pre-lock PCA portfolio.

{verdict}
"""
    if journal:
        target = ROOT / "journal" / "research_log.md"
        original = target.read_text()
        if HEADING in original:
            assert text in original, "Existing journal entry differs. Preserve the record."
        else:
            with target.open("a") as f:
                f.write(("\n" if original.endswith("\n") else "\n\n") + text)
            assert target.read_text().startswith(original)
    print(verdict)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--journal", action="store_true", help="append this replication once")
    main(parser.parse_args().journal)
