"""Explain the observed list gap with paired membership-only counterfactuals. No strategy selection."""

from itertools import combinations, permutations
import numpy as np
import pandas as pd
from inputs import D, L, STOP
from dated import lists, translated, snapshots, select, sample, dated_mask
from formation import plan
from ledger import run, metrics, months


def evaluate(f, u, b, mask, label):
    z = dict(f, membership={u: {"base": mask}})
    w, beta, t, _, share = plan(z, u, "base", b)
    d, a, pending = run(z, w, beta, b, share, record=True)
    m = months(d, t, a)
    stat = metrics(d, m)
    return dict(universe=u, diagnostic=label, **stat), m, a, w


def seats(f, b):
    slots = pd.read_csv(D / "repo_slots.csv", parse_dates=["since"]).set_index("slot")
    symbols = tuple(sorted(slots.index))
    source = f["membership"]["repo65"]
    base = source["base"]
    history = source["history"]
    results = {}
    months_out = []
    for size in range(len(symbols) + 1):
        for group in combinations(symbols, size):
            mask = base.copy()
            for s in group:
                row = slots.loc[s]
                mask.loc[mask.index < row.since, s] = False
                if row.available:
                    mask.loc[mask.index < row.since, row.predecessor] = True
            if len(group) == len(symbols):
                assert mask.equals(history)
            label = "+".join(group) if group else "fixed"
            scores, m, _, w = evaluate(f, "repo65", b, mask, label)
            results[frozenset(group)] = scores
            months_out.append(m.reset_index().assign(diagnostic=label))
    records = []
    for seq in permutations(symbols):
        for j, s in enumerate(seq):
            prev = results[frozenset(seq[:j])]
            curr = results[frozenset(seq[: j + 1])]
            records.append(
                dict(
                    order="+".join(seq),
                    slot=s,
                    pp=(prev["cagr"] - curr["cagr"]) * 100,
                    sharpe=prev["sharpe"] - curr["sharpe"],
                )
            )
    out = pd.DataFrame(records)
    out.to_csv(D / "slot_orders.csv", index=False)
    decomp = out.groupby("slot").agg(
        orders=("order", "size"),
        contribution_pp=("pp", "mean"),
        min_marginal_pp=("pp", "min"),
        max_marginal_pp=("pp", "max"),
        contribution_sharpe=("sharpe", "mean"),
    )
    decomp = slots.join(decomp)
    fixed = results[frozenset()]
    prior = results[frozenset(symbols)]
    expected = pd.read_csv(D / "summary.csv").query("universe=='repo65'").set_index("case")
    assert np.isclose(fixed["cagr"], expected.loc["base", "cagr"], rtol=0, atol=1e-12)
    assert np.isclose(prior["cagr"], expected.loc["history", "cagr"], rtol=0, atol=1e-12)
    assert abs(decomp.contribution_pp.sum() - (fixed["cagr"] - prior["cagr"]) * 100) < 1e-10
    assert abs(decomp.contribution_sharpe.sum() - (fixed["sharpe"] - prior["sharpe"])) < 1e-10
    decomp.to_csv(D / "slot_effects.csv")
    pd.DataFrame(results.values()).to_csv(D / "slot_combinations.csv", index=False)
    print(decomp.to_string(float_format=lambda x: f"{x:.4f}"))
    alt = results[frozenset(slots.index[slots.available])]
    return months_out, [
        dict(
            universe="repo65",
            left="fixed",
            right="resolved predecessors only",
            left_cagr=fixed["cagr"],
            right_cagr=alt["cagr"],
            difference_pp=(fixed["cagr"] - alt["cagr"]) * 100,
        )
    ]


def omissions(f, b):
    cur = pd.read_csv(D / "roster.csv", index_col=0, parse_dates=["entry"])
    ref = translated(lists(f["formation"]), cur, True)
    archive = snapshots(f)
    end = f["returns"].index.max()
    chosen, _ = select(f, ref, archive, end)
    z, beta = sample(f, b, archive, chosen, end)
    all_names = dated_mask(z, ref)
    nobank = all_names.copy()
    nobank["FRCB"] = False
    four = all_names.copy()
    four[pd.read_csv(D / "repo_slots.csv").slot.tolist()] = True
    dated, monthly, a, w = evaluate(z, "sp500", beta, all_names, "datedArchives")
    saved = pd.read_csv(D / "archive_monthly.csv")
    exact = saved[(saved.endpoint == str(end.date())) & (saved.case == "datedArchives")].set_index(
        "month"
    )
    np.testing.assert_allclose(exact.net, monthly.net, atol=1e-12, rtol=0)
    other = []
    stats = []
    for label, mask in [("without FRCB", nobank), ("four always admitted", four)]:
        s, m, _, _ = evaluate(z, "sp500", beta, mask, label)
        stats.append(
            dict(
                universe="sp500",
                left="datedArchives",
                right=label,
                left_cagr=dated["cagr"],
                right_cagr=s["cagr"],
                difference_pp=(dated["cagr"] - s["cagr"]) * 100,
            )
        )
        other.append(m.reset_index().assign(diagnostic=label))
        if label == "without FRCB":
            check = pd.DataFrame(
                dict(
                    including=monthly.net,
                    excluding=m.net,
                    net_difference=monthly.net - m.net,
                    FRCB_net_contribution=a.FRCB,
                    target=w.FRCB.values,
                    signals=monthly.signal,
                    deferred=monthly.deferred,
                )
            )
            check.to_csv(D / "bank_exit.csv")
    return other, stats


if __name__ == "__main__":
    f = pd.read_pickle(L / "panel.pkl")
    b = pd.read_pickle(L / "beta_base.pkl")
    assert f["returns"].index.max() == b.index.max() < pd.Timestamp(STOP)
    m, s = seats(f, b)
    extra, t = omissions(f, b)
    pd.concat(m + extra, ignore_index=True).to_csv(D / "diagnostic_monthly.csv", index=False)
    scores = pd.DataFrame(s + t)
    scores.to_csv(D / "omissions.csv", index=False)
    print(scores.round(6).to_string(index=False))
