"""Signed stock dollars plus a funded cash account. No orders leave this simulator."""

import numpy as np
import pandas as pd


def distribute(stock, hedge, nav, can, weights, hedge_target, fee):
    """Fixed point for equity after costs, including both sides of a reversal."""
    prior = stock[can]
    target = weights[can]
    end = nav
    for _ in range(15):
        new = nav - fee * (np.abs(target * end - prior).sum() + abs(hedge_target * end - hedge))
        if abs(new - end) < 1.0e-14 * nav:
            end = new
            break
        end = new
    after = stock.copy()
    after[can] = target * end
    h = hedge_target * end
    fees_long = fee * np.abs(np.maximum(after, 0) - np.maximum(stock, 0))
    fees_short = fee * np.abs(np.minimum(after, 0) - np.minimum(stock, 0))
    fees_spy = fee * abs(h - hedge)
    paid = fees_long.sum() + fees_short.sum() + fees_spy
    assert abs(end + paid - nav) < 1e-11 * nav
    assert abs(paid - fee * (np.abs(after - stock).sum() + abs(h - hedge))) < 1e-12 * nav
    return after, h, fees_long, fees_short, fees_spy


def run(panel, weights, beta, raw, shrink, bps=10, overlay=False, record=False):
    schedule = panel["returns"].index
    fills = schedule[schedule.get_indexer(weights.index) + 1]
    dates = schedule[schedule.get_loc(fills[0]) :]
    plan = {t: i for i, t in enumerate(fills)}
    names = weights.columns
    # Columns with no target at any formation have no cash flows.
    ix = np.flatnonzero(weights.ne(0).any().values)
    selected = names[ix]
    w = weights.to_numpy()[:, ix]
    bet = beta.to_numpy()[:, ix]
    stock_ret = panel["returns"].loc[dates, selected].to_numpy()
    live = panel["live"].loc[dates, selected].to_numpy()
    mark = (
        (raw[selected] * shrink + (1 - shrink))
        .where(panel["live"].loc[raw.index, selected])
        .ffill()
        .loc[dates]
        .to_numpy()
    )
    rf = panel["rf"].loc[dates].to_numpy()
    market = panel["market"].loc[dates].to_numpy()
    assert np.isfinite(market).all() and np.isfinite(rf).all()
    fee = bps / 10000
    n = len(ix)
    cash = nav = 1.0
    stock = np.zeros(n)
    frozen = np.zeros(n)
    hedge = 0.0
    target = np.zeros(n)
    active = np.zeros(n, dtype=bool)
    previous_fresh = 0.0
    rows = []
    events = []
    flows = np.zeros((len(dates), n)) if record else None
    for i, dt in enumerate(dates):
        prior = nav
        r = stock_ret[i]
        assert np.isfinite(r[stock != 0]).all(), dt
        dr = np.where(np.isfinite(r), r, 0.0)
        pnl = stock * (dr - rf[i])
        long = pnl[stock > 0].sum()
        short = pnl[stock < 0].sum()
        spy_pnl = hedge * (market[i] - rf[i])
        stock = stock * (1 + dr)
        hedge *= 1 + market[i]
        cash *= 1 + rf[i]
        pre = stock.sum() + cash + hedge
        assert pre > 0
        assert abs(pre - (prior * (1 + rf[i]) + long + short + spy_pnl)) < 2e-12 * prior
        drift = (stock @ frozen + hedge) / pre
        assert np.isfinite(mark[i, stock != 0]).all()
        fresh = np.nan_to_num(mark[i], nan=0.0)
        before_fresh = (stock @ fresh + hedge) / pre
        rebalance = dt in plan
        end = i == len(dates) - 1
        if rebalance:
            q = plan[dt]
            target = w[q].copy()
            planned_beta = np.nan_to_num(bet[q])
            assert np.isfinite(bet[q, target != 0]).all()
            active = (target != 0) | (stock != 0)
        if end:
            target = np.zeros(n)
            planned_beta = target.copy()
            active = stock != 0
        blocked = active & ~live[i]
        can = active & live[i]
        if np.any(blocked):
            for j in np.flatnonzero(blocked):
                events.append((dt.date(), selected[j], stock[j] / pre, target[j]))
        # Yesterday's stock exposure alone determines today's hedge. Reset at stock fills.
        aim = -previous_fresh if overlay and not (rebalance or end) else 0.0
        left_fee = right_fee = spy_fee = 0.0
        if can.any() or overlay:
            new, h, c1, c2, spy_fee = distribute(stock, hedge, pre, can, target, aim, fee)
            left_fee, right_fee = c1.sum(), c2.sum()
            cash -= np.sum(new - stock) + (h - hedge) + left_fee + right_fee + spy_fee
            stock, hedge = new, h
            frozen[can] = planned_beta[can]
            active[can] = False
            if record:
                flows[i] = pnl - c1 - c2
        elif record:
            flows[i] = pnl
        nav = stock.sum() + hedge + cash
        total_fee = left_fee + right_fee + spy_fee
        assert nav > 0 and abs(nav + total_fee - pre) < 1e-11 * pre
        previous_fresh = stock @ fresh / nav
        long_beta = np.maximum(stock, 0.0) @ frozen / nav
        short_beta = np.minimum(stock, 0.0) @ frozen / nav
        after = long_beta + short_beta + hedge / nav
        current = previous_fresh + hedge / nav
        pos = np.abs(stock).sum() + abs(hedge)
        active_return = (nav - prior) / prior - rf[i]
        a = (long - left_fee) / prior
        b = (short - right_fee) / prior
        hret = (spy_pnl - spy_fee) / prior
        assert abs(active_return - a - b - hret) < 1e-11
        rows.append(
            (
                prior,
                nav,
                rf[i],
                market[i] - rf[i],
                a,
                b,
                hret,
                active_return,
                total_fee / prior,
                total_fee / (pre * fee),
                drift,
                after,
                before_fresh,
                current,
                long_beta,
                short_beta,
                hedge / nav,
                pos / nav,
                cash / nav,
                bool(rebalance),
                int(blocked.sum()),
            )
        )
    assert np.abs(stock).sum() == 0 and hedge == 0 and not active.any()
    cols = [
        "opening",
        "closing",
        "rf",
        "spy_excess",
        "long_net",
        "short_net",
        "hedge_net",
        "active",
        "charge",
        "turnover",
        "drift_before",
        "drift_after",
        "updated_before",
        "updated_after",
        "frozen_long",
        "frozen_short",
        "hedge_weight",
        "gross",
        "cash_weight",
        "rebalance",
        "blocked",
    ]
    daily = pd.DataFrame(rows, index=dates.rename("date"), columns=cols)
    periods = dates.to_period("M")
    start = daily.opening.groupby(periods).transform("first")
    cash_index = (1 + daily.rf).groupby(periods).cumprod()
    index = 1 + daily.closing / start - cash_index
    assert index.min() > 0
    daily["net"] = index / index.groupby(periods).shift(fill_value=1) - 1
    daily["future_cash"] = cash_index.groupby(periods).transform("last") / cash_index
    daily["month_multiplier"] = daily.opening / start * daily.future_cash
    byname = None
    if record:
        byname = pd.DataFrame(flows, index=daily.index, columns=selected)
        byname = byname.mul(daily.future_cash / start, axis=0).groupby(periods).sum()
        byname.index = byname.index.astype(str)
        byname.index.name = "month"
    return (
        daily,
        byname,
        pd.DataFrame(events, columns=["date", "symbol", "existing_weight", "pending_weight"]),
    )


