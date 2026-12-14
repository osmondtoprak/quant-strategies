"""Reconstruct Eq. 16 and Eq. 17 from formation information only."""

import numpy as np
import pandas as pd
from scipy.stats import rankdata

NEAR = ("half", "double", "shrink50", "shrink80")
ATTACKS = NEAR + ("sectorBeta", "sectorDollar", "doubleCost", "drop5")
AUX = ("admission", "spells", "history", "desk", "spyHedge", "capSample", "dropCap5")
CASES = ("base",) + ATTACKS + AUX


def unit(b, remove=None):
    """Rank in increasing order, subtract the midpoint, then scale halves separately."""
    centered = rankdata(b, method="average") - (len(b) + 1) * 0.5
    l = np.maximum(-centered, 0.0)
    h = np.maximum(centered, 0.0)
    dropped = []
    if remove is not None:
        for part in (l, h):
            indices = np.flatnonzero(part > 0)
            assert len(indices) > 5
            scores = part if isinstance(remove, str) else remove
            choice = indices[np.argsort(-scores[indices], kind="stable")[:5]]
            dropped.extend(choice.tolist())
            part[choice] = 0.0
    assert l.sum() > 0 and h.sum() > 0
    l /= l.sum()
    h /= h.sum()
    bl, bh = l @ b, h @ b
    assert bl > 0 and bh > 0
    return l / bl - h / bh, dropped


def make_weights(b, sectors, case, cap=None):
    dropped = []
    if case in ("sectorBeta", "sectorDollar"):
        w = np.zeros(len(b))
        groups = []
        for sector in np.unique(sectors):
            i = np.flatnonzero(sectors == sector)
            if len(i) < 2 or np.ptp(b[i]) == 0:
                continue
            groups.append(i)
            w[i] = unit(b[i])[0]
        assert len(groups) > 0
        w /= len(groups)
        if case == "sectorDollar":
            # Remove the projection on sector dummies, then the residual market beta.
            v = np.zeros_like(w)
            for idx in groups:
                w[idx] -= w[idx].mean()
                v[idx] = b[idx] - b[idx].mean()
            w -= v * ((w @ b) / (v @ b))
            denom = w.clip(min=0) @ b
            assert denom > 0
            w /= denom
    else:
        strip = "weight" if case == "drop5" else cap if case == "dropCap5" else None
        w, dropped = unit(b, strip)
    assert np.allclose([w.clip(min=0) @ b, w.clip(max=0) @ b], [1, -1], atol=2e-12, rtol=0)
    if case == "desk":
        w /= np.abs(w).sum()
    return w, dropped


def plan(panel, u, case, raw):
    names = panel["returns"].columns
    is_cap = case in ["capSample", "dropCap5"]
    member = panel["membership"][u].get(case, panel["membership"][u]["base"])
    dates = panel["formation"]
    if is_cap:
        dates = dates[dates >= "2020-01-01"]
    wts = {"shrink50": 0.5, "shrink80": 0.8}
    share = wts.get(case, 0.6)
    s = raw.loc[dates] * share + (1 - share)
    eligible = s.notna() & panel["live"].loc[dates] & member.loc[dates]
    if is_cap:
        eligible &= panel["cap"].loc[dates].gt(0)
    beta = s.where(eligible)
    weights = pd.DataFrame(0.0, index=dates, columns=names)
    records = []
    details = []
    labels = panel["labels"].reindex(names).fillna("Former").to_numpy()
    times = panel["returns"].index
    unique = np.unique(labels)
    for t, dt in enumerate(dates):
        loc = np.flatnonzero(eligible.iloc[t].to_numpy())
        b = beta.iloc[t].to_numpy()[loc]
        size = panel["cap"].loc[dt].to_numpy()[loc] if is_cap else None
        assert len(loc) >= 6
        w, removed = make_weights(b, labels[loc], case, size)
        weights.iloc[t, loc] = w
        pos = w.clip(min=0)
        neg = w.clip(max=0)
        fill = times[times.get_loc(dt) + 1]
        assert fill.to_period("M") == dt.to_period("M") + 1
        sector_idx = [np.flatnonzero(labels[loc] == g) for g in unique]
        db = max(abs(w[i].sum()) for i in sector_idx)
        bb = max(abs(w[i] @ b[i]) for i in sector_idx)
        if case == "sectorBeta":
            assert bb < 1e-11
        if case == "sectorDollar":
            assert db < 1e-11
        records.append(
            dict(
                month=fill.strftime("%Y-%m"),
                signal=dt.date(),
                fill=fill.date(),
                eligible=len(loc),
                long_names=int((w > 0).sum()),
                short_names=int((w < 0).sum()),
                low_beta=(pos @ b) / pos.sum(),
                high_beta=(neg @ b) / neg.sum(),
                long_gross=pos.sum(),
                short_gross=-neg.sum(),
                gross=np.abs(w).sum(),
                target_long=pos @ b,
                target_short=neg @ b,
                target_net=w @ b,
                max_sector_dollars=db,
                max_sector_beta=bb,
            )
        )
        if removed:
            assert len(removed) == 10 and np.count_nonzero(w) == 2 * (len(b) // 2 - 5)
            untrimmed = unit(b)[0]
            for n, j in enumerate(removed):
                details.append(
                    dict(
                        universe=u,
                        case=case,
                        signal=dt.date(),
                        fill=fill.date(),
                        side="long" if n < 5 else "short",
                        symbol=names[loc[j]],
                        absolute_weight=abs(untrimmed[j]),
                        removed_rank=1 + n % 5,
                    )
                )
    return weights, beta, pd.DataFrame(records).set_index("month"), details, share
