"""Pre-lock grid, matched crisis months and frozen pass criteria. No holdout reader."""

import json
import numpy as np
import pandas as pd
from time import monotonic
from data import D, L, STOP, LAST, digest
from account import Case, context, simulate, episodes

STRESS = ("2007-08", "2020-03")
NEAREST = ((60, 1.0), (60, 1.5), (120, 1.25), (120, 1.0))


def grid():
    for model in ("ETF", "PCA"):
        for win in (60, 120):
            for band in (1.25, 1.0, 1.5):
                for bps in (10, 20):
                    yield Case(model, win, band, bps)
    for model in ("ETF", "PCA"):
        for bps in (10, 20):
            yield Case(model, bps=bps, style="reset")
        yield Case(model, lag=0)
    for bps in (10, 20):
        yield Case("P55", bps=bps)
        yield Case("Basket", bps=bps, style="reset")


def compress(df, name, index=False):
    df.to_csv(
        D / (name + ".csv.gz"),
        index=index,
        compression={"method": "gzip", "compresslevel": 5, "mtime": 0},
    )


def group(day, events):
    by = day.index.strftime("%Y-%m")
    exits = events.groupby(events.close.dt.strftime("%Y-%m"))
    w = (1 + day.net).groupby(by).cumprod()
    dd = w / w.groupby(by).cummax().clip(lower=1) - 1
    month = pd.DataFrame(
        dict(
            net=w.groupby(by).last() - 1,
            dd=dd.groupby(by).min(),
            sessions=day.groupby(by).size(),
            stock_turn=day.stock_turn.groupby(by).sum(),
            hedge_turn=day.hedge_turn.groupby(by).sum(),
            charges=(day.fees + day.slippage).groupby(by).sum(),
            opened=day.entries.groupby(by).sum(),
            closed=day.exits.groupby(by).sum(),
            hold_exits=exits.days.mean(),
        )
    )
    month["turnover"] = month.stock_turn + month.hedge_turn
    month["complete"] = month.index != LAST[:7]
    month.index.name = "month"
    assert month.closed.sum() == len(events) == month.opened.sum()
    assert month.net.notna().all() and len(month) == month.complete.sum() + 1
    return month


def report(case, d, h, m):
    complete = m[m.complete].net
    net = d.net
    nav = (1 + net).cumprod()
    high = nav.cummax().clip(lower=1)
    dd = nav / high - 1.0
    bottom = dd.idxmin()
    peak = nav.loc[:bottom].idxmax() if high[bottom] > 1 else d.index[0]
    ann = 252.0
    yr = (d.index[-1] - d.index[0]).days / 365.2425
    assert (d.hedge_turn > 0).any() and (d.stock_turn > 0).any()
    return dict(
        case=case.name,
        model=case.model,
        window=case.win,
        entry=case.band,
        bps=case.bps,
        stock_sizing=case.style,
        lag=case.lag,
        grid=case.grid,
        baseline=case.base,
        start=d.index[0].date(),
        end=d.index[-1].date(),
        sessions=len(d),
        months=len(complete),
        net=nav.iloc[-1] - 1,
        cagr=nav.iloc[-1] ** (1 / yr) - 1,
        vol=net.std() * np.sqrt(ann),
        sharpe=net.mean() / net.std() * np.sqrt(ann),
        dd=dd.min(),
        peak=peak.date(),
        trough=bottom.date(),
        t=complete.mean() / complete.sem(),
        mean_days=h.days.mean(),
        median_days=h.days.median(),
        trades=len(h),
        invalid_exits=h.reason.eq("invalid").sum(),
        terminal_exits=h.reason.eq("terminal").sum(),
        turnover=(d.stock_turn + d.hedge_turn).mean() * ann,
        stock_turn=d.stock_turn.mean() * ann,
        hedge_turn=d.hedge_turn.mean() * ann,
        annual_charge=(d.fees + d.slippage).mean() * ann,
        crossed=d.internal_cross.mean() * ann,
        peak_gross=d.gross.max(),
        cap_days=(d.scale < 1 - 1e-11).sum(),
        mean_gross=d.gross.mean(),
        worst_day=net.min(),
        over_daily_limit=net.lt(-0.02).sum(),
        worst_month=complete.idxmin(),
        worst_month_net=complete.min(),
    )


