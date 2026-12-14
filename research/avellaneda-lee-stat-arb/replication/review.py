"""Public-file validation of every model, hedge, cost, trade duration, gate and stress row."""

import json
from pathlib import Path
from hashlib import sha256
import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent


def match(a, b, tol=3e-10):
    x, y = np.asarray(a, float), np.asarray(b, float)
    np.testing.assert_allclose(x, y, atol=tol, rtol=0, equal_nan=True)
    return float(np.nanmax(abs(x - y), initial=0.0))


def validate_events(record, d):
    model = record.model
    returns = pd.read_csv(D / f"{model}_daily.csv", parse_dates=["date", "signal"]).set_index("date")
    assert (returns.signal < returns.index).all() and returns.index.equals(d.index)
    match(returns.net, d.net)
    match(returns.stock_net + returns.hedge_net, d.net)
    match(returns.closing_nav / returns.opening_nav - 1.0 - returns.cash_return, returns.net)
    match(returns.opening_nav.iloc[1:], returns.closing_nav.iloc[:-1])
    match(
        returns.fees + returns.slippage,
        (d.stock_turn + d.hedge_turn) * record.bps / 1e4 * returns.pretrade_nav / returns.opening_nav,
    )
    assert returns.gross.iloc[-1] == 0 and returns.fees.iloc[-1] > 0
    events = pd.read_csv(D / f"{model}_trades.csv", parse_dates=["open", "close"])
    dates = d.index
    begin, end = dates.get_indexer(events.open), dates.get_indexer(events.close)
    assert (begin >= 0).all() and (end > begin).all()
    match(events.days, end - begin)
    assert (events.entry_score * events.side < -record.entry).all()
    assert events.entry_kappa.gt(8.4).all()
    exits = events[events.reason == "band"]
    assert (
        exits[exits.side == 1].exit_score.gt(-0.5).all()
        and exits[exits.side == -1].exit_score.lt(0.75).all()
    )
    assert events.loc[events.reason == "invalid", "exit_score"].isna().all()
    assert events.loc[events.reason == "terminal", "close"].eq(dates[-1]).all()
    assert len(events) == record.trades
    match(events.days.median(), record.median_days)
    names = pd.read_csv(D / "universe.csv").ticker.iloc[:65]
    w = pd.read_csv(D / f"{model}_weights.csv.gz", index_col=0, parse_dates=True)
    change = np.zeros((len(dates), len(names)), int)
    j = pd.Index(names).get_indexer(events.symbol)
    assert (j >= 0).all()
    np.add.at(change, (begin, j), events.side.to_numpy())
    np.add.at(change, (end, j), -events.side.to_numpy())
    match(change.cumsum(axis=0), np.sign(w.iloc[:, :65]))
    match(np.bincount(begin, minlength=len(dates)), d.entries)
    match(np.bincount(end, minlength=len(dates)), d.exits)
    if model == "Basket":
        actual = w.iloc[:, :65].to_numpy() + w.iloc[:, 65:].to_numpy()
    else:
        actual = w.to_numpy()
        hx = pd.read_csv(D / f"{model}_hedge_trades.csv.gz", parse_dates=["date"])
        match(
            hx.groupby("date")
            .trade_over_pretrade_nav.apply(lambda z: z.abs().sum())
            .reindex(dates, fill_value=0),
            d.hedge_turn,
        )
        match(
            hx.groupby("date").cost_over_opening_nav.sum().reindex(dates, fill_value=0),
            d.hedge_turn * record.bps / 1e4 * returns.pretrade_nav / returns.opening_nav,
        )
        for s, flows in hx.groupby("hedge"):
            # after NAV is lower than before by the cost on the entire book
            ratio = (returns.closing_nav / returns.pretrade_nav).reindex(flows.date).to_numpy()
            match(flows.trade_over_pretrade_nav, flows.after_weight * ratio - flows.before_weight)
            match(flows.after_weight, w.loc[flows.date, "hedge_" + s])
    match(np.abs(actual).sum(1), d.gross)
    match(1 - actual.sum(1), returns.cash_weight)
    return events.groupby(events.close.dt.strftime("%Y-%m")).days.mean()


