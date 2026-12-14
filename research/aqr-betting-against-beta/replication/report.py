"""Render the research note, leg tables, selection estimates and exact handoff title."""

from pathlib import Path
import json
import pandas as pd
import numpy as np

D = Path(__file__).resolve().parent


def read(name):
    return pd.read_csv(D / (name + ".csv"))


def save(name, lines):
    (D / name).write_text("\n".join(lines).rstrip() + "\n")


U = ("repo65", "sp500")
names = dict(repo65="Repo 65", sp500="S&P 500")
s = read("summary").set_index(["universe", "case"])
risk = read("risk_summary").set_index("universe")
base = s.xs("base", level="case")
selections = read("selection")
archives = read("archive_comparison")
coverage = read("selection_coverage")
proof = json.loads((D / "holdout.json").read_text())
gate = read("gate")
worst = read("worst").iloc[0]
hold = read("worst_holdings").head(3)
a, b = base.loc[U[0]], base.loc[U[1]]
assert not proof["permitted"] and not gate.passed.any()
verdict = (
    f"AQR-BAB | DIES | SHARPE ALL / LOCKED N/A / N/A (65 pre-lock {a.sharpe:.2f}) | "
    f"MAX DD {a.dd:.2%} | T-STAT {a.t:.2f} | losses and beta breaches | NEXT TEST unshrunk beta limits"
)
assert len(verdict) <= 256
save("verdict.txt", [verdict])


def matched(u, case):
    return selections[
        (selections.end == a.end)
        & (selections.universe == u)
        & (selections.left == "base")
        & (selections.right == case)
    ].iloc[0]


def cov(end):
    return coverage[(coverage.endpoint == end) & (coverage.case == "datedArchives")].iloc[0]


def comparison(end):
    return archives[(archives.endpoint == end) & (archives.case == "datedArchives")].iloc[0]


def pct(v):
    return f"{v:+.2%}"


def pp(x):
    return f"{x:+.2f}"


def univ(k):
    return names[k]


def title_month(m):
    return pd.Timestamp(m + "-01").strftime("%B %Y")


def worst_text():
    assert (hold.entering_weight_target < 0).all() and (hold.new_weight_target < 0).all()
    pieces = [f"{r.symbol} {r.net_contribution*100:+.2f} pp" for r in hold.itertuples()]
    return (
        f"**{title_month(worst.month)} · {univ(worst.universe)} · {worst.net:.2%} net.** "
        f"Both legs lost. The low-beta longs contributed {worst.long_net*100:+.3f} percentage points and the high-beta shorts "
        f"{worst.short_net*100:+.3f} points. Those amounts already include {worst.cost_included*100:.3f} points of trading costs. "
        f"The largest losses came from shorts in rising stocks ({', '.join(pieces)}). "
        f"Signed realized betas were {worst.realized_long:+.3f} long and {worst.realized_short:+.3f} short, or {worst.realized_net:+.3f} net. "
        "The attribution is [by stock](worst_holdings.csv) and [by leg](worst.csv)."
    )


def monthly():
    m = read("monthly_legs")
    lines = [
        "# Monthly BAB returns and signed leg betas",
        "[Research note](README.md) · [Compact CSV](monthly_legs.csv) · [All cases](monthly.csv)",
        "",
        "Each row shows the net factor return, each leg’s beta immediately after trading and each signed realized slope measured over the calendar month. A short leg appears with its negative sign. The filled betas use formation estimates. The realized slopes include side-specific costs. An asterisk marks the partial final month, excluded from monthly inference.",
        "",
        "The daily ledgers also show drift before and after trading. The full monthly files add pre-scaling betas, dollars on each side, net contributions, included costs, turnover, peaks and breach flags.",
        "",
    ]
    for u in U:
        lines.extend(
            [
                f"## {univ(u)}",
                f"[Full monthly data]({u}_monthly.csv) · [Daily ledger]({u}_daily.csv)",
                "",
            ]
        )
        for year, g in m[m.universe == u].groupby(m.month.str[:4]):
            lines.extend(
                [
                    f"### {year}",
                    "",
                    "| Month | Net factor | Filled L | Filled S | Realized L | Realized S | Net β | Outside ±0.1 |",
                    "|---|---:|---:|---:|---:|---:|---:|---|",
                ]
            )
            for r in g.itertuples():
                marker = "" if r.complete else "∗"
                flag = "Yes" if r.realized_breach else "No"
                lines.append(
                    f"| {r.month}{marker} | {pct(r.net)} | {r.filled_long:+.5f} | {r.filled_short:+.5f} | {r.realized_long:+.3f} | {r.realized_short:+.3f} | {r.realized_net:+.3f} | {flag} |"
                )
            lines.append("")
    save("MONTHLY.md", lines)


