"""Check price revisions across pre-lock snapshots on identical membership and end dates."""

import numpy as np
import pandas as pd
from archives import D, L, ARC
from archived_bars import CHECKS
from diagnostics import evaluate
from dated import lists, translated, snapshots, select, sample, dated_mask, ENDS
from inputs import STOP


def revision(a, b, name, pair):
    q = pd.concat([a, b], axis=1, sort=True).dropna()
    z = q.iloc[:, 0] - q.iloc[:, 1]
    return dict(
        symbol=name,
        pair=pair,
        days=len(z),
        correlation=q.iloc[:, 0].corr(q.iloc[:, 1]),
        median_abs_bp=z.abs().median() * 1e4,
        max_abs_bp=z.abs().max() * 1e4,
        largest=z.abs().idxmax().date(),
        days_above_bp=(z.abs() > 0.0001).sum(),
        post_2012_above_bp=(z.loc["2013":].abs() > 0.0001).sum(),
    )


def main():
    f = pd.read_pickle(L / "panel.pkl")
    raw = pd.read_pickle(L / "beta_base.pkl")
    assert raw.index.max() == f["returns"].index.max() < pd.Timestamp(STOP)
    cur = pd.read_csv(D / "roster.csv", index_col=0, parse_dates=["entry"])
    ref = translated(lists(f["formation"]), cur, True)
    archive = snapshots(f)
    pairs = []
    for name in sorted(CHECKS):
        for yr in [2020, 2021]:
            q = pd.read_csv(ARC / f"y{yr}/{name}.csv", index_col=0, parse_dates=True)["Adj Close"]
            pairs.append(
                revision(q.pct_change(fill_method=None), f["returns"][name], name, f"{yr} vs refreshed")
            )
    for year, name in sorted(archive):
        if year == 2020 and (2021, name) in archive:
            pairs.append(revision(archive[year, name][0], archive[2021, name][0], name, "2020 vs 2021"))
    pd.DataFrame(pairs).to_csv(D / "revisions.csv", index=False)
    stats = []
    monthly = []
    for terminal in ENDS:
        end = pd.Timestamp(terminal)
        saved = (
            pd.read_csv(D / "archive_monthly.csv")
            .query("endpoint==@terminal and case=='datedArchives'")
            .set_index("month")
        )
        ref_stats = (
            pd.read_csv(D / "archive_comparison.csv")
            .query("endpoint==@terminal and case=='datedArchives'")
            .iloc[0]
        )
        kept, table = select(f, ref, archive, end)
        swapped = kept.copy()
        for rec in table[table.status == "retained"].itertuples():
            ticker = rec.symbol
            other = 2021 if kept[ticker] == 2020 else 2020
            if (other, ticker) not in archive:
                continue
            obs = archive[other, ticker][1]
            last = pd.Timestamp(rec.need_through)
            if obs.index.min() <= pd.Timestamp(rec.last_signal) and last in obs.index and obs.at[last]:
                swapped[ticker] = other
        changed = sorted(s for s in kept if kept[s] != swapped[s])
        z, beta = sample(f, raw, archive, swapped, end)
        mask = dated_mask(z, ref)
        score, m, _, w = evaluate(z, "sp500", beta, mask, "opposite vintage")
        assert m.deferred.sum() == saved.deferred.sum()
        monthly.append(m.reset_index().assign(endpoint=end.date()))
        stats.append(
            dict(
                end=end.date(),
                switched=len(changed),
                weighted=w[changed].ne(0).any().sum(),
                primary_cagr=ref_stats.cagr,
                alternate_cagr=score["cagr"],
                change_bp=(score["cagr"] - ref_stats.cagr) * 10000,
                sharpe=score["sharpe"],
                max_month_difference_bp=(m.net - saved.net).abs().max() * 1e4,
                substitutions=" ".join(changed),
            )
        )
    pd.concat(monthly, ignore_index=True).to_csv(D / "vintage_monthly.csv", index=False)
    output = pd.DataFrame(stats)
    output.to_csv(D / "vintage_effects.csv", index=False)
    print(output.drop(columns="substitutions").to_string(index=False))


if __name__ == "__main__":
    main()
