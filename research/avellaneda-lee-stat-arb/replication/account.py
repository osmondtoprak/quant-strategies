"""Daily marked stock and hedge positions with costs computed from actual external trades."""

from dataclasses import dataclass
import numpy as np
import pandas as pd
from signals import KEYS, N, asset_indices
from data import D, L, STOP, TRADE, panel


@dataclass(frozen=True)
class Case:
    model: str
    win: int = 60
    band: float = 1.25
    bps: int = 10
    style: str = "hold"
    lag: int = 1

    @property
    def key(self):
        return (
            "P55"
            if self.model == "P55"
            else ("PCA" if self.model == "Basket" else self.model) + str(self.win)
        )

    @property
    def name(self):
        return f"{self.model}_{self.win}_{self.band:.2f}_{self.bps}_{self.style}_lag{self.lag}"

    @property
    def grid(self):
        return self.model in ["ETF", "PCA"] and self.style == "hold" and self.lag == 1

    @property
    def base(self):
        return self.grid and self.win == 60 and self.band == 1.25 and self.bps == 10


def context():
    rec, _, live, r, rf = panel()
    history = pd.read_csv(D / "estimation_days.csv", parse_dates=["signal", "next_close"])
    idx = r.index[r.index.searchsorted(TRADE) - 1 :]
    dates = idx[1:]
    assert np.array_equal(idx, history.signal) and np.array_equal(dates, history.next_close.iloc[:-1])
    assert dates[-1] < pd.Timestamp(STOP) and history.next_close.isna().sum() == 1
    fits = np.load(L / "fits.npy", mmap_mode="r", allow_pickle=False)
    hm = np.load(L / "factor_hedges.npy", mmap_mode="r", allow_pickle=False)
    assert fits.shape[:2] == (len(idx), len(KEYS)) and hm.shape == (len(idx), N, N)
    return dict(
        symbols=rec.ticker.to_numpy(),
        sector=asset_indices(rec),
        dates=dates,
        signals=idx,
        returns=r.loc[dates].to_numpy(),
        rf=rf.loc[dates].to_numpy(),
        live=live.loc[dates].to_numpy(),
        fits=fits,
        hedge_map=hm,
    )


def transition(old, score, band):
    # Strict inequalities at all four boundaries. A held position can close but cannot flip in one step.
    new = np.where(old == 0, np.where(score < -band, 1, np.where(score > band, -1, 0)), old)
    new[((old == 1) & (score > -0.50)) | ((old == -1) & (score < 0.75)) | ~np.isfinite(score)] = 0
    return new.astype(np.int8)


def hedge_of(dollars, model, coef, groups, basket=None):
    if model == "Basket":
        return basket @ dollars
    if model == "ETF":
        return np.bincount(groups, weights=-coef * dollars, minlength=9)
    return np.array([-coef @ dollars])