def main():
    evidence = json.loads((D / "holdout.json").read_text())
    for file, h in evidence["sha256"].items():
        assert sha256((D / file).read_bytes()).hexdigest() == h
    summary = pd.read_csv(D / "summary.csv")
    m = pd.read_csv(D / "monthly.csv", index_col="month")
    days = pd.read_csv(D / "daily.csv.gz", parse_dates=["date"]).set_index("date")
    stress = pd.read_csv(D / "crisis.csv", index_col="month")
    gate = pd.read_csv(D / "gate.csv", index_col="case")
    assert set(summary.case) == set(days.case) == set(m.case)
    assert len(summary) == summary.case.nunique()
    assert days.index.max() < pd.Timestamp(evidence["cutoff_exclusive"])
    assert days.index.max() == pd.Timestamp(evidence["latest_market_input"])
    assert pd.to_datetime(pd.read_csv(D / "inputs.csv")["last"]).max() <= days.index.max()
    assert set(stress.index) == {"2007-08", "2020-03"}
    checks = []
    for row in summary.itertuples():
        d = days[days.case == row.case]
        q = m[m.case == row.case]
        assert d.index.is_unique and d.index.is_monotonic_increasing and len(d) == row.sessions
        assert d.index[0] == pd.Timestamp(row.start) and d.index[-1] == pd.Timestamp(row.end)
        by = d.index.strftime("%Y-%m")
        assert q.index.equals(by.drop_duplicates())
        match(d.stock_net + d.hedge_net, d.net)
        match(d.fees, d.slippage)
        assert (d.fees >= 0).all() and d.gross.max() <= 1.0 + 1e-10 and d.gross.iloc[-1] == 0
        assert (d.entries - d.exits).cumsum().equals((d.longs + d.shorts))
        assert d.entries.sum() == d.exits.sum() == row.trades
        # Each positive holding day belongs to exactly one stock episode.
        hold = match((d.longs + d.shorts).sum() / row.trades, row.mean_days)
        r = d.net.to_numpy()
        cumlog = np.cumsum(np.r_[0.0, np.log1p(r)])
        wealth = np.exp(cumlog)
        net_month = np.expm1(np.log1p(d.net).groupby(by).sum())
        monthly_error = match(net_month, q.net)
        assert (q.complete == (q.index != evidence["latest_market_input"][:7])).all()
        complete = net_month[q.complete]
        assert len(complete) == row.months
        annual = 365.2425 / (d.index[-1] - d.index[0]).days
        metrics = [
            np.expm1(cumlog[-1]),
            np.expm1(cumlog[-1] * annual),
            np.std(r, ddof=1) * np.sqrt(252),
            (np.mean(r) * np.sqrt(252)) / np.std(r, ddof=1),
            (wealth / np.maximum.accumulate(wealth)).min() - 1,
            complete.mean() * np.sqrt(len(complete)) / complete.std(),
            (d.stock_turn + d.hedge_turn).sum() * 252 / len(d),
            d.hedge_turn.sum() * 252 / len(d),
            (d.fees + d.slippage).sum() * 252 / len(d),
        ]
        stats_error = match(
            metrics,
            [
                row.net,
                row.cagr,
                row.vol,
                row.sharpe,
                row.dd,
                row.t,
                row.turnover,
                row.hedge_turn,
                row.annual_charge,
            ],
        )
        exits = None
        if row.baseline or (row.model == "Basket" and row.bps == 10):
            exits = validate_events(row, d)
            match(exits.reindex(q.index), q.hold_exits)
        mdd = {}
        for month, g in d.groupby(by):
            levels = np.exp(np.cumsum(np.r_[0.0, np.log1p(g.net.to_numpy())]))
            mdd[month] = np.min(levels / np.maximum.accumulate(levels) - 1)
        dd_error = match(pd.Series(mdd).reindex(q.index), q.dd)
        match(d.groupby(by).stock_turn.sum(), q.stock_turn)
        match(d.groupby(by).hedge_turn.sum(), q.hedge_turn)
        match(q.stock_turn + q.hedge_turn, q.turnover)
        match((d.fees + d.slippage).groupby(by).sum(), q.charges)
        pair = stress[stress.case == row.case]
        assert len(pair) == 2
        for k in ("stock_turn", "hedge_turn", "charges", "hold_exits", "turnover", "net", "dd"):
            match(pair[k], q.loc[pair.index, k])
        checks.append(
            dict(
                case=row.case,
                sessions=len(d),
                months=len(q),
                hold_error=hold,
                net_month_error=monthly_error,
                month_dd_error=dd_error,
                stat_error=stats_error,
            )
        )
    assert len(gate) == 24 and set(summary.loc[summary.grid, "case"]) == set(gate.index)
    for u in ["ETF", "PCA"]:
        group = summary[summary.grid & (summary.model == u)]
        assert set(zip(group.window, group.entry, group.bps)) == {
            (w, e, c) for w in [60, 120] for e in [1.0, 1.25, 1.5] for c in [10, 20]
        }
        base = group[group.baseline].iloc[0]
        for row in group.itertuples():
            g = gate.loc[row.case]
            neighbor = row.bps == 10 and (
                (row.window == 60 and row.entry != 1.25) or (row.window == 120 and row.entry != 1.5)
            )
            assert neighbor == g.neighbor and g.positive_compounding == (row.net > 0)
            passed = (
                (row.net > 0)
                and (not neighbor or row.sharpe >= 0.5 * base.sharpe)
                and (not row.baseline or row.t > 2)
            )
            assert g.passed == passed
            if neighbor:
                assert g.retains_half == (row.sharpe >= 0.5 * base.sharpe)
    winner = summary[summary.baseline].set_index("model").sharpe.idxmax()
    assert (
        winner == evidence["leader"] and not evidence["permitted"] and not evidence["locked_accessed"]
    )
    assert not gate.passed.all() and (~gate.passed).sum() == evidence["failed"]
    pd.DataFrame(checks).to_csv(D / "published_checks.csv", index=False)
    print(
        "Reconciled",
        len(summary),
        "cases",
        len(days),
        "daily rows",
        len(m),
        "monthly rows and",
        len(stress),
        "crisis rows",
    )


if __name__ == "__main__":
    main()
