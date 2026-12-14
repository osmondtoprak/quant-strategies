"""Reconcile the previous pre-lock BAB baseline one convention at a time."""

import numpy as np
import pandas as pd
from inputs import D, L, digest, STOP
from panel import WINDOWS, slopes
from formation import plan
from ledger import run, months, metrics

PRIOR = D.parent
CACHE = PRIOR / "local"


def prior_inputs(f):
    assert digest(CACHE / "cash_rate.csv") == digest(L / "cash.csv")
    cols = {}
    for rec in pd.read_csv(PRIOR / "coverage.csv").itertuples():
        s = rec.symbol
        file = CACHE / ("stock_RF.csv" if s == "RF" else s + ".csv")
        if not rec.n:
            assert not file.exists()
            cols[s] = pd.Series(dtype=float, index=pd.DatetimeIndex([]))
            continue
        assert digest(file) == rec.sha256
        px = pd.read_csv(file, index_col=0, parse_dates=True).iloc[:, 0]
        assert px.index.is_unique and px.index.max() < pd.Timestamp(STOP)
        assert len(px) == rec.n
        cols[s] = px
    prior = pd.DataFrame(cols, index=f["rf"].index).pct_change(fill_method=None)
    excess = prior.sub(f["rf"], axis=0)
    pd.testing.assert_frame_equal(excess, pd.read_pickle(CACHE / "excess.pkl"), check_exact=True)
    refreshed = f["returns"].copy()
    refreshed["SPY"] = f["market"]
    checks = []
    for sym in prior:
        delta = (prior[sym] - refreshed[sym]).abs()
        assert prior[sym].isna().equals(refreshed[sym].isna())
        checks.append(
            dict(
                symbol=sym,
                compared=delta.count(),
                changed=(delta > 0).sum(),
                changed_gt_1bp=(delta > 0.0001).sum(),
                median_abs_bp=delta.median() * 10000 if delta.count() else None,
                max_abs_bp=delta.max() * 10000,
            )
        )
    pd.DataFrame(checks).to_csv(D / "bridge_inputs.csv", index=False)
    return excess, refreshed.sub(f["rf"], axis=0)


def estimates(x, f):
    market = np.log1p(x.SPY)
    names = f["returns"].columns
    stock = np.log1p(x.reindex(columns=names))
    return pd.concat(
        [
            slopes(stock[part], market, WINDOWS["base"]).loc["2013":]
            for part in np.array_split(names.values, 10)
        ],
        axis=1,
    )


def simulate(f, x, est, synthetic, screen, u):
    facts = dict(f)
    if synthetic:
        facts.update(returns=x.reindex(columns=f["returns"].columns), rf=f["rf"] * 0, market=x.SPY)
    if not screen:
        facts["live"] = pd.DataFrame(True, index=f["returns"].index, columns=f["returns"].columns)
    w, b, t, _, shrink = plan(facts, u, "base", est)
    d, _, _ = run(facts, w, b, est, shrink)
    m = months(d, t, None)
    return metrics(d, m), d, m, w


def main():
    f = pd.read_pickle(L / "panel.pkl")
    old, new = prior_inputs(f)
    orig = estimates(old, f)
    prior_beta = pd.read_pickle(CACHE / "beta1.pkl")
    pd.testing.assert_frame_equal(
        prior_beta,
        orig.loc[prior_beta.index, prior_beta.columns],
        check_names=False,
        rtol=0,
        atol=2e-12,
    )
    fresh = estimates(new, f)
    screened = pd.read_pickle(L / "beta_base.pkl")
    old_m = pd.read_csv(PRIOR / "base_months.csv").set_index("month")
    rows = []
    for u in ["repo65", "sp500"]:
        previous = None
        for k, x, est, syn, screen in [
            ("previous", old, orig, True, False),
            ("refreshed inputs", new, fresh, True, False),
            ("funded account", new, fresh, False, False),
            ("volume screened estimates", new, screened, False, False),
            ("positive volume execution", new, screened, False, True),
        ]:
            a, d, m, w = simulate(f, x, est, syn, screen, u)
            daily_error = monthly_error = None
            if k == "previous":
                hist = pd.read_csv(PRIOR / (u + "_base_daily.csv"), index_col=0, parse_dates=True)
                daily_error = (d.net - hist.net).abs().max()
                monthly_error = (m.net - old_m.loc[old_m.universe == u, "net"]).abs().max()
                assert daily_error < 1e-11 and monthly_error < 1e-11
            if screen:
                hist = pd.read_csv(D / (u + "_daily.csv"), index_col=0, parse_dates=True)
                daily_error = (d.net - hist.net).abs().max()
                monthly_error = (
                    (m.net - pd.read_csv(D / (u + "_monthly.csv"), index_col=0).net).abs().max()
                )
                assert daily_error < 1e-11 and monthly_error < 1e-11
            rows.append(
                dict(
                    universe=u,
                    step=k,
                    cagr=a["cagr"],
                    sharpe=a["sharpe"],
                    dd=a["dd"],
                    t=a["t"],
                    change_cagr_bp=(a["cagr"] - previous[0]) * 1e4 if previous else None,
                    changed_formations=(
                        int((w - previous[1]).abs().max(axis=1).gt(1e-11).sum()) if previous else None
                    ),
                    daily_error=daily_error,
                    monthly_error=monthly_error,
                )
            )
            previous = a["cagr"], w
    out = pd.DataFrame(rows)
    out.to_csv(D / "bridge.csv", index=False)
    print(out.round(7).to_string(index=False))


if __name__ == "__main__":
    main()
