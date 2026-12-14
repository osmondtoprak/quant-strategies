"""Calendar-time signals from trailing returns only. No price request or execution."""

import numpy as np
import pandas as pd
from data import D, L, STOP, TRADE, digest, panel
from time import monotonic

N = 65
PCA_K = 15
HISTORY = 252
THRESHOLD = 252 / 30
B_LIMIT = np.exp(-THRESHOLD / 252.0)
WINDOWS = (60, 120)
KEYS = ("ETF60", "PCA60", "ETF120", "PCA120", "P55")
FIELDS = ("score", "hedge", "kappa", "mean", "sigma", "lag", "intercept")


def asset_indices(directory):
    assert directory.ticker.iloc[-1] == "SPY"
    assert directory.asset.iloc[:N].eq("stock").all()
    etfs = directory[directory.asset == "sector"].ticker.tolist()
    assert directory.ticker.iloc[N:-1].tolist() == etfs
    sector = np.array([etfs.index(k) for k in directory.fund.iloc[:N]])
    return sector


def ou(errors):
    """Fit consecutive observations of X1,...,Xn. X0 is outside the Appendix A regression."""
    path = np.cumsum(errors, axis=0)
    x, y = path[:-1], path[1:]
    xm, ym = x.mean(axis=0), y.mean(axis=0)
    den = np.sum((x - xm) ** 2, axis=0)
    b = np.sum((x - xm) * (y - ym), axis=0) / np.where(den > 1e-18, den, np.nan)
    a = ym - b * xm
    innov = y - x * b - a
    var = np.mean(innov**2, axis=0)
    accepted = np.isfinite(b) & (b > 0) & (b < B_LIMIT) & (var > 1e-18)
    valid = (b > 0) & np.isfinite(b)
    k = np.full_like(b, np.nan)
    k[valid] = -252.0 * np.log(b[valid])
    m = np.full_like(b, np.nan)
    sigma = np.full_like(b, np.nan)
    score = np.full_like(b, np.nan)
    if accepted.any():
        m[accepted] = a[accepted] / (1.0 - b[accepted])
        sigma[accepted] = np.sqrt(var[accepted] / (1.0 - b[accepted] ** 2))
        score[accepted] = (m[accepted].mean() - m[accepted]) / sigma[accepted]
    assert np.max(np.abs(path[-1]), initial=0.0) < 1e-9
    assert (k[accepted] > THRESHOLD).all()
    return score, k, m, sigma, b, a


def simple(y, design):
    ss = np.sum(design * design, axis=0)
    assert np.all(ss > 1e-16)
    return np.sum(design * y, axis=0) / ss


def projection(y, F):
    # QR projection with an intercept through centering. Coefficients map exposures back to shares.
    centered = F - F.mean(axis=0)
    basis, upper = np.linalg.qr(centered, mode="reduced")
    assert np.min(np.abs(np.diag(upper))) > 1e-10
    cf = basis.T @ y
    coef = np.linalg.solve(upper, cf)
    errors = y - basis @ cf
    assert np.max(np.abs(centered.T @ errors)) < 1e-9
    return errors, coef


