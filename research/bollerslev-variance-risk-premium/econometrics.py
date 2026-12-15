"""OLS and overlap-robust inference, all columns including an intercept."""

import numpy as np


def regress(X, y, lags=0):
    X = np.asarray(X, float)
    if X.ndim == 1:
        X = X[:, None]
    y = np.asarray(y, float)
    assert len(X) == len(y) > lags and np.all(np.isfinite(X)) and np.all(np.isfinite(y))
    X = np.column_stack([np.ones(len(X)), X])
    n, k = X.shape
    assert np.linalg.matrix_rank(X) == k and n > k and y.std() > 0
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ b
    inv = np.linalg.inv(X.T @ X)
    z = X * e[:, None]
    meat = z.T @ z
    for i in range(1, lags + 1):
        term = z[i:].T @ z[:-i]
        meat += (1 - i / (lags + 1)) * (term + term.T)
    cov = inv @ meat @ inv
    adj = 1 - (e @ e) / (n - k) / np.var(y, ddof=1)
    return b, b / np.sqrt(cov.diagonal()), adj


def paper_fit(vrp, monthly, h):
    # All observations t with complete t+1,...,t+h and predictor t.
    a = np.asarray(vrp, float)
    r = np.asarray(monthly, float)
    y = np.lib.stride_tricks.sliding_window_view(r[1:], h).mean(1)
    b, nw, adj = regress(a[:-h], y, h - 1)
    # Hodrick null (reverse regression score), excluding incomplete boundary windows.
    # An h-month average, so a single-period surprise is multiplied by the
    # mean of h available lagged predictors, rather than their sum.
    X = np.column_stack((np.ones(len(a)), a))
    inv = np.linalg.inv(X[:-h].T @ X[:-h])
    lagged = np.lib.stride_tricks.sliding_window_view(X[:-1], h, axis=0).mean(2)
    scores = lagged * (r[h:] - r.mean())[:, None]
    se = np.sqrt(np.diag(inv @ scores.T @ scores @ inv))
    return dict(
        n=len(y), constant=b[0], slope=b[1], hodrick_t=b[1] / se[1], nw_t=nw[1], adj_r2_pct=100 * adj
    )
