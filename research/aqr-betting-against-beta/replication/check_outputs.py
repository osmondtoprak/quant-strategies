"""Self-contained checks on published artifacts. No local input cache, networks or trading APIs."""

from pathlib import Path
from hashlib import sha256
import json
import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent
TOL = 5e-10


def eq(a, b, tol=TOL):
    x, y = np.asarray(a, float), np.asarray(b, float)
    np.testing.assert_allclose(x, y, rtol=0, atol=tol)
    return np.max(abs(x - y), initial=0.0)


def stats(a, m, d):
    period = d.index.strftime("%Y-%m")
    assert d.index.is_unique and d.index.is_monotonic_increasing
    assert d.index[0] == pd.Timestamp(a.start) and d.index[-1] == pd.Timestamp(a.end) < pd.Timestamp(
        "2024-12-12"
    )
    assert len(d) == a.sessions and m.index.is_unique
    assert (d.rebalance == ~period.duplicated()).all()
    assert (d.rebalance[d.rebalance].index == pd.to_datetime(m["fill"])).all()
    assert (
        pd.to_datetime(m.signal).dt.to_period("M") + 1 == pd.to_datetime(m["fill"]).dt.to_period("M")
    ).all()
    assert ((m.index != "2024-12") == m.complete).all()
    assert (d.turnover >= 0).all() and d.turnover.iloc[0] > 0 and d.turnover.iloc[-1] > 0
    eq(d.closing.iloc[:-1], d.opening.iloc[1:])
    eq(d.opening.iloc[0], 1.0)
    eq(d.gross.iloc[-1], 0.0)
    eq(d.cash_weight.iloc[-1], 1.0)
    eq(d.closing / d.opening - 1 - d.rf, d.active)
    eq(d.long_net + d.short_net + d.hedge_net, d.active)
    eq(d.frozen_long + d.frozen_short + d.hedge_weight, d.drift_after)
    fee_error = eq(d.charge, (d.closing / d.opening + d.charge) * (a.bps * 1e-4) * d.turnover)
    assert a.bps == (20 if a.case == "doubleCost" else 10)
    groups = d.groupby(period)
    cash = (1 + d.rf).groupby(period).prod()
    net = groups.closing.last() / groups.opening.first() - cash
    month_error = eq(net, m.net)
    eq((1 + d.net).groupby(period).prod() - 1, net)
    eq(groups.frozen_long.first(), m.filled_long)
    eq(groups.frozen_short.first(), m.filled_short)
    eq(m.filled_long + m.filled_short, m.filled_net)
    eq(m.long_net + m.short_net + m.hedge_net, m.net)
    eq(m.turnover, groups.turnover.sum())
    eq(m.deferred, groups.blocked.sum())
    for fld, ref in [("drift", "peak_drift"), ("updated", "peak_updated")]:
        peak = d[[fld + "_before", fld + "_after"]].abs().max(axis=1).groupby(period).max()
        eq(m[ref], peak)
    eq(m.target_long + m.target_short, m.target_net)
    if a.case != "desk":
        eq(m.target_long, 1.0)
        eq(m.target_short, -1.0)
        eq(m.low_beta * m.long_gross, 1.0)
        eq(m.high_beta * m.short_gross, 1.0)
    if a.case == "sectorDollar":
        eq(m.max_sector_dollars, 0.0)
    if a.case == "sectorBeta":
        eq(m.max_sector_beta, 0.0)
    beta_error = 0.0
    leg_error = 0.0
    for label, g in groups:
        v = m.loc[label]
        y = g[["long_net", "short_net", "hedge_net", "active"]].values
        x = np.column_stack([np.ones(len(g)), g.spy_excess])
        b = np.linalg.lstsq(x, y, rcond=None)[0][1]
        beta_error = max(
            beta_error, eq(b, v[["realized_long", "realized_short", "realized_hedge", "realized_net"]])
        )
        # Alternative summation by recursively carrying yesterday's contributions.
        parts = np.zeros(4)
        for z in g[["rf", "opening", "long_net", "short_net", "hedge_net", "charge"]].itertuples(
            index=False
        ):
            parts = parts * (1 + z.rf) + np.array(z[2:]) * z.opening
        leg_error = max(
            leg_error,
            eq(parts / g.opening.iloc[0], v[["long_net", "short_net", "hedge_net", "cost_included"]]),
        )
    complete = m[m.complete]
    assert a.months == len(complete)
    for key, field in [
        ("target", "target_net"),
        ("fill", "filled_net"),
        ("drift", "peak_drift"),
        ("updated", "peak_updated"),
        ("realized", "realized_net"),
    ]:
        table = complete if key == "realized" else m
        val = table[field].abs()
        eq(val.max(), getattr(a, "max_" + key))
        assert ((val > 0.1) == table[key + "_breach"]).all()
        assert int((val > 0.1).sum()) == getattr(a, key + "_fails")
    r = d.net.values
    wealth = np.cumprod(np.r_[1.0, 1 + r])
    years = (d.index[-1] - d.index[0]).days / 365.2425
    t = complete.net.values
    expected = [
        wealth[-1] - 1,
        np.expm1(np.log(wealth[-1]) / years),
        r.std(ddof=1) * np.sqrt(252),
        r.mean() * np.sqrt(252) / r.std(ddof=1),
        (wealth / np.maximum.accumulate(wealth) - 1).min(),
        t.mean() * np.sqrt(len(t)) / t.std(ddof=1),
        t.min(),
    ]
    risk_error = eq(expected, [a.net, a.cagr, a.vol, a.sharpe, a.dd, a.t, a.loss])
    assert a.worst == complete.net.idxmin()
    return dict(
        universe=a.universe,
        case=a.case,
        sessions=len(d),
        months=len(m),
        max_cost_error=fee_error,
        max_leg_error=leg_error,
        max_month_error=month_error,
        max_beta_error=beta_error,
        max_stat_error=risk_error,
    )


