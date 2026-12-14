"""Independent signal checks by SVD, direct least squares and the copied estimator."""

import ast
import numpy as np
import pandas as pd
from data import D, L, TRADE, STOP, digest, panel


def copied():
    # Only definitions needed for the fit. The unbounded CLI is never run.
    tree = ast.parse((D / "upstream.py").read_text())
    nodes = [
        n
        for n in tree.body
        if isinstance(n, ast.Assign) or (isinstance(n, ast.FunctionDef) and n.name == "s_scores")
    ]
    env = dict(np=np)
    exec(compile(ast.Module(nodes, type_ignores=[]), "copied-scores", "exec"), env)
    return env["s_scores"]


def equal(a, b, atol=1e-8):
    a, b = np.asarray(a), np.asarray(b)
    if not np.allclose(a, b, atol=atol, rtol=0, equal_nan=True):
        np.testing.assert_allclose(a, b, atol=atol, rtol=0, equal_nan=True)
    return np.nanmax(abs(a - b), initial=0.0)


def reference_ou(res):
    # Different from the centered, scalar formula. Batch solve 2 by 2 normal equations.
    x = np.cumsum(res, axis=0).T
    design = np.stack([np.ones_like(x[:, :-1]), x[:, :-1]], axis=-1)
    y = x[:, 1:, None]
    tr = design.transpose(0, 2, 1)
    coeff = np.linalg.solve(tr @ design, tr @ y)
    a, b = coeff[:, :, 0].T
    innovation = (y - design @ coeff).squeeze(-1)
    kappa = -252 * np.log(np.where(b > 0, b, np.nan))
    v = innovation.var(axis=1)
    yes = (kappa > 8.4) & (v > 1e-18)
    mean = np.where(yes, a / (1 - b), np.nan)
    dev = np.sqrt(np.where(yes, v / (1.0 - b * b), np.nan))
    score = (x[:, -1] - mean + np.nanmean(mean)) / dev
    return np.vstack([score, kappa, mean, dev, b, a])


def sector_regression(stocks, factors):
    # Every stock has a different regressor, with duplicates allowed.
    xx = np.stack([np.ones_like(factors.T), factors.T], axis=-1)
    yy = stocks.T[:, :, None]
    tr = xx.transpose(0, 2, 1)
    coef = np.linalg.solve(tr @ xx, tr @ yy)
    return (yy - xx @ coef)[:, :, 0].T, coef[:, 1, 0]


def main():
    rec, p, live, ret, rf = panel()
    assert ret.index.max() < pd.Timestamp(STOP)
    indices = np.asarray([rec.ticker.tolist().index(s) for s in rec.fund.iloc[:65]])
    params = np.load(L / "fits.npy", mmap_mode="r", allow_pickle=False)
    hedge_map = np.load(L / "factor_hedges.npy", mmap_mode="r", allow_pickle=False)
    days = pd.read_csv(D / "estimation_days.csv", index_col="signal", parse_dates=True)
    reference = copied()
    start = ret.index.searchsorted(TRADE) - 1
    assert ret.index[start:].equals(days.index)
    stocks = p.to_numpy()
    active = live.to_numpy()
    result = []
    for i, dt in enumerate(days.index):
        ix = i + start
        a = stocks[ix - 252 : ix + 1]
        obs = np.flatnonzero(np.isfinite(a[:, :65]).all(0) & active[ix - 252 : ix + 1, :65].all(0))
        assert len(obs) == days.iloc[i].eligible
        rr = a[1:] / a[:-1] - 1
        g = rr[:, obs]
        sd = g.std(0, ddof=1)
        z = (g - g.mean(0)) / sd
        _, singular, vh = np.linalg.svd(z, full_matrices=False)
        shares = np.cumsum(singular**2) / np.sum(singular**2)
        n55 = (shares < 0.55).sum() + 1
        assert n55 == days.iloc[i].count_55
        err = dict(
            date=dt.date(), eligible=len(obs), share_15=equal(shares[14], days.iloc[i].explained_15)
        )
        for n in [60, 120]:
            y = g[-n:]
            x = rr[-n:, indices[obs]]
            raw, coef, eligible = reference(y, x)
            residual, etf_beta = sector_regression(y, x)
            base = 0 if n == 60 else 2
            etf = params[i, base][:, obs]
            err["copied_" + str(n)] = equal(raw, etf[0])
            assert np.array_equal(eligible, np.isfinite(etf[0]))
            err["sector_beta_" + str(n)] = max(equal(etf[1], coef), equal(etf[1], etf_beta))
            err["sector_ou_" + str(n)] = equal(etf[[0, 2, 3, 4, 5, 6]], reference_ou(residual))
            m = np.column_stack([np.ones(n), rr[-n:, -1]])
            beta = np.linalg.lstsq(m, y, rcond=None)[0][1]
            for count, im in [(15, base + 1)] + ([(n55, 4)] if n == 60 else []):
                q = vh[:count].T / sd[:, None]
                mat = np.column_stack([np.ones(n), y @ q])
                slope = np.linalg.lstsq(mat, y, rcond=None)[0]
                e = y - mat @ slope
                prefix = "pca_" + str(n) if im != 4 else "adaptive"
                out = params[i, im][:, obs]
                err[prefix + "_ou"] = equal(out[[0, 2, 3, 4, 5, 6]], reference_ou(e))
                err[prefix + "_hedge"] = equal(out[1], beta)
                if n == 60 and count == 15:
                    err["hedge_map"] = equal(hedge_map[i][np.ix_(obs, obs)], -q @ slope[1:])
        missing = np.ones(65, bool)
        missing[obs] = False
        assert np.isnan(params[i, :, :, missing]).all()
        result.append(err)
        if i % 1500 == 0:
            print("verified", i, dt.date(), flush=True)
    df = pd.DataFrame(result)
    df.to_csv(L / "signal_errors.csv", index=False)
    summary = pd.DataFrame(
        [
            dict(
                test=k,
                dates=len(df),
                fits=int(df.eligible.sum()),
                max_abs_error=df[k].max(),
                date_at_max=df.at[df[k].idxmax(), "date"],
            )
            for k in df.columns[2:]
        ]
    )
    summary.to_csv(D / "fit_checks.csv", index=False)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
