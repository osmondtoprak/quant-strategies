"""Rebuild the design and replay the ledgers from bounded local files.

Does not import the strategy, source transformation, regression or execution code.
Use verify.py for an offline review without provider files.
"""

from hashlib import sha256
from pathlib import Path
import math
import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent
L = D / 'local'
END = pd.Timestamp('2024-12-15')
WINDOWS = [10, 19, 20, 21, 22, 23, 42]


def read_sources(stage):
    fields = {}
    limit = pd.Timestamp('2008-01-01') if stage == 'paper' else END
    for meta in pd.read_csv(D / f'{stage}_inputs.csv').itertuples():
        path = L / stage / (meta.name + '.csv')
        assert sha256(path.read_bytes()).hexdigest() == meta.sha256
        raw = pd.read_csv(path, index_col='date', parse_dates=True)[meta.name]
        assert raw.index.is_monotonic_increasing and raw.index.is_unique
        assert len(raw) == meta.n and raw.index.max() < limit
        assert all(np.isfinite(raw)) and raw.index.min() >= pd.Timestamp(meta.start)
        fields[meta.name] = raw
    return fields


def accrued(days, bills):
    # Accrual ending on day i uses the rate known by the close of i-2.
    ii = bills.index.searchsorted(days[:-2], side='right') - 1
    assert ii.min() >= 0 and (bills.index[ii] < days[1:-1]).all()
    gaps = (days[2:] - days[1:-1]).days.to_numpy()
    price = 1 - bills.to_numpy()[ii] * 91 / 36000
    return np.r_[np.nan, np.nan, price ** (-gaps / 91)]


def old_period():
    src = read_sources('paper')
    price = src['GSPC']
    cal = price.index
    daily = np.log(price / price.shift(1)).to_numpy()
    income = np.log(accrued(cal, src['DTB3']))
    tr = L / 'paper/SP500TR.csv'
    total = pd.read_csv(D / 'paper_total_return.csv')
    assert total.SP500TR_sha256.eq(sha256(tr.read_bytes()).hexdigest()).all()
    tr = pd.read_csv(tr, index_col='date', parse_dates=True).SP500TR
    assert tr.index.equals(cal)
    daily_tr = np.log(tr / tr.shift(1)).to_numpy()
    months = pd.read_csv(D / 'paper_months.csv', parse_dates=['month_end'])
    diffs = []
    y = []
    for row in months.itertuples():
        ix = np.flatnonzero(cal.to_period('M') == row.month_end.to_period('M'))
        iv = src['VIX'].at[cal[ix[-1]]] ** 2 / 12
        rv = daily[ix] @ daily[ix] * 10000
        target = 1200 * (daily[ix].sum() - income[ix].sum())
        y.append(1200 * (daily_tr[ix].sum() - income[ix].sum()))
        diffs.extend([iv - row.iv, rv - row.rv, target - row.excess, iv - rv - row.premium])
    for m in total.itertuples():
        future = [np.mean(y[i + 1 : i + 1 + m.months]) for i in range(len(y) - m.months)]
        b, a = np.polyfit(months.premium.iloc[: -m.months], future, 1)
        diffs.extend([m.slope - b, m.constant - a, m.avg_excess - np.mean(y)])
    peak = max(np.abs(diffs))
    assert peak < 1e-8
    return dict(
        check='Source monthly values and total-return sensitivity',
        observations=len(diffs),
        max_error=peak,
        limit=1e-8,
    )


def design(src):
    # Construct each label directly from its two endpoint prices and the T-bill
    # growth factors in that interval, independent of the production cumsum.
    px = src['SPY'].to_numpy()
    cal = src['SPY'].index
    income = accrued(cal, src['DTB3'])
    months = cal.to_period('M')
    signals = np.flatnonzero(months[1:] != months[:-1])
    out = []
    for i in signals:
        t = cal[i]
        if t < pd.Timestamp('1993-04-01'):
            continue
        row = dict(signal=t, fill=cal[i + 1], iv=src['VIX'].at[t] ** 2 / 12)
        if t >= pd.Timestamp('2013-10-01'):
            row['spread'] = src['VIX3M'].at[t] - src['VIX9D'].at[t]
        for w in WINDOWS:
            assert i >= w
            r = 100 * np.diff(px[i - w : i + 1]) / px[i - w : i]
            row[f'rv{w}'] = 21 * (r @ r) / len(r)
        for h in [21, 63]:
            k = i + 1 + h
            if k < len(cal):
                excess = (px[k] / px[i + 1]) / math.prod(income[i + 2 : k + 1])
                row[f'y{h}'] = math.log(excess) * 25200 / h
                row[f'end{h}'] = cal[k]
        out.append(row)
    x = pd.DataFrame(out)
    assert len(x) == 380 and x.signal.max() == pd.Timestamp('2024-11-29')
    x.to_csv(D / 'design.csv.gz', index=False, compression={'method': 'gzip', 'mtime': 0})
    return income


def replay(src, income):
    # A separate self-financing shares-and-cash account, with one close per
    # session. The marked asset is a total-return SPY unit.
    price = src['SPY']
    cal = price.index
    allocations = pd.read_csv(D / 'decisions.csv', index_col=0, parse_dates=True)
    observed = pd.read_csv(D / 'daily_net.csv.gz', index_col=0, parse_dates=True)
    paid = pd.read_csv(D / 'daily_cost.csv.gz', index_col=0, parse_dates=True)
    assert observed.index.equals(paid.index) and observed.index.max() < END
    rows = []
    for name in allocations:
        changes = allocations[name].dropna().astype(int)
        start = cal.get_loc(changes.index.min())
        target = dict(zip(cal.get_indexer(changes.index), changes, strict=True))
        assert min(target) == start and max(target) < len(price) - 1
        target[len(price) - 1] = 0
        for bps in [10, 20]:
            key = f'{name}_{bps}'
            fee = bps / 10000
            net = observed[key].dropna()
            costs = paid[key].dropna()
            assert net.index.equals(cal[start:]) and costs.index.equals(net.index)
            units = 0.0
            wallet = 1.0
            old_nav = 1.0
            earned = []
            charges = []
            for i, p in enumerate(price.to_numpy()[start:], start):
                wallet *= income[i]
                cost = 0.0
                if i in target:
                    if target[i] and not units:
                        units = wallet / (p * (1 + fee))
                        cost = fee * units * p
                        wallet = 0.0
                    elif not target[i] and units:
                        cost = fee * units * p
                        wallet = units * p - cost
                        units = 0.0
                nav = wallet + units * p
                earned.append(nav / old_nav - 1)
                charges.append(cost / old_nav)
                old_nav = nav
            assert units == 0 and abs(wallet - math.prod(1 + net)) < 1e-10
            errors = max(
                np.abs(net.to_numpy() - earned).max(), np.abs(costs.to_numpy() - charges).max()
            )
            assert errors < 1e-12
            rows.append(dict(check=key, observations=len(net), max_error=errors, limit=1e-12))
    return rows


def main():
    if not __debug__:
        raise RuntimeError('Enable assertions')
    paper = old_period()
    src = read_sources('dev')
    income = design(src)
    checks = pd.DataFrame([paper] + replay(src, income))
    assert len(checks) == 69
    checks.to_csv(D / 'source_audit.csv', index=False)
    print('Source checks', checks.iloc[0].to_dict())
    print(
        'Replayed accounts',
        len(checks) - 1,
        'daily rows',
        checks.observations.iloc[1:].sum(),
        'worst net or fee error',
        checks.max_error.iloc[1:].max(),
    )


if __name__ == '__main__':
    main()
