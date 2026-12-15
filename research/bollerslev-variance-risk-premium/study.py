"""Compute the locked-out walk-forward study and its predeclared stress tests."""

import json
from scipy.stats import norm
from sources import D, L, CUT, digest
from strategy import (
    WINDOWS,
    HORIZONS,
    CLOCKS,
    NEIGHBORS,
    STRESS,
    COSTS,
    FEATURES,
    code,
    inputs,
    panel,
    predict,
    trade,
    metrics,
    specs,
    pd,
    np,
)
from econometrics import regress


def cw_test(base, extra, y, lag):
    delta = (y - base) ** 2 - (y - extra) ** 2 + (base - extra) ** 2
    # Newey-West standard error for the mean adjusted loss difference.
    z = np.asarray(delta - delta.mean())
    var = z @ z
    for j in range(1, lag + 1):
        var += 2 * (1 - j / (lag + 1)) * (z[j:] @ z[:-j])
    statistic = delta.sum() / np.sqrt(var)
    return statistic, norm.sf(statistic)


def holm(p):
    a = np.asarray(p)
    order = np.argsort(a)
    out = np.empty_like(a)
    out[order] = np.minimum(1, np.maximum.accumulate(a[order] * np.arange(len(a), 0, -1)))
    return out


def compare(predictions, summary):
    tests = []
    by_id = summary[summary.bps == 10].set_index('strategy')
    for scope in CLOCKS:
        for h in HORIZONS:
            for w in WINDOWS:
                pairs = [('mean', 'premium')]
                if scope == 'matched':
                    pairs.append(('premium', 'curve'))
                for null, alt in pairs:
                    b = code(scope, h, w if null == 'premium' else 21, null)
                    a = code(scope, h, w, alt)
                    p = predictions[b]
                    q = predictions[a]
                    pd.testing.assert_frame_equal(
                        p[['n', 'fill', 'actual', 'latest_known_end']],
                        q[['n', 'fill', 'actual', 'latest_known_end']],
                    )
                    mask = p.actual.notna()
                    y = p.actual[mask]
                    u, v = p.forecast[mask], q.forecast[mask]
                    z, pvalue = cw_test(u, v, y, h // 21)
                    base = by_id.loc[b]
                    aug = by_id.loc[a]
                    mse0 = ((y - u) ** 2).mean()
                    mse1 = ((y - v) ** 2).mean()
                    tests.append(
                        dict(
                            scope=scope,
                            h=h,
                            rv=w,
                            reference=null,
                            alternative=alt,
                            n=len(y),
                            mse_ref=mse0,
                            mse_alt=mse1,
                            oos_r2=1 - mse1 / mse0,
                            hit_ref=(np.sign(y) == np.sign(u)).mean(),
                            hit_alt=(np.sign(y) == np.sign(v)).mean(),
                            cw_t=z,
                            p_one_sided=pvalue,
                            delta_sharpe=aug.sharpe - base.sharpe,
                            delta_cagr=aug.cagr - base.cagr,
                            changed_months=(p.hold != q.hold).sum(),
                            decisions=len(p),
                        )
                    )
    df = pd.DataFrame(tests)
    df['p_holm'] = df.groupby(['scope', 'alternative']).p_one_sided.transform(holm)
    df['convincing'] = (df.oos_r2 > 0) & (df.p_holm < 0.05) & (df.delta_sharpe > 0)
    return df


def regressions(x, model, h):
    cols = FEATURES[model]
    used = x.dropna(subset=['target'])
    coef, robust, adj = regress(used[cols], used.target, h // 21)
    names = ['constant'] + cols
    return dict(
        start=used.index[0].date(),
        last_signal=used.index[-1].date(),
        n=len(used),
        adj_r2=adj,
        hac_lag=h // 21,
        **dict(zip(names, coef)),
        **dict(zip([n + '_t' for n in names], robust)),
    )


def criteria(summary, stress):
    gates = []
    primary = summary[(summary.scope == 'long') & (summary.model == 'premium')]
    base = primary[(primary.rv == 21) & (primary.h == 63) & (primary.bps == 10)].iloc[0]

    def add(family, name, test, stat, bound=0, eq=False):
        gates.append(
            dict(
                family=family,
                case=name,
                measure=test,
                value=stat,
                operator='>=' if eq else '>',
                threshold=bound,
                passed=stat >= bound if eq else stat > bound,
            )
        )

    add('primary', base.strategy, 'positive Sharpe', base.sharpe)
    for r in primary[(primary.rv.isin(NEIGHBORS)) & (primary.bps == 10)].itertuples():
        add('primary', r.strategy, 'half Sharpe', r.sharpe, 0.5 * base.sharpe, True)
    for family, scope, model in [('primary', 'long', 'premium'), ('extension', 'matched', 'curve')]:
        for table in (summary, stress):
            rows = table[(table.model == model) & (table.scope == scope) & table.rv.isin(WINDOWS)]
            for r in rows.itertuples():
                year = getattr(r, 'year', 'period')
                if year == 2008 and scope == 'matched':
                    assert pd.isna(r.net)
                    continue
                assert np.isfinite(r.net)
                add(family, f'{r.strategy}_{r.bps}_{year}', 'net', r.net)
    return pd.DataFrame(gates)


def run():
    if not __debug__:
        raise RuntimeError('Enable assertions')
    assert not (L / 'opened').exists()
    tape = inputs()
    forecasts = {}
    results = []
    years = []
    insample = []
    positions = {}
    ledgers = {}
    for scope, h, w, model in specs():
        k = code(scope, h, w, model)
        assert k not in positions
        x = panel(tape, h, w, scope)
        if model in FEATURES:
            forecasts[k] = pred = predict(x, scope, model)
            desired = pred.set_index('fill').hold
            if model in ('premium', 'curve', 'fear') and w in WINDOWS:
                insample.append(
                    dict(strategy=k, scope=scope, h=h, rv=w, model=model, **regressions(x, model, h))
                )
        else:
            desired = pd.Series(int(model == 'buy_hold'), index=x.loc[CLOCKS[scope][1] :].entry)
        positions[k] = desired
        for fee in COSTS:
            info = dict(strategy=k, scope=scope, model=model, h=h, rv=w, bps=fee)
            df = trade(tape, desired, fee)
            results.append({**info, **metrics(df)})
            ledgers[k + '_' + str(fee)] = df
            for year in STRESS:
                subset = df.loc[df.index.year == year]
                if subset.empty:
                    assert scope == 'matched' and year == 2008
                    years.append(dict(**info, year=year, available=False))
                else:
                    years.append(dict(**info, year=year, available=True, **metrics(subset)))
    result = pd.DataFrame(results)
    stress = pd.DataFrame(years)
    errors = compare(forecasts, result)
    passes = criteria(result, stress)
    assert len(result) == 68 and len(stress) == 204 and len(errors) == 18
    assert len(passes) == 89
    result.to_csv(D / 'development.csv', index=False)
    stress.to_csv(D / 'crisis.csv', index=False)
    errors.to_csv(D / 'predictive_tests.csv', index=False)
    pd.DataFrame(insample).to_csv(D / 'regressions.csv', index=False)
    passes.to_csv(D / 'checks.csv', index=False)
    pd.concat(forecasts, names=['strategy', 'signal']).to_csv(D / 'forecasts.csv')
    pd.concat(positions, axis=1).to_csv(D / 'decisions.csv', index_label='close_fill')
    # Archive deterministic net ledgers and trading costs. Only research outputs are tracked.
    for field in ['net', 'cost']:
        pd.concat({key: series[field] for key, series in ledgers.items()}, axis=1).to_csv(
            D / f'daily_{field}.csv.gz',
            compression={'method': 'gzip', 'mtime': 0, 'compresslevel': 7},
            index_label='date',
        )
    series = pd.DataFrame(
        {
            key: (1 + value.net).groupby(value.index.to_period('M')).prod() - 1
            for key, value in ledgers.items()
        }
    )
    series.to_csv(D / 'monthly.csv', index_label='month')
    gate = dict(
        primary=bool(passes[passes.family == 'primary'].passed.all()),
        extension=bool(passes[passes.family == 'extension'].passed.all()),
        allow_holdout=bool(passes.passed.all()),
        holdout_opened=False,
        first_locked=str(CUT.date()),
        last_dev=str(tape.index[-1].date()),
        plan_sha256=digest(D / 'protocol.md'),
    )
    (D / 'gate.json').write_text(json.dumps(gate, indent=2) + '\n')
    print(
        result.loc[
            (result.rv == 21) & (result.h == 63),
            ['scope', 'model', 'bps', 'net', 'cagr', 'sharpe', 'maxdd', 'monthly_t', 'sides'],
        ]
        .round(4)
        .to_string(index=False)
    )
    print(
        errors[['scope', 'h', 'rv', 'alternative', 'oos_r2', 'cw_t', 'p_holm', 'delta_sharpe']]
        .round(4)
        .to_string(index=False)
    )
    print(passes.groupby('family').passed.agg(['sum', 'count']))
    print(gate)


if __name__ == '__main__':
    run()
