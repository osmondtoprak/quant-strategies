"""Verify the tracked research offline, without provider files, trading code or network."""

from pathlib import Path
from hashlib import sha256
import json
import math
import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent
CUT = pd.Timestamp('2024-12-15')
CASES = [10, 21, 42]
NEAR = [19, 20, 22, 23]
COSTS = [10, 20]
YEARS = [2008, 2018, 2020]
COUNTS = {}


def csv(name, **kwargs):
    return pd.read_csv(D / name, **kwargs)


def equal(a, b, tol=2e-9):
    np.testing.assert_allclose(a, b, rtol=0, atol=tol, equal_nan=True)


def paper():
    x = csv('paper_months.csv', parse_dates=['month_end'])
    t = csv('paper_regressions.csv')
    assert x.month_end.tolist() == list(pd.date_range('1990-01-31', '2007-12-31', freq='ME'))
    assert t.months.tolist() == [1, 3, 6, 9, 12, 15, 18, 24]
    equal(x.premium, x.iv - x.rv)
    for r in t.itertuples():
        h = r.months
        y = x.excess.rolling(h).mean().iloc[h:].to_numpy()
        v = x.premium.iloc[:-h].to_numpy()
        n = len(y)
        assert n == r.n == len(x) - h
        z = v - v.mean()
        b = (z @ (y - y.mean())) / (z @ z)
        a = y.mean() - b * v.mean()
        r2 = 1 - np.var(y - a - b * v, ddof=2) / np.var(y, ddof=1)
        # Scalar reverse-regression sandwich for the slope with intercept.
        past = x.premium.rolling(h).mean().shift(1).iloc[h:].to_numpy()
        shock = x.excess.iloc[h:].to_numpy() - x.excess.mean()
        robust = b * (z @ z) / np.linalg.norm((past - v.mean()) * shock)
        equal([b, a, 100 * r2, robust], [r.slope, r.constant, r.adj_r2_pct, r.hodrick_t])
    COUNTS['paper_horizons'] = len(t)


def refit(positions, results):
    design = csv('design.csv.gz', parse_dates=['signal', 'fill', 'end21', 'end63'])
    assert design.signal.dt.to_period('M').tolist() == list(
        pd.period_range('1993-04', '2024-11', freq='M')
    )
    assert (design.signal < design.fill).all() and design.fill.max() < CUT
    assert design.spread.isna().equals(design.signal < pd.Timestamp('2013-10-01'))
    for h in [21, 63]:
        assert design[f'end{h}'].dropna().max() < CUT
        assert design[f'end{h}'].isna().equals(design[f'y{h}'].isna())
    f = csv(
        'forecasts.csv', parse_dates=['signal', 'fill', 'end', 'last_train_signal', 'latest_known_end']
    )
    assert not f.duplicated(['strategy', 'signal']).any()
    assert f.latest_known_end.le(f.signal).all() and f.fill.gt(f.signal).all()
    assert f.end.dropna().max() < CUT and f.fill.max() < CUT
    assert len(f) == 4200 and f.strategy.nunique() == 30
    comparisons = {}
    largest = 0.0
    for s in results[results.bps == 10].itertuples():
        key = s.strategy
        matched = s.scope == 'matched'
        x = design[design.signal >= pd.Timestamp('2013-10-01' if matched else '1993-04-01')]
        use = x.signal >= pd.Timestamp('2017-12-01' if matched else '2007-12-01')
        actual = positions[key].dropna()
        assert pd.DatetimeIndex(x.fill[use]).equals(actual.index)
        if s.model in ('cash', 'buy_hold'):
            assert actual.eq(int(s.model == 'buy_hold')).all()
            continue
        pred = f[f.strategy == key].reset_index(drop=True)
        comparisons[key] = pred
        assert pred.signal.tolist() == x.signal[use].tolist()
        assert pred.fill.tolist() == actual.index.tolist() and pred.hold.tolist() == actual.tolist()
        target = x[f'y{s.h}'].to_numpy()
        release = x[f'end{s.h}'].to_numpy()
        equal(pred.actual.to_numpy(), target[use])
        np.testing.assert_array_equal(pred.end.to_numpy(), release[use])
        factors = {'premium': x.iv - x[f'rv{s.rv}'], 'spread': x.spread, 'vix': np.sqrt(x.iv * 12)}
        columns = {'premium': ['premium'], 'curve': ['premium', 'spread'], 'fear': ['vix'], 'mean': []}[
            s.model
        ]
        for col in columns:
            equal(factors[col][use].to_numpy(), pred[col])
        X = np.column_stack([np.ones(len(x))] + [factors[col].to_numpy() for col in columns])
        coefficients = []
        for i, r in zip(np.flatnonzero(use), pred.itertuples(), strict=True):
            known = np.flatnonzero(release <= r.signal.to_datetime64())
            assert len(known) == r.n >= 36 and known[-1] < i
            assert release[known[-1]] == r.latest_known_end.to_datetime64()
            assert x.signal.iloc[known[-1]] == r.last_train_signal
            # Center training features and solve the normal equations independently.
            a = X[known, 1:]
            y = target[known]
            mean = a.mean(axis=0)
            z = a - mean
            beta = np.linalg.solve(z.T @ z, z.T @ (y - y.mean())) if columns else np.empty(0)
            k = y.mean() - mean @ beta
            coefficients.append(np.r_[k, beta])
            yhat = k + X[i, 1:] @ beta
            assert r.hold == int(yhat > 0)
            largest = max(largest, abs(yhat - r.forecast))
        equal(coefficients, pred[['constant'] + [c + '_beta' for c in columns]].to_numpy())
    assert largest < 2e-9 and len(comparisons) == 30
    COUNTS.update(monthly_fits=len(f), max_forecast_error=largest)
    return comparisons


