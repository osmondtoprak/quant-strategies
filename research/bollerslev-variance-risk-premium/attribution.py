"""Descriptive only. Reconcile every interval with differing allocations after costs."""

from pathlib import Path
import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent
PAIRS = [
    ('long_buy_hold_63_21', 'long_premium_63_21'),
    ('matched_premium_63_21', 'matched_curve_63_21'),
]


def read(name):
    return pd.read_csv(D / name, index_col=0, parse_dates=True)


def episodes():
    decisions = read('decisions.csv')
    net = read('daily_net.csv.gz')
    costs = read('daily_cost.csv.gz')
    records = []
    for reference, alternative in PAIRS:
        pair = decisions[[reference, alternative]].dropna()
        diff = pair[reference].ne(pair[alternative])
        # A run begins just before the first departing fill, ends just after the
        # reconverging fill. The departing day's market mark belongs to the old
        # shared holding. Remove it and keep both sets of trading expenses.
        starts = pair.index[diff & ~diff.shift(fill_value=False)]
        ends = pair.index[~diff & diff.shift(fill_value=False)]
        assert not diff.iloc[-1] and len(starts) == len(ends)
        for fee in [10, 20]:
            ids = [f'{k}_{fee}' for k in (reference, alternative)]
            daily = net[ids].dropna()
            charges = costs[ids].loc[daily.index]
            relative = 1.0
            for start, end in zip(starts, ends, strict=True):
                assert start < end and pair.loc[start:end].iloc[:-1].nunique().max() == 1
                common = 1 + daily.loc[start] + charges.loc[start]
                assert np.ptp(common) < 1e-12
                u, v = ((1 + daily.loc[start:end]).prod() / common).to_numpy()
                relative *= v / u
                records.append(
                    dict(
                        reference=reference,
                        alternative=alternative,
                        bps=fee,
                        departure=start.date(),
                        rejoin=end.date(),
                        sessions=len(daily.loc[start:end]) - 1,
                        reference_holds='SPY' if pair.loc[start, reference] else 'cash',
                        alternative_holds='SPY' if pair.loc[start, alternative] else 'cash',
                        reference_net=u - 1,
                        alternative_net=v - 1,
                        net_difference=v - u,
                        relative_return=v / u - 1,
                    )
                )
            full = (1 + daily).prod()
            assert np.isclose(relative, full.iloc[1] / full.iloc[0], atol=1e-12, rtol=0)
    return pd.DataFrame(records)


def paired_evidence():
    """Exploratory circular block bootstrap of complete paired net months.

    Calendar-aligned blocks, six consecutive months per block. This is descriptive
    uncertainty, not a second optimization step, change of rules or formal gate.
    """
    monthly = pd.read_csv(D / 'monthly.csv', index_col='month')
    rows = []
    for ref, alt in PAIRS:
        for bps in [10, 20]:
            pair = monthly.loc[:'2024-11', [f'{k}_{bps}' for k in (ref, alt)]].dropna()
            active = np.diff(pair.to_numpy(), axis=1).ravel()
            n = len(active)
            block = 6
            seed = 200911
            rng = np.random.default_rng(seed)
            starts = rng.integers(0, n, (20000, (n + block - 1) // block))
            ix = (starts[..., None] + np.arange(block)) % n
            dist = active[ix.reshape(len(starts), -1)[:, :n]].mean(axis=1)
            lo, hi = np.quantile(dist, [0.025, 0.975])
            rows.append(
                dict(
                    reference=ref,
                    alternative=alt,
                    bps=bps,
                    months=n,
                    block=block,
                    draws=len(starts),
                    seed=seed,
                    first=pair.index[0],
                    last=pair.index[-1],
                    mean_monthly_difference=active.mean(),
                    lower95=lo,
                    upper95=hi,
                )
            )
    return pd.DataFrame(rows)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    intervals = episodes()
    intervals.to_csv(D / 'episodes.csv', index=False)
    bands = paired_evidence()
    bands.to_csv(D / 'paired_months.csv', index=False)
    print(intervals[intervals.bps.eq(10)].round(5).to_string(index=False))
    print(bands.round(6).to_string(index=False))