def allocate(pre_stock, pre_hedge, goal, old, can_trade, case, coef, groups, H):
    """Inputs and output dollars divided by pre-trade equity. Targets use equity after both charges."""
    blocked = ~can_trade
    carry = (old == goal) & (goal != 0) & (case.style == "hold")
    keep = blocked | carry
    # Current value for continuing holdings, fixed fraction of new equity for fresh positions.
    fixed = np.where(keep, pre_stock, 0.0)
    unit = np.where(keep, 0.0, goal / N)
    is_basket = case.model == "Basket"
    h0 = hedge_of(fixed, case.model, coef, groups, H)
    h1 = hedge_of(unit, case.model, coef, groups, H)
    if is_basket:
        # An unavailable name cannot be changed in either sleeve.
        h0[blocked] = pre_hedge[blocked]
        h1[blocked] = 0
        book0 = fixed + h0
        book1 = unit + h1
        before = pre_stock + pre_hedge
    else:
        book0 = np.r_[fixed, h0]
        book1 = np.r_[unit, h1]
        before = np.r_[pre_stock, pre_hedge]
    rate = case.bps / 1e4
    after = 1.0
    for _ in range(15):
        raw = book0 + after * book1
        gross = np.abs(raw).sum()
        scale = after / gross if gross > after else 1.0
        # No cap is ever allowed to cause a trade in frozen shares.
        assert scale == 1.0 or not np.any(blocked)
        trades = scale * raw - before
        paid = rate * np.abs(trades).sum()
        if abs(1.0 - paid - after) < 5e-15:
            break
        after = 1.0 - paid
    else:
        raise ArithmeticError("sizing failed to converge")
    stock = scale * (fixed + unit * after)
    hedge = scale * (h0 + h1 * after)
    stock_change = stock - pre_stock
    hedge_change = hedge - pre_hedge
    if is_basket:
        # Cross opposite orders in identical securities. Split only external volume between sleeves.
        both = np.abs(stock_change) + np.abs(hedge_change)
        stock_turn = np.divide(np.abs(stock_change), both, out=np.zeros(N), where=both > 0) @ np.abs(
            trades
        )
        hedge_turn = np.abs(trades).sum() - stock_turn
        crossed = both.sum() - np.abs(trades).sum()
        assert crossed >= -1e-12
    else:
        stock_turn = np.abs(stock_change).sum()
        hedge_turn = np.abs(hedge_change).sum()
        crossed = 0.0
    assert abs((stock_turn + hedge_turn) * rate - paid) < 1e-12 and abs(after + paid - 1.0) < 1e-12
    assert np.abs(trades[:N][blocked]).sum() < 1e-13
    return stock, hedge, stock_turn, hedge_turn, crossed, scale, paid, gross * scale / after


