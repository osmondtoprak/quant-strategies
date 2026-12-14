"""Reconstruct physical trades from closing quantities, independent of the simulator's sizing loop."""

import numpy as np
import pandas as pd
from data import D, L, TRADE, STOP, panel


def diff(a, b, tol=2e-10):
    a, b = np.asarray(a), np.asarray(b)
    np.testing.assert_allclose(a, b, rtol=0, atol=tol, equal_nan=True)
    return np.max(np.abs(a - b), initial=0.0)


def check_trade_model(name, rec, p, live, rf, fits, hm):
    day = pd.read_csv(D / f"{name}_daily.csv", index_col=0, parse_dates=["date", "signal"])
    dates = day.index
    w = pd.read_csv(D / f"{name}_weights.csv.gz", index_col=0, parse_dates=True)
    assert dates.equals(w.index) and dates.equals(p.loc[TRADE:].index)
    assert (day.signal == p.index[p.index.get_indexer(dates) - 1]).all()
    assert w.columns[:65].tolist() == rec.ticker.iloc[:65].tolist()
    hedges = w.columns[65:].str.replace("hedge_", "", regex=False).tolist()
    assert (w.iloc[-1] == 0).all() and day.fees.iloc[-1] > 0
    px = p[w.columns[:65].tolist() + hedges]
    price = px.loc[dates].to_numpy()
    end = w.to_numpy() * day.closing_nav.to_numpy()[:, None]
    assert np.isfinite(price[end != 0]).all()
    shares = np.divide(end, price, out=np.zeros_like(end), where=np.isfinite(price))
    on_entry = np.vstack([np.zeros(len(w.columns)), shares[:-1]])
    assert np.isfinite(price[on_entry != 0]).all()
    marked = on_entry * np.nan_to_num(price, nan=0.0)
    cash = (1.0 - w.sum(axis=1)) * day.closing_nav
    prior = cash.shift(1, fill_value=1.0)
    before = prior * (1 + rf.loc[dates]) + marked.sum(1)
    delta = end - marked
    unavailable = ~live.loc[dates, w.columns[:65].tolist()].to_numpy()
    assert np.max(np.abs(delta[:, :65][unavailable]), initial=0.0) < 1e-11
    array = delta[:, :65] + delta[:, 65:] if name == "Basket" else delta
    debit = np.abs(array).sum(1) * 0.001
    stamp = day.opening_nav.to_numpy()
    paid = day.fees + day.slippage
    cost_error = diff(debit / stamp, paid)
    nav_error = max(
        diff(before, day.pretrade_nav),
        diff(before - debit, day.closing_nav),
        diff(cash, prior * (1 + rf.loc[dates]) - delta.sum(1) - debit),
    )
    net_error = diff((before - debit) / stamp - 1 - rf.loc[dates], day.net)
    turn_error = diff(np.abs(array).sum(1) / before, day.stock_turn + day.hedge_turn)
    diff(np.abs(end[:, 65:]).sum(1) / day.closing_nav, day.hedge_gross)
    if name != "Basket":
        diff(np.abs(delta[:, 65:]).sum(1) / before, day.hedge_turn)
        diff(np.abs(delta[:, :65]).sum(1) / before, day.stock_turn)
    else:
        diff((np.abs(delta).sum(1) - np.abs(array).sum(1)) / before, day.internal_cross)
    book = w.iloc[:, :65].to_numpy()
    h = w.iloc[:, 65:].to_numpy()
    signed = np.sign(book)
    old = np.vstack([np.zeros(65), signed[:-1]])
    stock_held = (signed != 0) & (signed == old)
    same = stock_held & (day.scale.to_numpy()[:, None] >= 1.0 - 1e-12)
    if name != "Basket":
        diff(delta[:, :65][same], 0.0)
    fresh = (old == 0) & (signed != 0)
    diff((book * 65 / day.scale.to_numpy()[:, None])[fresh], signed[fresh])
    sc = fits[:-1, 0 if name == "ETF" else 1, 0, :]
    sl = fits[:-1, 0 if name == "ETF" else 1, 1, :]
    should = old.copy()
    should[(old == 0) & (sc < -1.25)] = 1
    should[(old == 0) & (sc > 1.25)] = -1
    should[(old > 0) & (sc > -0.50)] = 0
    should[(old < 0) & (sc < 0.75)] = 0
    should[np.isnan(sc)] = 0
    should[unavailable] = old[unavailable]
    should[-1] = 0
    diff(signed, should)
    assert not np.any((book != 0) & ~np.isfinite(sl))
    beta = book * np.nan_to_num(sl)
    if name == "ETF":
        guess = -np.column_stack([beta[:, rec.fund.iloc[:65].to_numpy() == s].sum(1) for s in hedges])
    elif name == "PCA":
        guess = -beta.sum(1, keepdims=True)
    else:
        guess = np.einsum("ijk,ik->ij", hm[:-1], book)
        priorh = marked[:, 65:] / day.closing_nav.to_numpy()[:, None]
        guess[unavailable] = priorh[unavailable]
    hedge_error = diff(guess, h)
    traded = np.abs(delta[:, 65:]) > 1e-11
    activity = int(np.count_nonzero(traded))
    if name != "Basket":
        # Observed hedge turnover in the exact securities, including final liquidation.
        i, j = np.where(traded)
        rows = pd.DataFrame(
            dict(
                model=name,
                date=dates[i],
                hedge=np.array(hedges)[j],
                before_weight=marked[i, 65 + j] / before.to_numpy()[i],
                after_weight=h[i, j],
                trade_over_pretrade_nav=delta[i, 65 + j] / before.to_numpy()[i],
                cost_over_opening_nav=0.001 * np.abs(delta[i, 65 + j]) / stamp[i],
            )
        )
        rows.to_csv(
            D / f"{name}_hedge_trades.csv.gz", index=False, compression={"method": "gzip", "mtime": 0}
        )
    return dict(
        model=name,
        sessions=len(w),
        hedge_adjustments=activity,
        max_equity_error=nav_error,
        max_net_error=net_error,
        max_beta_hedge_error=hedge_error,
        max_cost_error=cost_error,
        max_turnover_error=turn_error,
        new_positions=fresh.sum(),
        unchanged_stock_days=same.sum() if name != "Basket" else None,
    )


def main():
    rec, p, live, r, rf = panel()
    assert p.index[-1] < pd.Timestamp(STOP)
    fits = np.load(L / "fits.npy", mmap_mode="r", allow_pickle=False)
    hm = np.load(L / "factor_hedges.npy", mmap_mode="r", allow_pickle=False)
    out = pd.DataFrame(
        [check_trade_model(name, rec, p, live, rf, fits, hm) for name in ("ETF", "PCA", "Basket")]
    )
    out.to_csv(D / "book_checks.csv", index=False)
    print(out.to_string(index=False))


if __name__ == "__main__":
    main()
