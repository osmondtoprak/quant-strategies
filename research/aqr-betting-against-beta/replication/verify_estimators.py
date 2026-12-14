"""Independent NumPy windows, original function checks and adjusted-share reconciliation."""

import ast
import numpy as np
import pandas as pd
from inputs import D, L, digest, path, STOP
from panel import WINDOWS


def original_functions():
    src = (D / "upstream.py").read_text()
    tree = ast.parse(src)
    # Run only the copied computational functions. The upstream CLI has no end-date bound.
    sub = ast.Module(
        body=[
            n
            for n in tree.body
            if isinstance(n, ast.FunctionDef) and n.name in {"betas", "bab_weights"}
        ],
        type_ignores=[],
    )
    env = {"np": np, "pd": pd}
    exec(compile(sub, "archived-functions", "exec"), env)
    return env["betas"], env["bab_weights"]


def equal(a, b, tol=1e-10):
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    np.testing.assert_allclose(a, b, atol=tol, rtol=0, equal_nan=True)
    return np.nanmax(np.abs(a - b), initial=0.0)


def direct(stock, market, spec, at):
    """Centered dot products restricted to jointly observed days, no rolling pandas calls."""
    n, nmin, l, lmin = spec
    x = stock[at + 1 - n : at + 1]
    count = np.isfinite(x).sum(0)
    xc = x - np.nansum(x, axis=0) / np.maximum(1, count)
    sx = np.sqrt(np.nansum(xc * xc, axis=0) / np.maximum(count - 1, 1))
    sm = np.std(market[at + 1 - n : at + 1], ddof=1)
    block = stock[at - 1 - l : at + 1]
    tri = block[:-2] + block[1:-1] + block[2:]
    z = market[at - 1 - l : at + 1]
    tm = z[:-2] + z[1:-1] + z[2:]
    good = np.isfinite(tri)
    nt = good.sum(0)
    a = np.where(good, tri - np.nansum(tri, axis=0) / np.maximum(nt, 1), 0.0)
    m = np.where(good, tm[:, None], 0.0)
    c = np.where(good, tm[:, None] - m.sum(0) / np.maximum(nt, 1), 0.0)
    dot = lambda a, b: np.einsum("ij,ij->j", a, b)
    den = np.sqrt(dot(a, a) * dot(c, c))
    keep = (count >= nmin) & (nt >= lmin) & (den > 0) & (sx > 0)
    return np.divide(dot(a, c) * sx, den * sm, where=keep, out=np.full(len(count), np.nan))


def validate_windows(f):
    m = np.log1p((f["market"] - f["rf"]).to_numpy())
    stock = np.log1p(f["returns"].sub(f["rf"], axis=0)).to_numpy()
    good = f["live"].to_numpy()
    stock = np.where(good & np.roll(good, 1, axis=0), stock, np.nan)
    rows = []
    for key, spec in WINDOWS.items():
        q = pd.read_pickle(L / f"beta_{key}.pkl")
        assert q.index.max() < pd.Timestamp(STOP)
        maximum = 0.0
        n = 0
        for t in f["formation"]:
            idx = f["returns"].index.get_loc(t)
            check = direct(stock, m, spec, idx)
            maximum = max(maximum, equal(check, q.loc[t], 2e-9))
            n += np.isfinite(check).sum()
        rows.append(
            dict(
                case=key,
                dates=len(f["formation"]),
                checked=n,
                missing=len(f["formation"]) * len(stock[0]) - n,
                max_error=maximum,
            )
        )
        print("Direct estimates", rows[-1], flush=True)
    pd.DataFrame(rows).to_csv(D / "beta_validation.csv", index=False)