def prediction_tests(fits, results):
    data = csv('predictive_tests.csv')
    stats = results[results.bps.eq(10)].set_index('strategy')
    assert len(data) == 18
    for r in data.itertuples():
        ref = f'{r.scope}_{r.reference}_{r.h}_{r.rv if r.reference=="premium" else 21}'
        alt = f'{r.scope}_{r.alternative}_{r.h}_{r.rv}'
        p, q = fits[ref], fits[alt]
        assert p[['signal', 'n', 'end', 'actual']].equals(q[['signal', 'n', 'end', 'actual']])
        assert len(p) == r.decisions and p.hold.ne(q.hold).sum() == r.changed_months
        y = p.actual.dropna()
        u = p.forecast.loc[y.index]
        v = q.forecast.loc[y.index]
        a = (y - u).to_numpy()
        b = (y - v).to_numpy()
        assert len(y) == r.n
        equal([r.mse_ref, r.mse_alt, r.oos_r2], [a @ a / len(a), b @ b / len(b), 1 - (b @ b) / (a @ a)])
        equal(
            [r.delta_sharpe, r.delta_cagr],
            [stats.loc[alt, k] - stats.loc[ref, k] for k in ['sharpe', 'cagr']],
        )
        # Equivalent loss expression and Bartlett standard error by convolution.
        loss = 2 * a * (v - u).to_numpy()
        span = 1 + r.h // 21
        smoothed = np.convolve(loss - loss.mean(), np.ones(span))
        z = loss.sum() * np.sqrt(span / (smoothed @ smoothed))
        equal([r.cw_t, r.p_one_sided], [z, math.erfc(z / np.sqrt(2)) / 2])
    for _, rows in data.groupby(['scope', 'alternative']):
        assert len(rows) == 6
        level = 0
        for i, r in enumerate(rows.sort_values('p_one_sided').itertuples()):
            level = min(1, max(level, (6 - i) * r.p_one_sided))
            equal(level, r.p_holm)
            assert r.convincing == bool(r.oos_r2 > 0 and level < 0.05 and r.delta_sharpe > 0)
    COUNTS['forecast_tests'] = len(data)