def simulate(c, case, save=False):
    sector, dates = c["sector"], c["dates"]
    d = len(dates)
    stock = np.zeros(N)
    previous = np.zeros(N, dtype=np.int8)
    if case.model == "ETF":
        hindex = slice(N, N + 9)
    elif case.model == "Basket":
        hindex = slice(0, N)
    else:
        hindex = slice(N + 9, N + 10)
    hedge = np.zeros(len(c["symbols"][hindex]))
    nav = cash = 1.0
    rows = []
    blocked = []
    positions = np.zeros((d, N), dtype=np.int8)
    book = np.zeros((d, N))
    hedgebook = np.zeros((d, len(hedge)))
    reasons = np.zeros((d, N), dtype=np.int8)
    score_dates = []
    previous_coef = np.zeros(N)
    fits = c["fits"][:, KEYS.index(case.key)]
    for i, dt in enumerate(dates):
        sig = i + 1 - case.lag
        score, loading = fits[sig, :2]
        score_dates.append(c["signals"][sig])
        can = c["live"][i, :N]
        r = c["returns"][i]
        rate = c["rf"][i]
        assert np.isfinite(r[:N][stock != 0]).all() and np.isfinite(r[hindex][hedge != 0]).all()
        r = np.where(np.isfinite(r), r, 0.0)
        # Old holdings alone earn this session's mark. Cash can be negative.
        rs = r[:N]
        rh = r[hindex]
        st_pnl = stock @ (rs - rate)
        hg_pnl = hedge @ (rh - rate)
        ms = stock * (1.0 + rs)
        mh = hedge * (1.0 + rh)
        cash *= 1.0 + rate
        before = cash + ms.sum() + mh.sum()
        assert before > 0 and abs(before - nav * (1.0 + rate) - st_pnl - hg_pnl) < 1e-10 * nav
        wanted = transition(previous, score, case.band)
        final = i == d - 1
        if final:
            wanted.fill(0)
        for k in np.flatnonzero(
            (~can) & (np.isfinite(c["returns"][i, :N]) | (previous != 0) | (wanted != 0))
        ):
            blocked.append(
                dict(
                    case=case.name,
                    date=dt.date(),
                    stock=c["symbols"][k],
                    held=previous[k],
                    wanted=wanted[k],
                    value_before=ms[k] / before,
                )
            )
        goal = np.where(can, wanted, previous)
        assert np.all(np.abs(goal - previous) <= 1)
        assert np.isfinite(loading[(goal != 0) & can]).all(), (case, dt)
        coef = np.where(np.isfinite(loading), loading, previous_coef)
        previous_coef = coef
        matrix = c["hedge_map"][sig] if case.model == "Basket" else None
        a, b, st, ht, cross, scale, paid, gross = allocate(
            ms / before, mh / before, goal, previous, can, case, coef, sector, matrix
        )
        stock, hedge = a * before, b * before
        assert np.all(np.sign(stock) == goal)
        # A negative stock or hedge change returns cash. Charge a signed reversal on both sides.
        cash -= (stock - ms).sum() + (hedge - mh).sum() + paid * before
        end = cash + stock.sum() + hedge.sum()
        assert end > 0 and abs(end - before * (1.0 - paid)) < 2e-12 * before
        assert gross <= 1.0 + 1e-12
        if case.style == "hold" and scale == 1.0:
            cont = (goal == previous) & (goal != 0)
            assert np.abs((stock - ms)[cont]).sum() < 1e-11 * nav
        fee = case.bps * 1e-4
        net_stock = (st_pnl - st * fee * before) / nav
        net_hedge = (hg_pnl - ht * fee * before) / nav
        net = (end - nav) / nav - rate
        assert abs(net - net_stock - net_hedge) < 2.0e-11 and net > -1.0
        open_count = int(((previous == 0) & (goal != 0)).sum())
        closed = (previous != 0) & (goal == 0)
        reasons[i, closed] = np.where(final, 3, np.where(np.isfinite(score[closed]), 1, 2))
        positions[i] = goal
        if save:
            book[i] = stock / end
            hedgebook[i] = hedge / end
        cost = paid * before / nav
        rows.append(
            (
                nav,
                before,
                end,
                rate,
                net,
                net_stock,
                net_hedge,
                cost / 2,
                cost / 2,
                st,
                ht,
                cross,
                gross,
                scale,
                cash / end,
                int((goal > 0).sum()),
                int((goal < 0).sum()),
                open_count,
                int(closed.sum()),
                np.abs(hedge).sum() / end,
            )
        )
        previous = goal
        nav = end
    assert (stock == 0).all() and (hedge == 0).all() and not previous.any()
    columns = [
        "opening_nav",
        "pretrade_nav",
        "closing_nav",
        "cash_return",
        "net",
        "stock_net",
        "hedge_net",
        "fees",
        "slippage",
        "stock_turn",
        "hedge_turn",
        "internal_cross",
        "gross",
        "scale",
        "cash_weight",
        "longs",
        "shorts",
        "entries",
        "exits",
        "hedge_gross",
    ]
    day = pd.DataFrame(rows, index=dates.rename("date"), columns=columns)
    day.insert(0, "signal", pd.DatetimeIndex(score_dates))
    if case.lag:
        assert (day.signal < day.index).all()
    if save:
        cols = list(c["symbols"][:N]) + [f"hedge_{s}" for s in c["symbols"][hindex]]
        weights = pd.DataFrame(np.column_stack((book, hedgebook)), index=day.index, columns=cols)
    else:
        weights = None
    return day, positions, reasons, weights, blocked


def episodes(c, positions, reasons, case):
    dates = c["dates"]
    active = positions != 0
    previous = np.vstack((np.zeros((1, N), bool), active[:-1]))
    stk, open_day = np.where((active & ~previous).T)
    end_stk, close_day = np.where((~active & previous).T)
    assert np.array_equal(stk, end_stk) and (close_day > open_day).all()
    assert (close_day - open_day).sum() == active.sum()
    ix = KEYS.index(case.key)
    sig_open = open_day + 1 - case.lag
    sig_close = close_day + 1 - case.lag
    fits = c["fits"][:, ix]
    label = np.array(["none", "band", "invalid", "terminal"])
    out = pd.DataFrame(
        dict(
            symbol=c["symbols"][stk],
            open=dates[open_day],
            close=dates[close_day],
            side=positions[open_day, stk],
            days=close_day - open_day,
            entry_score=fits[sig_open, 0, stk],
            entry_kappa=fits[sig_open, 2, stk],
            exit_score=fits[sig_close, 0, stk],
            reason=label[reasons[close_day, stk]],
        )
    )
    assert out.entry_score.mul(out.side).lt(-case.band).all()
    assert out.entry_kappa.gt(8.4).all() and not out.reason.eq("none").any()
    return out.sort_values(["open", "symbol"]).reset_index(drop=True)