def verify_ledger(f, u):
    w = pd.read_pickle(L / f"{u}_base_w.pkl")
    active = w.columns[w.ne(0).any()]
    # Independent input path, using adjusted units and marked dollar balances.
    px = pd.DataFrame(
        {s: pd.read_csv(path(s), parse_dates=[0], index_col=0)["Adj Close"] for s in active},
        index=f["returns"].index,
    )
    controls = pd.read_csv(D / f"{u}_daily.csv", index_col=0, parse_dates=True)
    when = {day: t for t, day in enumerate(f["fills"])}
    holdings = np.zeros(len(active))
    balance = 1.0
    largest = np.zeros(4)
    transactions = 0
    expected = controls[["closing", "charge", "gross", "cash_weight"]].to_numpy()
    performance = []
    for idx, t in enumerate(controls.index):
        price = px.loc[t].to_numpy()
        marked = holdings * np.where(np.isfinite(price), price, 0)
        assert np.isfinite(price[holdings != 0]).all()
        balance *= 1 + f["rf"].at[t]
        wealth = balance + marked.sum()
        if t in when:
            goal = w.loc[f["formation"][when[t]], active].to_numpy()
            todo = (goal != 0) | (holdings != 0)
        if t == controls.index[-1]:
            goal = np.zeros(len(active))
            todo = holdings != 0
        trade = todo & f["live"].loc[t, active].to_numpy()
        charge = 0.0
        if trade.any():
            # Solve equity = wealth − fee by bracketing, independent of the main fixed point.
            lo, hi = 0.0, wealth
            for _ in range(55):
                total = (lo + hi) / 2
                dollars = total * goal[trade] - marked[trade]
                charge = np.abs(dollars).sum() / 1000
                if total + charge > wealth:
                    hi = total
                else:
                    lo = total
            balance -= dollars.sum() + charge
            holdings[trade] += dollars / price[trade]
            holdings[trade & (goal == 0)] = 0.0
            marked[trade] = holdings[trade] * price[trade]
            transactions += np.count_nonzero(dollars)
            todo[trade] = False
        nav = balance + marked.sum()
        performance.append(
            [
                nav,
                charge / (performance[-1][0] if performance else 1),
                np.abs(marked).sum() / nav,
                balance / nav,
            ]
        )
    assert not holdings.any()
    largest = np.max(np.abs(np.array(performance) - expected), axis=0)
    assert np.max(largest) < 1e-10, largest
    return dict(
        universe=u,
        days=len(expected),
        transactions=transactions,
        max_nav_error=largest[0],
        max_fee_error=largest[1],
        max_gross_error=largest[2],
        max_cash_weight_error=largest[3],
    )


def audit_upstream(f):
    betas, rank_weights = original_functions()
    cur = pd.read_csv(D / "roster.csv", index_col=0)
    x = f["returns"][cur.index]
    market = pd.read_csv(path("SPY"), index_col=0, parse_dates=True)["Adj Close"]
    p = pd.DataFrame(
        {
            s: pd.read_csv(path(s), index_col=0, parse_dates=True)["Adj Close"]
            for s in cur.index
            if path(s).exists()
        },
        index=market.index,
    ).reindex(columns=cur.index)
    raw = betas(p, market).loc[f["formation"]]
    # Verify the upstream function against a direct total-log reference, then assess the
    # difference from the paper variant on pairwise-eligible observations.
    direct_total = np.log1p(x.to_numpy())
    m = np.log1p(f["market"].to_numpy())
    ref = pd.DataFrame(
        [
            0.6 * direct(direct_total, m, WINDOWS["base"], x.index.get_loc(t)) + 0.4
            for t in f["formation"]
        ],
        index=f["formation"],
        columns=x.columns,
    )
    equal(ref, raw, 2e-8)
    output = []
    for u in ("repo65", "sp500"):
        targets = pd.read_csv(D / f"{u}_targets.csv.gz", parse_dates=["formation"])
        for t, g in targets.groupby("formation"):
            g = g.set_index("symbol")
            w, low, high = rank_weights(g.shrunk)
            err = equal(w, g.weight, 1e-11)
            signed = g.weight * g.shrunk
            equal([signed[g.weight > 0].sum(), signed[g.weight < 0].sum()], [1, -1])
            compare = pd.concat(
                [g.shrunk.rename("research"), raw.loc[t, g.index].rename("original")], axis=1
            ).dropna()
            delta = (compare.research - compare.original).abs()
            a = raw.loc[t, g.index]
            original_error = equal(a, ref.loc[t, g.index], 2e-8)
            output.append(
                dict(
                    universe=u,
                    formation=t.date(),
                    n=len(g),
                    raw_low=low,
                    raw_high=high,
                    max_weight_error=err,
                    max_original_beta_error=original_error,
                    matched=len(compare),
                    mean_abs_beta_change=delta.mean(),
                    max_abs_beta_change=delta.max(),
                )
            )
    pd.DataFrame(output).to_csv(D / "upstream_check.csv", index=False)
    print("Upstream functions compared across", len(output), "portfolios", flush=True)


if __name__ == "__main__":
    panel = pd.read_pickle(L / "panel.pkl")
    validate_windows(panel)
    audit_upstream(panel)
    checks = pd.DataFrame([verify_ledger(panel, u) for u in ["repo65", "sp500"]])
    checks.to_csv(D / "ledger_validation.csv", index=False)
    print(checks.to_string(index=False))