def gate(summary):
    table = []
    base = summary[summary.baseline].set_index("model")
    assert len(base) == 2 and summary.grid.sum() == 24
    for case in summary[summary.grid].itertuples():
        target = base.loc[case.model]
        near = case.bps == 10 and (case.window, case.entry) in NEAREST
        checks = dict(
            positive_compounding=bool(case.net > 0),
            t_above_two=bool(case.t > 2) if case.baseline else None,
            retains_half=bool(case.sharpe >= target.sharpe * 0.5) if near else None,
        )
        passed = all(val for val in checks.values() if val is not None)
        table.append(
            dict(
                case=case.case,
                model=case.model,
                neighbor=near,
                threshold=target.sharpe * 0.5 if near else None,
                **checks,
                passed=passed,
            )
        )
    gates = pd.DataFrame(table)
    assert (gates.groupby("model").neighbor.sum() == len(NEAREST)).all()
    gates.to_csv(D / "gate.csv", index=False)
    outcome = dict(
        permitted=bool(gates.passed.all()),
        locked_accessed=False,
        latest_market_input=summary.end.max().isoformat(),
        cutoff_exclusive=STOP,
        grid_cases=len(gates),
        failed=int((~gates.passed).sum()),
        loss_count=int((summary.loc[summary.grid, "net"] < 0).sum()),
        leader=base.sharpe.idxmax(),
        sha256={
            name: digest(D / name)
            for name in (
                "protocol.md",
                "inputs.csv",
                "summary.csv",
                "gate.csv",
                "monthly.csv",
                "daily.csv.gz",
            )
        },
    )
    (D / "holdout.json").write_text(json.dumps(outcome, indent=2) + "\n")
    print("Relative leader", outcome["leader"], "holdout permitted", outcome["permitted"], flush=True)


def run():
    c = context()
    start = monotonic()
    cases = []
    monthly = []
    daily = []
    blocks = []
    # Main case ledgers stay complete, including all hedge deltas and costs, for independent checks.
    for case in grid():
        save = case.base or (case.model == "Basket" and case.bps == 10)
        d, state, why, w, blocked = simulate(c, case, save=save)
        h = episodes(c, state, why, case)
        m = group(d, h)
        stats = report(case, d, h, m)
        cases.append(stats)
        blocks.extend(blocked)
        monthly.append(m.reset_index().assign(case=case.name))
        detail = d[
            [
                "net",
                "stock_net",
                "hedge_net",
                "stock_turn",
                "hedge_turn",
                "fees",
                "slippage",
                "gross",
                "entries",
                "exits",
                "longs",
                "shorts",
            ]
        ]
        daily.append(detail.reset_index().assign(case=case.name))
        if save:
            name = case.model
            compress(w, name + "_weights", index=True)
            h.to_csv(D / (name + "_trades.csv"), index=False)
            d.to_csv(D / (name + "_daily.csv"))
            m.to_csv(D / (name + "_monthly.csv"))
        print(
            case.name,
            round(stats["sharpe"], 4),
            round(stats["dd"], 5),
            round(stats["turnover"], 4),
            f"{len(h)} trades, elapsed {monotonic()-start:.1f}s",
            flush=True,
        )
    s = pd.DataFrame(cases)
    s.to_csv(D / "summary.csv", index=False)
    all_m = pd.concat(monthly, ignore_index=True)
    all_m.to_csv(D / "monthly.csv", index=False)
    compress(pd.concat(daily, ignore_index=True), "daily")
    pd.DataFrame(blocks).to_csv(D / "blocked.csv", index=False)
    crisis = all_m[all_m.month.isin(STRESS)].merge(
        s[["case", "model", "window", "entry", "bps", "baseline", "grid"]], on="case"
    )
    crisis.sort_values(["month", "model", "case"]).to_csv(D / "crisis.csv", index=False)
    gate(s)


if __name__ == "__main__":
    run()
