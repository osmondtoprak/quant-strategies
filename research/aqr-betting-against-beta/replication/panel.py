"""Validate the bounded daily panel and calculate strictly trailing market sensitivities."""

import numpy as np
import pandas as pd
from inputs import D, L, STOP, START, path, digest
from universes import inputs, masks

WINDOWS = {"half": (126, 60, 630, 375), "base": (252, 120, 1260, 750), "double": (504, 240, 2520, 1500)}


def cash(index):
    file = L / "cash.csv"
    assert digest(file) == pd.read_csv(D / "cash.csv").sha256.iloc[0]
    rates = pd.read_csv(file, index_col=0, parse_dates=True).DGS3MO.dropna()
    assert rates.index.max() < pd.Timestamp(STOP)
    lag = rates.reindex(index, method="ffill", tolerance=pd.Timedelta(days=7)).shift()
    assert lag.iloc[1:].notna().all()
    return lag * index.to_series().diff().dt.days / 36500


def price_panel():
    cur, _, meta = inputs()
    spells = pd.read_csv(D / "former_spells.csv")
    extra = spells.loc[spells.status == "recovered", "quote"].tolist()
    names = cur.index.tolist() + extra
    assert len(names) == len(set(names)) and "SPY" not in names
    tables = {}
    for s in ["SPY"] + names:
        rec = meta.loc[s]
        if rec.bars == 0:
            assert not path(s).exists()
            continue
        assert rec.currency == "USD" and rec.instrumentType == ("ETF" if s == "SPY" else "EQUITY")
        assert digest(path(s)) == rec.sha256
        x = pd.read_csv(path(s), index_col=0, parse_dates=True)
        assert x.index.min() >= pd.Timestamp(START) and x.index.max() < pd.Timestamp(STOP)
        assert x.index.is_unique and x.index.is_monotonic_increasing and len(x) == rec.bars
        assert (x[["Adj Close", "Close"]] > 0).all().all() and (x.Volume >= 0).all(), s
        if s != "SPY":
            assert x.index.equals(tables["SPY"].loc[x.index[0] :].index), s
        tables[s] = x
    panels = pd.concat(tables, axis=1)

    def value(key):
        return panels.xs(key, axis=1, level=1).reindex(columns=names + ["SPY"])

    close = value("Adj Close")
    volume = value("Volume")
    live = volume.gt(0)
    assert close.index[-1] == pd.Timestamp("2024-12-11") and live.SPY.all()
    cal = close.index
    formation = close.loc["2013":].groupby(lambda x: x.to_period("M")).tail(1).index[:-1]
    assert formation[0] == pd.Timestamp("2013-01-31") and formation[-1].month == 11
    fills = cal[cal.get_indexer(formation) + 1]
    r = close.pct_change(fill_method=None)
    assert not (r <= -1).any().any() and not np.isinf(r.to_numpy()).any()
    rate = cash(cal)
    facts = dict(
        returns=r[names],
        market=r.SPY,
        live=live[names],
        rf=rate,
        formation=formation,
        fills=fills,
        labels=cur.sector,
        membership=masks(formation, names),
    )
    audit = pd.DataFrame(
        {
            "first": close.apply(lambda x: x.first_valid_index()),
            "last": close.apply(lambda x: x.last_valid_index()),
            "bars": close.count(),
            "zero_volume": volume.eq(0).sum(),
            "zero_at_fill": volume.loc[fills].eq(0).sum(),
            "zero_at_formation": volume.loc[formation].eq(0).sum(),
        }
    )
    audit.to_csv(D / "panel_audit.csv", index_label="symbol")
    return facts, value("Close")[names]


def caps(raw, dates):
    meta = pd.read_csv(D / "size_coverage.csv", index_col=0)
    estimates = {}
    for s in meta.index[meta.status == "ok"]:
        fp = L / "capital" / (s + ".csv")
        sp = fp.with_suffix(".splits")
        assert digest(fp) == meta.at[s, "shares_sha256"] and digest(sp) == meta.at[s, "splits_sha256"]
        obs = pd.read_csv(fp, index_col=0, parse_dates=True).iloc[:, 0]
        splits = pd.read_csv(sp, index_col=0, parse_dates=True).iloc[:, 0]
        assert obs.index.max() < pd.Timestamp(STOP) and obs.index.is_unique
        for when, k in splits.items():
            assert pd.Timestamp(when) < pd.Timestamp(STOP) and k > 0
            obs = obs.where(obs.index >= when, obs * k)
        lag = obs.reindex(raw.index, method="ffill", tolerance=pd.Timedelta(days=180)).shift()
        estimates[s] = (lag * raw[s]).loc[dates]
    return pd.DataFrame(estimates).reindex(columns=raw.columns)


def slopes(x, m, window):
    n, nmin, l, lmin = window
    sx = x.rolling(n, min_periods=nmin).std()
    sm = m.rolling(n, min_periods=nmin).std()
    xc = x.rolling(3).sum()
    mc = m.rolling(3).sum()
    rho = xc.rolling(l, min_periods=lmin).corr(mc)
    return (sx.div(sm, axis=0) * rho.clip(-1, 1)).where(sx > 0).replace([np.inf, -np.inf], np.nan)


def prepare():
    f, raw = price_panel()
    g = f["returns"]
    f["cap"] = caps(raw, f["formation"])
    valid = f["live"] & f["live"].shift(fill_value=False)
    stock = np.log1p(g.sub(f["rf"], axis=0)).where(valid)
    spy = np.log1p(f["market"] - f["rf"])
    for key, spec in WINDOWS.items():
        groups = []
        for chunk in np.array_split(g.columns.to_numpy(), 12):
            groups.append(slopes(stock[chunk], spy, spec).loc["2013":])
        raw_beta = pd.concat(groups, axis=1).reindex(columns=g.columns)
        assert np.isfinite(raw_beta.stack().dropna()).all()
        raw_beta.to_pickle(L / f"beta_{key}.pkl")
        print(key, "months", len(f["formation"]), "rows", raw_beta.shape, flush=True)
    pd.to_pickle(f, L / "panel.pkl")
    print("Calendar", g.index[0], g.index[-1], "first fill", f["fills"][0])


if __name__ == "__main__":
    prepare()