def estimate(block, sector):
    assert block.shape == (252, N + 10)
    keep = np.flatnonzero(np.isfinite(block[:, :N]).all(axis=0))
    y = block[:, keep]
    n = len(keep)
    sd = y.std(0, ddof=1)
    assert n > PCA_K and np.all(sd > 0)
    z = (y - y.mean(axis=0)) / sd
    corr = z.T @ z / (len(y) - 1)
    vals, vec = np.linalg.eigh(corr)
    assert vals.min() > -1e-8 and abs(vals.sum() - n) < 1e-9
    vals = vals[::-1]
    ratio = np.cumsum(vals) / n
    adaptive = int(np.searchsorted(ratio, 0.55) + 1)
    assert ratio[adaptive - 1] >= 0.55 and (adaptive == 1 or ratio[adaptive - 2] < 0.55)
    assert adaptive < 60
    q = vec[:, ::-1][:, : max(adaptive, PCA_K)] / sd[:, None]
    factors = y @ q
    day = {}
    hedge_map = None
    for win in WINDOWS:
        stocks = y[-win:] - y[-win:].mean(axis=0)
        sect = block[-win:, N + sector[keep]]
        ms = block[-win:, -1:]
        assert np.isfinite(sect).all() and np.isfinite(ms).all()
        sect = sect - sect.mean(axis=0)
        ms = ms - ms.mean(axis=0)
        beta_sect = simple(stocks, sect)
        beta_spy = simple(stocks, ms)
        e = stocks - sect * beta_sect
        day[f"ETF{win}"] = (ou(e), beta_sect)
        pca, load = projection(stocks, factors[-win:, :PCA_K])
        day[f"PCA{win}"] = (ou(pca), beta_spy)
        if win == 60:
            hedge_map = -(q[:, :PCA_K] @ load)
            assert np.max(np.abs(stocks + stocks @ hedge_map - pca)) < 1e-10
            alt, _ = projection(stocks, factors[-win:, :adaptive])
            day["P55"] = (ou(alt), beta_spy)
    info = dict(
        eligible=n,
        explained_15=ratio[PCA_K - 1],
        count_55=adaptive,
        explained_55=ratio[adaptive - 1],
        last_retained=vals[PCA_K - 1],
        first_omitted=vals[PCA_K],
    )
    return keep, day, hedge_map, info


def build():
    rec, price, live, r, rf = panel()
    assert r.index[-1] < pd.Timestamp(STOP)
    valid = live & live.shift(fill_value=False)
    clean = r.where(valid).to_numpy()
    sector = asset_indices(rec)
    start = r.index.searchsorted(TRADE) - 1
    dates = r.index[start:]
    shape = (len(dates), len(KEYS), len(FIELDS), N)
    fits = np.full(shape, np.nan)
    mapping = np.lib.format.open_memmap(
        L / "factor_hedges.npy", mode="w+", dtype="float64", shape=(len(dates), N, N)
    )
    rows = []
    before = monotonic()
    for j, t in enumerate(range(start, len(r))):
        keep, daily, hm, info = estimate(clean[t - HISTORY + 1 : t + 1], sector)
        mapping[j].fill(0)
        mapping[j][np.ix_(keep, keep)] = hm
        for im, k in enumerate(KEYS):
            (score, kappa, m, sd, b, a), h = daily[k]
            fits[j, im][:, keep] = np.array([score, h, kappa, m, sd, b, a])
            info[k + "_valid"] = np.isfinite(score).sum()
        rows.append(
            dict(
                signal=dates[j].date(),
                first_return=r.index[t - HISTORY + 1].date(),
                next_close=dates[j + 1].date() if j + 1 < len(dates) else None,
                **info,
            )
        )
        if j % 1000 == 0:
            print(j, dates[j].date(), round(monotonic() - before, 1), "s", flush=True)
    mapping.flush()
    np.save(L / "fits.npy", fits, allow_pickle=False)
    pd.DataFrame(rows).to_csv(D / "estimation_days.csv", index=False)
    # Store a complete cross section for selected diagnostic dates, including rejected fits.
    samples = []
    for day in [
        "1999-12-31",
        "2007-07-31",
        "2007-08-08",
        "2014-12-31",
        "2015-01-02",
        "2020-02-28",
        "2020-03-16",
        "2024-12-10",
    ]:
        t = dates.get_loc(day)
        for im, k in enumerate(KEYS):
            sample = pd.DataFrame(fits[t, im].T, columns=FIELDS)
            sample.insert(0, "stock", rec.ticker.iloc[:N].to_list())
            samples.append(sample.assign(signal=day, model=k))
    pd.concat(samples, ignore_index=True).to_csv(D / "fit_examples.csv", index=False)
    print(
        "Fitted",
        len(dates),
        "signal closes. Latest input",
        dates[-1].date(),
        "in",
        round(monotonic() - before, 1),
        "s",
    )
    print(
        pd.DataFrame(rows)[["eligible", "explained_15", "count_55", "ETF60_valid", "PCA60_valid"]]
        .describe()
        .round(4)
        .to_string()
    )


if __name__ == "__main__":
    build()