def regression(m, y):
    x = m - m.mean()
    z = y - y.mean(axis=0)
    den = x @ x
    b = x @ z / den
    e = z - x[:, None] * b
    # HC1 sampling error. Used for context only, never to remove hard-limit breaches.
    se = np.sqrt((x[:, None] ** 2 * e**2).sum(axis=0) * len(x) / (len(x) - 2)) / den
    return b, se


def months(d, targets, attr):
    records = []
    for period, g in d.groupby(d.index.to_period("M")):
        m = period.strftime("%Y-%m")
        assert m in targets.index
        x = g.spy_excess.values
        y = g[["long_net", "short_net", "hedge_net", "active"]].values
        slopes, se = regression(x, y)
        assert abs(slopes[:3].sum() - slopes[-1]) < 1e-10
        net = (1 + g.net).prod() - 1
        delta = g.closing.iloc[-1] / g.opening.iloc[0] - (1 + g.rf).prod()
        contributions = g.month_multiplier.values @ y
        assert abs(net - delta) < 1e-11 and abs(contributions[:3].sum() - net) < 1e-11
        if attr is not None:
            assert abs(attr.loc[m].sum() - net) < 1e-11
        assert g.rebalance.sum() == 1 and g.rebalance.iloc[0]
        drift = g[["drift_before", "drift_after"]].abs().to_numpy().max()
        fresh = g[["updated_before", "updated_after"]].abs().to_numpy().max()
        t = targets.loc[m]
        records.append(
            dict(
                month=m,
                sessions=len(g),
                complete=(m != "2024-12"),
                **t.to_dict(),
                filled_long=g.frozen_long.iloc[0],
                filled_short=g.frozen_short.iloc[0],
                filled_net=g.drift_after.iloc[0],
                end_frozen=g.drift_after.iloc[-1],
                end_updated=g.updated_after.iloc[-1],
                peak_drift=drift,
                peak_updated=fresh,
                realized_long=slopes[0],
                realized_short=slopes[1],
                realized_hedge=slopes[2],
                realized_net=slopes[3],
                net_hc1_se=se[3],
                long_net=contributions[0],
                short_net=contributions[1],
                hedge_net=contributions[2],
                cost_included=g.month_multiplier @ g.charge,
                turnover=g.turnover.sum(),
                net=net,
                deferred=int(g.blocked.sum()),
                target_breach=abs(t.target_net) > 0.1,
                fill_breach=abs(g.drift_after.iloc[0]) > 0.1,
                drift_breach=drift > 0.1,
                updated_breach=fresh > 0.1,
                realized_breach=abs(slopes[3]) > 0.1,
            )
        )
    return pd.DataFrame(records).set_index("month")