def selection_text():
    x, y = matched("repo65", "seats"), matched("sp500", "datedArchives")
    c = cov(a.end)
    extra = comparison(a.end)
    gap = read("omissions")
    bank = gap[gap.right == "without FRCB"].iloc[0]
    data = read("removed_coverage")
    vint = read("vintage_effects")
    checks = read("archive_check")
    lines = [
        "# What changes when membership changes?",
        "[Research note](README.md) · [Paired differences and intervals](selection.csv) · [Coverage at each date](membership_coverage.csv)",
        "",
        "A positive difference would support inflation. **Both fixed lists performed worse than the corresponding reconstructed book.** These estimates are conditional on the available names and the explicit comparison rules. Exact survivorship bias remains unidentified.",
        "",
        "## Matched development period",
        "",
        "| Fixed list compared with… | Fixed CAGR | Control CAGR | Gap in pp | Δ Sharpe | Complete-month gap in pp | 95% interval in pp |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for u, case, label in [
        ("repo65", "admission", "Repo 65 · after latest admission"),
        ("repo65", "spells", "Repo 65 · prior spells restored"),
        ("repo65", "seats", "Repo 65 · known replacements"),
        ("sp500", "admission", "S&P · after latest admission"),
        ("sp500", "spells", "S&P · prior spells restored"),
        ("sp500", "history", "S&P · reversed change log"),
        ("sp500", "datedCurrent", "S&P · dated current names only"),
        ("sp500", "datedAvailable", "S&P · dated with former quotes"),
        ("sp500", "datedArchives", "S&P · dated with archives"),
        ("sp500", "directOnly", "S&P · archives, direct symbols only"),
    ]:
        r = matched(u, case)
        lines.append(
            f"| {label} | {pct(r.left_cagr)} | {pct(r.right_cagr)} | {pp(r.cagr_diff_pp)} | {r.sharpe_diff:+.3f} | {pp(r.complete_diff_pp)} | [{pp(r.ci_low_pp)}, {pp(r.ci_high_pp)}] |"
        )
    lines.extend(
        [
            "",
            f"Each gap subtracts the control's net CAGR from the corresponding fixed-list CAGR. Calendar-day CAGRs and daily Sharpes use all dates including the final partial month. The final columns use only the {a.months} complete months, annualizing the mean log growth of each leg of the comparison. [Selection code](selection.py) uses {int(x.draws):,} paired circular moving-block draws with {int(x.block_months)}-month blocks and seed {int(x.seed)}. The intervals are the 2.5th and 97.5th percentiles. They quantify variation over these months. They cannot account for unobserved failures, future list construction, uncertain company identities or archive selection.",
            "",
            "## Repo 65",
            "",
            "The [original universe file](https://github.com/Carm1ne6/quant-strategies/blob/8290b840d761504c8601e574ca612b58b8197ede/strategies/_lib/universes.py#L1-L16) enumerates stocks by sector. It supplies no historical inclusion rule. A later S&P entrant is replaced until its admission by the company it displaced, where that company can be identified and priced. This is an explicit counterfactual and does not reconstruct an undocumented historical repo portfolio. For AVGO the old LSI Corporation series was unavailable. A later unrelated issuer using LSI would give a false match, so that membership slot stays vacant.",
            "",
            "| Current name | Admission | Earlier name | Priced | Contribution to fixed − control in pp |",
            "|---|---|---|---|---:|",
        ]
    )
    for t in read("slot_effects").itertuples():
        lines.append(
            f"| {t.slot} | {t.since} | {t.predecessor} | {'Yes' if t.available else 'No'} | {t.contribution_pp:+.3f} |"
        )
    lines.extend(
        [
            "",
            f"Each contribution is a Shapley value, averaging how the net CAGR gap changes across all {len(read('slot_orders').order.unique())} orders in which the replacements can be applied. This allocates the effect of reranking the other stocks too. Keeping AVGO in place and changing only the resolved predecessors gives **{gap.iloc[0].difference_pp:+.2f} pp**. See [switches](slot_combinations.csv), [contributions](slot_effects.csv) and [omissions](omissions.csv).",
            "",
            "## S&P membership and missing exits",
            "",
            f"The [current directory](roster.csv) and [event log](events.csv) are independent of the daily market inputs. Of {len(data)} former symbols outside the current directory, {data.bars.eq(0).sum()} had no pre-lock bars under their former tickers. An old ticker returning quotes can still refer to another issuer. See [raw coverage](removed_coverage.csv), [identity references](identity.csv), [accepted and rejected spells](former_spells.csv) and [the associated rules](universes.py).",
            "",
            "A second reconstruction starts each year from [dated lists](https://github.com/shardul0701/SP500-Survivorship-bias-data-2004-2026) and applies recorded changes through each formation. These community snapshots can share upstream material with the event log. They are incomplete and can contain backfilled symbols. [Source IDs](reference.csv), [membership counts](reference_counts.csv) and [proxy assignments](reference_aliases.csv) preserve the evidence. The direct-symbol version skips alternate ticker assignments, retaining class punctuation normalization and identity exclusions. No price observations come from the membership lists.",
            "",
            f"Free [2020](https://www.kaggle.com/datasets/jacksoncrow/stock-market-dataset/versions/2) and [2021](https://www.kaggle.com/datasets/sheepb/stock-market-dataset-20002021/versions/1) daily archives explicitly document yfinance. The study uses a single vintage per added name. It requires uninterrupted daily price coverage from the first observation through the potential exit, plus a tradable terminal observation. This strict filter introduces its own selection effect. Files stop too early to cover the 2023 failures of SIVB and SBNY. No zero return or guessed recovery replaces an absent delisting. The [rejected file](archive_rejected.csv) had one observation per company-month. An additional [GitHub ZIP](https://github.com/DreamSoul-AI/Data-Collection/tree/f4abc70e400e1c6d8279fae1b6181f0cbe53dae5) contained no former-symbol match.",
            "",
            "| Matched end | Added names with weights | Member-months priced | Fixed CAGR | Dated CAGR | Gap in pp | Alternate vintage Δ in bp |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for r in selections.query("left=='base' and right=='datedArchives'").itertuples():
        alt = vint[vint.end == r.end].iloc[0]
        lines.append(
            f"| {r.end} | {comparison(r.end).archived_names} | {cov(r.end).fraction_priced:.1%} | {pct(r.left_cagr)} | {pct(r.right_cagr)} | {pp(r.cagr_diff_pp)} | {alt.change_bp:+.2f} |"
        )
    lines.extend(
        [
            "",
            f"At the full development endpoint an average {c.mean_priced:.1f} of {c.mean_size:.1f} reference members had prices at formation. An average {c.mean_eligible:.1f} passed the full eligibility screen. The reconstructed book still had a t-statistic of {extra.t:.2f} and {extra.realized_fails}/{extra.months} realized beta breaches. Matching dates and charging final liquidation on every book keeps shorter windows comparable. [Details](archive_comparison.csv) · [monthly returns](archive_monthly.csv) · [eligible names](archive_used.csv) · [exclusions](archive_decisions.csv).",
            "",
            f"The {len(checks)} overlap checks all had daily-return correlation at least {checks.correlation.min():.4f}. A few individual dates differed materially, so an additional check replaces each interchangeable vintage with the other one on the same names. The largest absolute change in net CAGR across endpoints was {vint.change_bp.abs().max():.2f} bp. [Revisions](revisions.csv) · [vintage checks](vintage_effects.csv).",
            "",
            f"First Republic is an example where missing a failed firm can hurt a long-short factor. In the dated book the FRCB proxy was short when it fell. Including that history changed annualized performance by {bank.difference_pp:+.3f} pp relative to dropping it entirely. The simulation delayed the trade pending positive volume. Actual stock borrow and the ability to add shorts after a suspension are unknown. This is a sensitivity check, with no inference for other failed banks. [Bank ledger](bank_exit.csv) · [omissions](omissions.csv).",
        ]
    )
    save("MEMBERSHIP.md", lines)


def note():
    x, y = matched("repo65", "seats"), matched("sp500", "datedArchives")
    ra, rb = risk.loc[U[0]], risk.loc[U[1]]
    roster = read("roster")
    priced = pd.concat([read("repo_coverage"), read("sp_coverage")], ignore_index=True)
    priced = priced[priced.symbol != "SPY"]
    checks = read("output_checks")
    lines = [
        "# Betting against beta · Run 2 replication",
        "",
        "**DIES.** The two fixed lists lost money after costs. Both hit the intended beta targets when the portfolios were formed, then breached the ±0.1 band. The locked period remains sealed. No orders were created.",
        "",
        "[Monthly leg table](MONTHLY.md) · [Download the CSV](monthly_legs.csv) · [Membership analysis](MEMBERSHIP.md) · [Source audit](AUDIT.md) · [Reproduction](REPRODUCE.md)",
        "",
        f"**{a.start} through {a.end}** · {a.sessions:,} sessions · {a.months} complete months · fees and slippage of 10 bp per side. Full and locked Sharpe are unavailable. Verdict metrics use the repo 65 development book.",
        "",
        "| Universe | Net total | CAGR | Volatility | Sharpe | Max drawdown | Monthly t | Realized β breaches |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for u in U:
        r = base.loc[u]
        lines.append(
            f"| {names[u]} | {pct(r.net)} | {pct(r.cagr)} | {r.vol:.2%} | {r.sharpe:.3f} | {r.dd:.2%} | {r.t:.2f} | {r.realized_fails}/{r.months} |"
        )
    lines.extend(
        [
            "",
            f"The run evaluated the repo list first and then the December 13, 2026 [S&P directory](roster.csv). Of {len(roster)} current securities, {priced.bars.gt(0).sum()} had pre-lock prices and {rb.held_at_least_once:.0f} eventually carried weight. The unavailable names were {', '.join(priced[priced.bars==0].symbol)}. Daily metrics include the partial last month and final liquidation. Inference and the worst-month search use complete months only. [Summary](summary.csv) · [coverage](sp_coverage.csv).",
            "",
            "![Net wealth and monthly realized market exposures for both strategies](factor.png)",
            "",
            "## Worst month across both unmodified books",
            "",
            worst_text(),
            "",
            "## Why beta neutrality failed",
            "",
            f"The intended signed leg betas were +1 and −1. The maximum absolute net beta immediately after a scheduled trade was {a.max_fill:.5f} for the repo book and {b.max_fill:.5f} for the index book. Using fixed formation betas, marked positions breached the limit during {a.drift_fails} and {b.drift_fails} months. Re-estimating betas through each close produced breaches during {a.updated_fails} and {b.updated_fails} months. Those counts include the partial final month. See [first and largest breaches](breaches.csv) and [the monthly checks](monthly_legs.csv).",
            "",
            "There is a second reason to question neutrality. The long leg used more dollars than the short leg. Adding the same prior to every beta makes the long side look more exposed and the shorts look less exposed. A zero using the shrunk betas can therefore coexist with negative exposure using the unshrunk estimates. The identity on the actual target weights is",
            "",
            "    β_shrunk = 0.6 × β_raw + 0.4 × (long dollars − absolute short dollars) / equity",
            "",
            f"Over the {a.months} complete months the average unshrunk target betas were {ra.mean_raw:+.3f} and {rb.mean_raw:+.3f}. The monthly realized slopes averaged {ra.mean_monthly_realized:+.3f} and {rb.mean_monthly_realized:+.3f}. Even allowing for noisy short regressions, approximate 95% HC1 intervals lay wholly outside the band in {ra.interval_outside:.0f} and {rb.interval_outside:.0f} months. These are individual, unadjusted intervals. This post-test diagnostic did not change any trade. [Weights check](raw_exposures.csv) · [risk summary](risk_summary.csv).",
            "",
            "## Attacks",
            "",
            "Each cell reports net CAGR, daily annualized Sharpe and the count of complete months outside the realized beta band. All main tests use identical endpoints.",
            "",
            "| Test | Repo 65 | S&P 500 |",
            "|---|---:|---:|",
        ]
    )

    def item(u, case):
        q = s.loc[(u, case)]
        return f"{pct(q.cagr)} / {q.sharpe:.3f} / {q.realized_fails}/{q.months}"

    for case, label in [
        ("half", "Half both beta windows"),
        ("double", "Double both windows"),
        ("shrink50", "50% weight on the raw beta"),
        ("shrink80", "80% weight on the raw beta"),
        ("sectorBeta", "Zero beta within each sector"),
        ("sectorDollar", "Zero dollars within each sector and zero target beta overall"),
        ("doubleCost", "Double costs to 20 bp per side"),
        ("drop5", "Remove five largest weights on each side"),
    ]:
        lines.append(f"| {label} | {item(U[0],case)} | {item(U[1],case)} |")
    lines.extend(
        [
            "",
            f"**{proof['failed']} of {proof['tests']} failed** including the baselines. Sector dollar neutrality gave positive net growth in both books, but neither kept beta within the band. Only the 80% shrinkage neighbor met the literal half-Sharpe test in each universe. The threshold is easy to pass when the starting Sharpe is negative. The negative base returns and beta violations independently rule out both books. [Pass conditions](gate.csv) · [holdout decision](holdout.json) · [daily and monthly statistics](summary.csv).",
            "",
            "### Additional checks",
            "",
            "| Test | Repo 65 | S&P 500 |",
            "|---|---:|---:|",
        ]
    )
    for case, label in [
        ("desk", "Normalize target gross exposure to one"),
        ("spyHedge", "One-day-lagged daily SPY hedge"),
        ("capSample", "Share-count subset"),
        ("dropCap5", "Remove five largest market caps per leg"),
    ]:
        lines.append(f"| {label} | {item(U[0],case)} | {item(U[1],case)} |")
    lines.extend(
        [
            "",
            f"The last two checks start on {s.loc[('repo65','capSample')].start} using histories with lagged shares available ({read('size_coverage').status.eq('ok').sum()} symbols had some share records). Comparisons use matched dates. Share counts are revision-prone, so the size test is descriptive. The SPY diagnostic charges both hedge directions. The original unit-beta scaling uses leverage, and the research factor cannot go to the desk under its gross exposure limit. [Removed positions](removed_positions.csv) · [share coverage](size_coverage.csv) · [records for every case](monthly.csv).",
            "",
            "## How much did today’s membership change the result?",
            "",
            f"The fixed lists underperformed the reconstructed comparisons. Fixed minus dated net CAGR was **{x.cagr_diff_pp:+.2f} pp per year** for the repo names and **{y.cagr_diff_pp:+.2f} pp** for the S&P. The paired complete-month 95% intervals were [{x.ci_low_pp:+.2f}, {x.ci_high_pp:+.2f}] and [{y.ci_low_pp:+.2f}, {y.ci_high_pp:+.2f}] pp. The repo comparison substitutes available S&P predecessors. The index reconstruction includes archived yfinance histories and priced {cov(a.end).fraction_priced:.1%} of recorded member-months. The original repo selection policy and some terminal losses are unknown. These are estimates conditional on the recovered names. [Complete analysis](MEMBERSHIP.md) · [all paired results](selection.csv).",
            "",
            "## Audit trail",
            "",
            f"[Independent checks](output_checks.csv) reconciled {len(checks)} cases and {checks.months.sum():,} monthly rows, including allocated fees, signed OLS slopes, drawdowns and the gate. The [bridge](bridge.csv) reproduces the preceding BAB run on its archived inputs and separates price revisions, financing, the volume filter and execution. [Frozen protocol](protocol.md) · [original copy](upstream.py) · [verdict](verdict.txt).",
            "",
            verdict,
        ]
    )
    save("README.md", lines)


def journal():
    path = D.parents[2] / "journal" / "research_log.md"
    root = "../research/aqr-betting-against-beta/replication"
    token = "## 2026-12-13 · Betting against beta · Run 2 replication"
    original = path.read_text()
    if token in original:
        assert original.split(token)[-1].strip().endswith(verdict)
        return
    x, y = matched("repo65", "seats"), matched("sp500", "datedArchives")
    lines = [
        token,
        "",
        f"Branch \u0060research/aqr-betting-against-beta-2026-12-13\u0060. [Research memo]({root}/README.md) · [original and paper audit]({root}/AUDIT.md) · [frozen tests]({root}/protocol.md). Kept the earlier embargo date. The repo 65 ran before today's S&P directory. All returns are after fees, slippage and financing. No orders.",
        "",
        f"From {a.start} to {a.end}, net CAGR was {a.cagr:.2%} and {b.cagr:.2%}, Sharpe {a.sharpe:.3f} and {b.sharpe:.3f}. Realized beta breached ±0.1 in {a.realized_fails}/{a.months} and {b.realized_fails}/{b.months} full months. [Results]({root}/summary.csv) · [monthly leg betas]({root}/monthly_legs.csv) · [unshrunk exposures]({root}/raw_exposures.csv).",
        "",
        f"Across both base books the worst month was {title_month(worst.month)} in {univ(worst.universe)}, {worst.net:.2%} net. Both sides lost. The shorts contributed {100*worst.short_net:+.3f} points, led by {', '.join(hold.symbol)}. [Monthly attribution]({root}/worst.csv) · [names]({root}/worst_holdings.csv).",
        "",
        f"After checking online membership records and archived yfinance histories, the measured fixed-minus-dated CAGR differences were {x.cagr_diff_pp:+.2f} and {y.cagr_diff_pp:+.2f} percentage points a year. These conditional estimates cannot recover an unrecorded stock rule or every missing delisting. [Intervals]({root}/selection.csv) · [data limitations]({root}/MEMBERSHIP.md) · [coverage]({root}/selection_coverage.csv).",
        "",
        f"All {proof['failed']} main checks failed their combined conditions. The [gate]({root}/gate.csv) kept the [locked period closed]({root}/holdout.json). [Output checks]({root}/output_checks.csv) · [replay of prior run]({root}/bridge.csv). The verdict uses the repo 65 pre-lock metrics.",
        "",
        verdict,
    ]
    with path.open("a") as f:
        f.write(("\n" if original.endswith("\n") else "\n\n") + "\n".join(lines) + "\n")


if __name__ == "__main__":
    import sys

    monthly()
    selection_text()
    note()
    if "--journal" in sys.argv:
        journal()
    print(verdict)