def weights_check(u, m):
    x = pd.read_csv(D / (u + "_targets.csv.gz"))
    trim = pd.read_csv(D / "removed_positions.csv").query("universe==@u and case=='drop5'")
    assert not x.duplicated(["formation", "symbol"]).any()
    eq(x.raw * 0.6 + 0.4, x.shrunk)
    for date, g in x.groupby("formation"):
        row = m[m.signal == date].iloc[0]
        assert len(g) == row.eligible
        rank = g.shrunk.rank()
        eq(rank, g["rank"])
        centered = rank.mean() - rank
        low = centered.clip(lower=0)
        high = (-centered).clip(lower=0)
        target = low / (low @ g.shrunk) - high / (high @ g.shrunk)
        eq(target, g.weight)
        eq(g.weight * g.shrunk, g.exposure)
        eq(g.exposure.sum(), 0.0)
        rows = trim[trim.signal == date]
        assert len(rows) == 10
        for side, leg in [("long", target), ("short", -target)]:
            idx = leg.nlargest(5).index
            assert set(rows.loc[rows.side == side, "symbol"]) == set(g.loc[idx, "symbol"])
        eq(rows.absolute_weight, rows.symbol.map(g.set_index("symbol").weight.abs()))
    a = pd.read_csv(D / (u + "_attribution.csv"), index_col=0)
    assert set(a.index) == set(m.index)
    eq(a.sum(axis=1), m.net)
    return x, a


def extremes(u, d, m):
    out = []
    for name in ["drift", "updated", "realized"]:
        if name == "realized":
            values = m.loc[m.complete, "realized_net"]
        else:
            pair = d[[name + "_before", name + "_after"]].to_numpy()
            values = pd.Series(pair[np.arange(len(d)), np.abs(pair).argmax(axis=1)], index=d.index)
        fail = values[values.abs() > 0.1]
        top = values.abs().idxmax()
        out.append(
            dict(
                universe=u,
                method=name,
                unit="month" if name == "realized" else "session",
                evaluated=len(values),
                breaches=len(fail),
                first=fail.index[0] if len(fail) else None,
                first_beta=fail.iloc[0] if len(fail) else None,
                largest=top,
                largest_beta=values[top],
            )
        )
    return out


