"""Separate the earlier study's pricing and sizing assumptions from the new research ledger."""

import numpy as np
import pandas as pd
from data import D, L, STOP, TRADE, digest, panel
from signals import estimate, asset_indices
from account import context, Case, simulate, episodes
from study import report, group


def old_prices(rec):
    files = D.parent / "local"
    meta = pd.read_csv(D.parent / "inputs.csv").set_index("ticker")
    prices = {}
    for s in list(rec.ticker) + ["cash"]:
        fp = files / (s + ".csv")
        assert digest(fp) == meta.loc[s, "sha256"]
        a = pd.read_csv(fp, index_col=0, parse_dates=True).iloc[:, 0]
        assert (
            a.index[-1] < pd.Timestamp(STOP) and a.index.is_unique and a.index.is_monotonic_increasing
        )
        prices[s] = a
    rates = prices.pop("cash").dropna()
    p = pd.DataFrame(prices, index=prices["SPY"].index)
    rate = (
        rates.reindex(p.index, method="ffill", tolerance=pd.Timedelta(days=7)).shift()
        * p.index.to_series().diff().dt.days
        / 36500
    )
    return p.pct_change(fill_method=None), rate


def no_screen(c, rec, r, rf):
    start = r.index.searchsorted(TRADE) - 1
    assert c["dates"].equals(r.index[start + 1 :])
    result = np.empty((len(r) - start, 2, 3, 65))
    result.fill(np.nan)
    sector = asset_indices(rec)
    array = r.to_numpy()
    for ix in range(start, len(array)):
        good, parts, _, _ = estimate(array[ix - 251 : ix + 1], sector)
        for j, key in enumerate(["ETF60", "PCA60"]):
            fields, beta = parts[key]
            result[ix - start, j][:, good] = np.array([fields[0], beta, fields[1]])
    return dict(
        c,
        returns=array[start + 1 :],
        rf=rf.to_numpy()[start + 1 :],
        live=r.iloc[start + 1 :].notna().to_numpy(),
        fits=result,
    )


def main():
    rec, _, _, r, rf = panel()
    new = context()
    saved = pd.read_csv(D.parent / "daily_grid.csv", index_col="date", parse_dates=True)
    old, prev_rate = old_prices(rec)
    assert r.index.equals(old.index)
    np.testing.assert_allclose(prev_rate.loc[TRADE:], rf.loc[TRADE:], atol=0.0, rtol=0.0)
    prior = no_screen(new, rec, old, prev_rate)
    fresh = no_screen(new, rec, r, rf)
    result = []
    for u in ["ETF", "PCA"]:
        prev = None
        for label, c, style in [
            ("earlier convention", prior, "reset"),
            ("refreshed prices", fresh, "reset"),
            ("require volume", new, "reset"),
            ("entry sizing", new, "hold"),
        ]:
            case = Case(u, style=style)
            g, positions, reasons, w, blocks = simulate(c, case)
            h = episodes(c, positions, reasons, case)
            metric = report(case, g, h, group(g, h))
            error = None
            if c is prior:
                original = saved[f"{u}_60_1.25_10_1"]
                assert original.index.equals(g.index)
                error = (g.net - original).abs().max()
                assert error < 1e-10, error
            if c is new and style == "hold":
                ref = pd.read_csv(D / f"{u}_daily.csv", index_col=0, parse_dates=True)
                error = (ref.net - g.net).abs().max()
                assert error < 1e-12
            result.append(
                dict(
                    model=u,
                    step=label,
                    cagr=metric["cagr"],
                    sharpe=metric["sharpe"],
                    dd=metric["dd"],
                    mean_days=metric["mean_days"],
                    turnover=metric["turnover"],
                    cagr_change_bp=(metric["cagr"] - prev["cagr"]) * 1e4 if prev else None,
                    turnover_change=metric["turnover"] - prev["turnover"] if prev else None,
                    max_daily_reproduction_error=error,
                )
            )
            prev = metric
    out = pd.DataFrame(result)
    out.to_csv(D / "reconciliation.csv", index=False)
    print(out.round(6).to_string(index=False))


if __name__ == "__main__":
    main()