def books(positions, results, stress):
    net = csv('daily_net.csv.gz', index_col=0, parse_dates=True)
    fees = csv('daily_cost.csv.gz', index_col=0, parse_dates=True)
    monthly = csv('monthly.csv', index_col=0)
    assert net.index.equals(fees.index) and net.columns.equals(fees.columns)
    assert net.index.is_unique and net.index.is_monotonic_increasing
    assert net.index.max() == pd.Timestamp('2024-12-13') and net.index.max() < CUT
    assert set(positions) == set(results.strategy) and len(positions.columns) == 34
    assert len(results) == 68 and len(stress) == 204
    assert set(results.bps) == set(COSTS) and set(stress.year) == set(YEARS)
    assert not stress.duplicated(['year', 'strategy', 'bps']).any()
    total = 0
    for r in results.itertuples():
        key = r.strategy + '_' + str(r.bps)
        v = net[key].dropna()
        charged = fees[key].dropna()
        assert v.index.equals(charged.index) and len(v) == r.sessions
        assert v.index.equals(net.loc[r.start : r.end].index)
        shares = positions[r.strategy].dropna()
        assert v.index[0] == shares.index[0] and v.index[-1] > shares.index[-1]
        # The first day earns the prior cash position for every portfolio.
        spy = r.scope + '_buy_hold_63_21_10'
        cash = net.loc[v.index, r.scope + '_cash_63_21_10'].to_numpy()
        market = (net.loc[v.index, spy] + fees.loc[v.index, spy]).to_numpy()
        pos = shares.reindex(v.index).ffill().to_numpy(copy=True)
        pos[-1] = 0
        prior = np.r_[0, pos[:-1]]
        before = np.where(prior == 1, market, cash)
        delta = pos - prior
        rate = r.bps / 10000
        charge = (1 + before) * np.where(delta > 0, rate / (1 + rate), np.where(delta < 0, rate, 0))
        equal(charged, charge, 1e-13)
        equal(v, before - charge, 1e-13)
        equal([r.sides, r.exposure, r.cost_sum], [np.sum(np.abs(delta)), np.mean(prior), charge.sum()])
        m = v.groupby(v.index.strftime('%Y-%m')).apply(lambda u: math.prod(1 + u) - 1)
        assert m.index.equals(monthly[key].dropna().index)
        equal(m, monthly[key].dropna())
        years = stress[(stress.strategy == r.strategy) & (stress.bps == r.bps)]
        assert len(years) == 3
        for record in [r] + list(years.itertuples()):
            idx = np.ones(len(v), dtype=bool)
            if hasattr(record, 'year'):
                idx = v.index.year == record.year
                assert record.available == bool(idx.any())
                if not idx.any():
                    assert r.scope == 'matched' and record.year == 2008 and np.isnan(record.net)
                    continue
            active = v[idx]
            excess = active.to_numpy() - cash[idx]
            path = np.r_[1, np.exp(np.log1p(active).cumsum())]
            dd = np.min(path / np.maximum.accumulate(path)) - 1
            complete = m.loc[active.index[0].strftime('%Y-%m') : active.index[-1].strftime('%Y-%m')]
            complete = complete.loc[:'2024-11']
            assert len(complete) == record.months and len(active) == record.sessions
            t = complete.mean() * np.sqrt(len(complete)) / complete.std()
            years_n = (active.index[-1] - active.index[0]).days / 365.2425
            equal(
                [record.net, record.maxdd, record.cagr, record.monthly_t, record.vol],
                [path[-1] - 1, dd, path[-1] ** (1 / years_n) - 1, t, np.sqrt(252) * active.std()],
            )
            if r.model != 'cash':
                equal(
                    [record.sharpe, record.excess_sharpe],
                    [
                        np.sqrt(252) * active.mean() / active.std(),
                        np.sqrt(252) * excess.mean() / excess.std(ddof=1),
                    ],
                )
            assert str(active.idxmin().date()) == record.worst_date
            equal(record.worst_day, active.min())
        total += len(v)
    for (ref, alt, bps), group in csv('episodes.csv').groupby(['reference', 'alternative', 'bps']):
        ref, alt = ref + '_' + str(bps), alt + '_' + str(bps)
        ratio = (1 + net[alt]).prod() / (1 + net[ref]).prod()
        equal(ratio, (group.relative_return + 1).prod())
    COUNTS.update(accounts=len(results), account_days=total, crisis_records=len(stress))


def gate(results, stress):
    g = json.loads((D / 'gate.json').read_text())
    assert g['plan_sha256'] == sha256((D / 'protocol.md').read_bytes()).hexdigest()
    assert g['first_locked'] == '2024-12-15' and g['last_dev'] == '2024-12-13'
    checks = csv('checks.csv').set_index('case')
    used = []

    def test(family, name, value, limit=0, strict=True):
        c = checks.loc[name]
        assert c.family == family and c.operator == ('>' if strict else '>=')
        equal([c.value, c.threshold], [value, limit])
        assert c.passed == bool(value > limit if strict else value >= limit)
        used.append(name)

    book = results.set_index(['strategy', 'bps'])
    yearly = stress.set_index(['strategy', 'bps', 'year'])
    assert checks.index.is_unique and book.index.is_unique and yearly.index.is_unique
    primary = 'long_premium_63_21'
    sharpe = book.loc[(primary, 10), 'sharpe']
    test('primary', primary, sharpe)
    for w in NEAR:
        k = 'long_premium_63_' + str(w)
        test('primary', k, book.loc[(k, 10), 'sharpe'], sharpe / 2, False)
    for family, s in [('primary', 'long_premium'), ('extension', 'matched_curve')]:
        for h in [21, 63]:
            for w in CASES:
                for fee in COSTS:
                    k = f'{s}_{h}_{w}'
                    test(family, f'{k}_{fee}_period', book.loc[(k, fee), 'net'])
                    for year in YEARS:
                        if year == 2008 and family == 'extension':
                            continue
                        test(family, f'{k}_{fee}_{year}', yearly.loc[(k, fee, year), 'net'])
        assert g[family] == bool(checks[checks.family.eq(family)].passed.all())
    assert len(set(used)) == len(checks) == 89
    assert not checks.passed.all() and not g['allow_holdout'] and not g['holdout_opened']
    COUNTS.update(gate_checks=len(checks), gate_failures=int((~checks.passed).sum()), holdout='closed')


def main():
    if not __debug__:
        raise RuntimeError('Enable assertions')
    positions = csv('decisions.csv', index_col=0, parse_dates=True)
    results = csv('development.csv')
    stress = csv('crisis.csv')
    paper()
    fits = refit(positions, results)
    prediction_tests(fits, results)
    books(positions, results, stress)
    gate(results, stress)
    print(json.dumps(COUNTS, indent=2))


if __name__ == '__main__':
    main()
