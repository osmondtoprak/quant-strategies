"""Pair controls at identical costs and dates. Compute sampling uncertainty conditional on recovered data."""

from pathlib import Path
import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent
SEED = 20261213
DRAWS = 10_000
LENGTH = 12


def bootstrap(x):
    # Each draw uses the same start months in every column. Circular wrap preserves terminal months.
    n = len(x)
    starts = np.random.default_rng(SEED).integers(n, size=(DRAWS, (n + LENGTH - 1) // LENGTH))
    picks = ((starts[:, :, None] + np.arange(LENGTH)) % n).reshape(DRAWS, -1)[:, :n]
    g = np.log1p(x.to_numpy())
    annual = np.expm1(12 * g.mean(0))
    draw = np.column_stack([np.expm1(12 * v[picks].mean(axis=1)) for v in g.T])
    return annual, draw


def compare(s, m, kind):
    results = []
    for (u, end), t in s.groupby(["universe", "end"], sort=False):
        a = m[(m.universe == u) & (m.endpoint == end) & m.complete]
        t = t.set_index("case")
        observed = a.pivot(index="month", columns="case", values="net")[t.index]
        assert not observed.isna().any().any() and (observed > -1).all().all()
        assert (t.months == len(observed)).all()
        annual, sims = bootstrap(observed)
        pairs = [("base", k) for k in t.index if k != "base"]
        if kind == "reference" and u == "sp500":
            pairs += [
                ("datedCurrent", "datedAvailable"),
                ("datedAvailable", "datedArchives"),
                ("directOnly", "datedArchives"),
            ]
        if kind == "primary" and u == "sp500":
            pairs += [("spells", "history")]
        for first, second in pairs:
            i, j = observed.columns.get_indexer([first, second])
            diff = sims[:, i] - sims[:, j]
            lo, hi = np.quantile(diff, [0.025, 0.975])
            a1, a2 = t.loc[first], t.loc[second]
            results.append(
                dict(
                    sample=kind,
                    universe=u,
                    end=end,
                    left=first,
                    right=second,
                    left_cagr=a1.cagr,
                    right_cagr=a2.cagr,
                    cagr_diff_pp=(a1.cagr - a2.cagr) * 100,
                    left_sharpe=a1.sharpe,
                    right_sharpe=a2.sharpe,
                    sharpe_diff=a1.sharpe - a2.sharpe,
                    complete_months=len(observed),
                    complete_diff_pp=(annual[i] - annual[j]) * 100,
                    ci_low_pp=lo * 100,
                    ci_high_pp=hi * 100,
                    draws=DRAWS,
                    block_months=LENGTH,
                    seed=SEED,
                )
            )
    return pd.DataFrame(results)


def main():
    keys = ["base", "admission", "spells", "history"]
    s = pd.read_csv(D / "summary.csv").query("case in @keys")
    m = pd.read_csv(D / "monthly.csv").query("case in @keys").assign(endpoint=s.end.iloc[0])
    a = compare(s, m, "primary")
    r = compare(
        pd.read_csv(D / "archive_comparison.csv"), pd.read_csv(D / "archive_monthly.csv"), "reference"
    )
    out = pd.concat([a, r], ignore_index=True)
    out.to_csv(D / "selection.csv", index=False)
    cond = (out.left == "base") & (out.end == s.end.iloc[0])
    print(
        out.loc[
            cond,
            [
                "universe",
                "right",
                "cagr_diff_pp",
                "sharpe_diff",
                "complete_diff_pp",
                "ci_low_pp",
                "ci_high_pp",
            ],
        ]
        .round(4)
        .to_string(index=False)
    )
    mc = pd.read_csv(D / "membership_coverage.csv")
    q = mc.groupby(["universe", "endpoint", "case"], sort=False).agg(
        n=("priced", "size"),
        min_matched=("matched", "min"),
        max_matched=("matched", "max"),
        mean_size=("reference_size", "mean"),
        min_priced=("priced", "min"),
        max_priced=("priced", "max"),
        mean_priced=("priced", "mean"),
        min_eligible=("eligible", "min"),
        max_eligible=("eligible", "max"),
        mean_eligible=("eligible", "mean"),
        mean_added=("added", "mean"),
        absent_months=("unpriced_or_excluded", "mean"),
    )
    q["fraction_priced"] = q.mean_priced / q.mean_size
    q.to_csv(D / "selection_coverage.csv")


if __name__ == "__main__":
    main()