def metrics(d, m):
    complete = m[m.complete]
    series = complete.net
    equity = (1 + d.net).cumprod()
    duration = (d.index[-1] - d.index[0]).days / 365.2425
    return dict(
        start=d.index[0].date(),
        end=d.index[-1].date(),
        sessions=len(d),
        months=len(complete),
        net=equity.iloc[-1] - 1,
        cagr=equity.iloc[-1] ** (1 / duration) - 1,
        vol=d.net.std() * np.sqrt(252),
        sharpe=d.net.mean() / d.net.std() * np.sqrt(252),
        dd=(equity / equity.cummax().clip(lower=1) - 1).min(),
        t=series.mean() / series.sem(),
        annual_trade_charge=d.charge.mean() * 252,
        annual_turnover=d.turnover.mean() * 252,
        min_eligible=m.eligible.min(),
        max_eligible=m.eligible.max(),
        mean_gross=m.gross.mean(),
        max_target=m.target_net.abs().max(),
        max_fill=m.filled_net.abs().max(),
        max_drift=m.peak_drift.max(),
        max_updated=m.peak_updated.max(),
        max_realized=complete.realized_net.abs().max(),
        target_fails=m.target_breach.sum(),
        fill_fails=m.fill_breach.sum(),
        drift_fails=m.drift_breach.sum(),
        updated_fails=m.updated_breach.sum(),
        realized_fails=complete.realized_breach.sum(),
        worst=series.idxmin(),
        loss=series.min(),
        deferred=m.deferred.sum(),
    )