def verify():
    h = json.loads((D / "holdout.json").read_text())
    for key, name in [
        ("protocol", "protocol.md"),
        ("summary", "summary.csv"),
        ("monthly", "monthly.csv"),
    ]:
        assert sha256((D / name).read_bytes()).hexdigest() == h[key + "_sha256"]
    assert h["locked_data_accessed"] is False and h["permitted"] is False
    summary = pd.read_csv(D / "summary.csv")
    assert not summary.duplicated(["universe", "case"]).any()
    monthly = pd.read_csv(D / "monthly.csv").set_index("month")
    assert set(zip(summary.universe, summary.case)) == set(zip(monthly.universe, monthly.case))
    gate = pd.read_csv(D / "gate.csv")
    assert len(gate) == h["tests"] and (~gate.passed).sum() == h["failed"]
    errors = []
    violations = []
    holdings = {}
    for u in ["repo65", "sp500"]:
        pnl = pd.read_csv(D / (u + "_all_daily.csv.gz"), parse_dates=["date"]).set_index("date")
        group = summary[summary.universe == u].set_index("case", drop=False)
        for a in group.itertuples(index=False):
            m = monthly[(monthly.universe == u) & (monthly.case == a.case)]
            d = pnl[pnl.case == a.case]
            errors.append(stats(a, m, d))
            if a.case == "base":
                pd.testing.assert_frame_equal(
                    pd.read_csv(D / (u + "_monthly.csv"), index_col=0),
                    m.drop(columns=["universe", "case", "bps"]),
                    check_dtype=False,
                    atol=TOL,
                    rtol=0,
                )
                pd.testing.assert_frame_equal(
                    pd.read_csv(D / (u + "_daily.csv"), index_col=0, parse_dates=True),
                    d.drop(columns=["case"]),
                    check_dtype=False,
                    atol=TOL,
                    rtol=0,
                )
                holdings[u] = weights_check(u, m)
                violations += extremes(u, d, m)
        needed = {
            "base",
            "half",
            "double",
            "shrink50",
            "shrink80",
            "sectorBeta",
            "sectorDollar",
            "doubleCost",
            "drop5",
        }
        assert set(gate.loc[gate.universe == u, "case"]) == needed
        for t in gate[gate.universe == u].itertuples():
            a = group.loc[t.case]
            tests = [
                a.net > 0,
                max(a.max_target, a.max_fill, a.max_updated, a.max_realized, a.max_drift) <= 0.1,
            ]
            if t.case == "base":
                tests.append(a.t > 2)
            if t.case in {"half", "double", "shrink50", "shrink80"}:
                tests.append(a.sharpe >= group.loc["base", "sharpe"] / 2)
            assert bool(t.passed) == all(tests)
    pd.DataFrame(errors).to_csv(D / "output_checks.csv", index=False)
    pd.DataFrame(violations).to_csv(D / "breaches.csv", index=False)
    base = monthly[(monthly.case == "base") & monthly.complete].reset_index()
    worst = base.nsmallest(1, "net")
    worst.to_csv(D / "worst.csv", index=False)
    v = worst.iloc[0]
    names, attr = holdings[v.universe]
    b = names[names.formation == v.signal].set_index("symbol").weight
    prev = (
        names[names.formation == names.formation[names.formation < v.signal].max()]
        .set_index("symbol")
        .weight
    )
    detail = pd.DataFrame(
        {"entering_weight_target": prev, "new_weight_target": b, "net_contribution": attr.loc[v.month]}
    )
    detail.index.name = "symbol"
    eq(detail.net_contribution.sum(), v.net)
    detail.sort_values("net_contribution").to_csv(D / "worst_holdings.csv")
    clean = monthly[monthly.case == "base"][
        [
            "universe",
            "signal",
            "fill",
            "complete",
            "eligible",
            "long_net",
            "short_net",
            "cost_included",
            "net",
            "low_beta",
            "high_beta",
            "target_long",
            "target_short",
            "filled_long",
            "filled_short",
            "filled_net",
            "peak_drift",
            "peak_updated",
            "realized_long",
            "realized_short",
            "realized_net",
            "realized_breach",
        ]
    ]
    clean.to_csv(D / "monthly_legs.csv")
    print(
        "Validated",
        len(errors),
        "studies",
        len(monthly),
        "monthly rows",
        sum(a["sessions"] for a in errors),
        "sessions",
    )


if __name__ == "__main__":
    verify()
