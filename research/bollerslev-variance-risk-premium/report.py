"""Generate the research note and verdict from checked pre-lock artifacts."""

from pathlib import Path
import json
import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent
URL = 'https://public.econ.duke.edu/~get/wpapers/btz.pdf'
CB = 'https://ir.cboe.com/news/news-details/2013/CBOE-Introduces-Short-Term-Volatility-Index-10-01-2013/default.aspx'


def read(file):
    return pd.read_csv(D / file)


def table(headers, rows):
    def row(cells):
        return '| ' + ' | '.join(map(str, cells)) + ' |'

    assert all(len(r) == len(headers) for r in rows)
    return '\n'.join(
        [row(headers), row([':---'] + ['---:'] * (len(headers) - 1))] + [row(r) for r in rows]
    )


def summaries():
    pred = read('forecasts.csv')
    dev = read('development.csv')
    data = dev[(dev.bps == 10) & (dev.h == 63) & (dev.rv == 21)].copy()
    errors = []
    for r in data.itertuples():
        f = pred[pred.strategy == r.strategy].dropna(subset=['actual'])
        if f.empty:
            continue
        errors.append(
            dict(
                strategy=r.strategy,
                n=len(f),
                decisions=sum(pred.strategy == r.strategy),
                mse=np.mean((f.actual - f.forecast) ** 2),
                hit=np.mean(np.sign(f.actual) == np.sign(f.forecast)),
                cagr=r.cagr,
                sharpe=r.sharpe,
            )
        )
    errors = pd.DataFrame(errors)
    errors.to_csv(D / 'benchmarks.csv', index=False)
    return errors.set_index('strategy')


def output():
    assert __debug__
    gate = json.loads((D / 'gate.json').read_text())
    assert not gate['allow_holdout'] and not gate['holdout_opened']
    tests = read('checks.csv')
    counts = json.loads((D / 'validation.json').read_text())
    assert counts['gate_failures'] == (~tests.passed).sum() > 0
    paper = read('paper_regressions.csv')
    means = read('paper_means.csv').set_index('measure')
    pub = json.loads((D / 'publication.json').read_text())
    total = read('paper_total_return.csv').set_index('months')
    paper3 = paper.set_index('months').loc[3]
    comparison = table(
        ['Months', 'N', 'Paper β', 'Daily β', 'Paper t', 'Daily t', 'Paper adj. R²', 'Daily adj. R²'],
        [
            [
                r.months,
                r.n,
                f'{r.paper_slope:.2f}',
                f'{r.slope:.3f}',
                f'{r.paper_hodrick_t:.2f}',
                f'{r.hodrick_t:.2f}',
                f'{r.paper_adj_r2_pct:.2f}%',
                f'{r.adj_r2_pct:.2f}%',
            ]
            for r in paper.itertuples()
        ],
    )
    book = read('development.csv').set_index(['strategy', 'bps'])
    stress = read('crisis.csv').set_index(['strategy', 'bps', 'year'])

    def get(key, bps=10):
        return book.loc[(key, bps)]

    def crisis(key, year, bps=10):
        x = stress.loc[(key, bps, year)]
        return f'{x.net:+.2%}' if x.available else 'N/A'

    primary = 'long_premium_63_21'
    hold = 'long_buy_hold_63_21'
    matched = 'matched_premium_63_21'
    curve = 'matched_curve_63_21'
    p, b, m, c = get(primary), get(hold), get(matched), get(curve)
    names = [
        ('Premium', primary),
        ('Hold SPY', hold),
        ('VIX level', 'long_fear_63_21'),
        ('Matched premium', matched),
        ('Matched premium + curve', curve),
        ('Matched SPY', 'matched_buy_hold_63_21'),
    ]
    performance = []
    for name, key in names:
        a = get(key)
        performance.append(
            [
                name,
                a.start[:4],
                f'{a.net:+.2%}',
                f'{a.cagr:.2%}',
                f'{a.sharpe:.3f}',
                f'{a.excess_sharpe:.3f}',
                f'{a.maxdd:.2%}',
                f'{a.monthly_t:.2f}',
                int(a.sides),
            ]
        )
    performance = table(
        [
            'Model',
            'From',
            'Total',
            'CAGR',
            'Sharpe',
            'Excess Sharpe',
            'Worst drawdown',
            'Monthly t',
            'Sides',
        ],
        performance,
    )
    cases = []
    for h in (21, 63):
        for w in (10, 21, 42):
            k = f'long_premium_{h}_{w}'
            a, z = get(k), get(k, 20)
            cases.append(
                [
                    h,
                    w,
                    f'{a.cagr:.2%}',
                    f'{z.cagr:.2%}',
                    f'{a.sharpe:.3f}',
                    f'{z.sharpe:.3f}',
                    *[crisis(k, y) for y in [2008, 2018, 2020]],
                ]
            )
    attacks = table(
        [
            'Horizon',
            'RV days',
            'CAGR 10 bp',
            'CAGR 20 bp',
            'Sharpe 10 bp',
            'Sharpe 20 bp',
            '2008',
            '2018',
            '2020',
        ],
        cases,
    )
    years = table(
        [
            'Year',
            'Premium',
            '2× premium costs',
            'Hold SPY',
            'Matched premium',
            'With curve',
            '2× curve costs',
        ],
        [
            [
                y,
                crisis(primary, y),
                crisis(primary, y, 20),
                crisis(hold, y),
                crisis(matched, y),
                crisis(curve, y),
                crisis(curve, y, 20),
            ]
            for y in [2008, 2018, 2020]
        ],
    )
    predictions = read('predictive_tests.csv')
    prem = predictions.query('scope=="long" and alternative=="premium"')
    tests_curve = predictions.query('alternative=="curve"')
    first = prem.query('h==63 and rv==21').iloc[0]
    ext = tests_curve.query('h==63 and rv==21').iloc[0]
    assert (prem.oos_r2 < 0).all() and not tests_curve.convincing.any()
    reg = read('regressions.csv').set_index('strategy').loc[curve]
    incremental = []
    for r in tests_curve.itertuples():
        a = get(f'matched_curve_{r.h}_{r.rv}')
        z = get(f'matched_curve_{r.h}_{r.rv}', 20)
        incremental.append(
            [
                r.h,
                r.rv,
                r.n,
                f'{r.oos_r2:+.2%}',
                f'{r.cw_t:+.2f}',
                f'{r.p_holm:.3f}',
                f'{r.delta_sharpe:+.3f}',
                f'{a.cagr:.2%}',
                f'{z.cagr:.2%}',
            ]
        )
    curve_table = table(
        ['Horizon', 'RV days', 'N', 'OOS R²', 'CW t', 'Holm p', 'Δ Sharpe', 'CAGR 10 bp', 'CAGR 20 bp'],
        incremental,
    )
    benchmarks = summaries()
    e = read('episodes.csv')
    e = e[e.bps == 10]
    pauses = e[e.alternative == primary]
    switches = e[e.alternative == curve]
    assert len(switches) == ext.changed_months == 2
    switched = table(
        [
            'From close',
            'To close',
            'Premium asset',
            'Premium net',
            'Curve asset',
            'Curve net',
            'Curve minus premium',
        ],
        [
            [
                r.departure,
                r.rejoin,
                r.reference_holds,
                f'{r.reference_net:+.2%}',
                r.alternative_holds,
                f'{r.alternative_net:+.2%}',
                f'{r.net_difference*100:+.2f} pp',
            ]
            for r in switches.itertuples()
        ],
    )
    bands = read('paired_months.csv').query('bps==10').set_index('alternative')
    neighbors = ', '.join(f'{get(f"long_premium_63_{w}").sharpe:.3f}' for w in [19, 20, 22, 23])
    failed = tests[~tests.passed]
    assert failed.case.str.endswith(('_2008', '_2018', '_2020')).all()
    assert all(stress.loc[(primary, 10, y), 'net'] < 0 for y in (2008, 2018, 2020))
    verdict = (
        f'BOLLERSLEV-VRP | DIES | SHARPE ALL / LOCKED N/A / N/A (pre-lock {p.sharpe:.2f}) | '
        f'MAX DD {p.maxdd:.2%} (pre-lock) | T-STAT {p.monthly_t:.2f} (pre-lock) | '
        'losses in 2008, 2018 and 2020 | NEXT TEST exposure-matched SPY'
    )
    (D / 'verdict.txt').write_text(verdict + '\n')
    message = 'The premium looks more like a gauge of fear than a dependable SPY timing signal.'
    note = fr"""# Can the variance premium time SPY?

**Run 5 · DIES · Holdout closed** &nbsp; | &nbsp; December 14, 2026 · Toronto

{message} The 63-day model cut the worst drawdown from {abs(b.maxdd):.2%} to {abs(p.maxdd):.2%}, yet grew at {p.cagr:.2%} a year against SPY’s {b.cagr:.2%}. It lost money in all three required stress years. The curve increased mean squared forecast error by {-ext.oos_r2:.2%} on matched dates.

The [frozen plan](protocol.md) required positive stress-year returns after costs before testing the final 24 months. **December 15, 2024 through December 14, 2026 stayed sealed.** The last portfolio observation is {gate['last_dev']}. This is a research result only. No orders were placed.

![The premium avoided part of the late 2008 selloff, then missed the spring 2020 rebound. Adding the curve hurt matched wealth in March 2020.](timing.png)

## What the paper tested

Bollerslev, Tauchen and Zhou, [*Expected Stock Returns and Variance Risk Premia* (2009)]({URL}#page=17), describe “simple linear regressions of the S&P 500 excess returns on different sets of lagged predictor variables.” Their [equation 17]({URL}#page=9) is

$$
\frac{{1}}{{h}}\sum_{{j=1}}^h r_{{t+j}}
= b_0(h)+b_1(h)\left(E_t^Q\left(\sigma_{{r,t+1}}^2\right)-\sigma_{{r,t-1}}^2\right)+u_{{t+h,t}}.
$$

[Equation 22]({URL}#page=13) replaces the parenthesis with $VRP_t=IV_t-RV_t$. [Table 2]({URL}#page=18) regresses the annualized average of the next $h$ monthly S&P 500 log excess returns on a constant and that month-end difference. The positive coefficient at three months means a larger premium predicted a higher subsequent excess return in their sample. The SPY allocation rule is a separate experiment.

### January 1990 through December 2007

{comparison}

[Published and daily estimates](paper_regressions.csv) · [Monthly observations](paper_months.csv) · [Source extraction](publication.json) · [Paper-period plan](paper_plan.md)

The quarterly sign and approximate size replicate. The [research rules](../RESEARCH.md) allow daily data. The paper’s main realized variance uses five-minute returns plus overnight moves. I squared daily S&P 500 price-index log changes in percentage points and summed within each month. Implied variance is the final VIX close squared divided by 12. Monthly targets use the log index return less the bill accrual, multiplied by 1,200. The reconstruction uses a Hodrick-style null estimate for overlapping targets. The data file also gives Newey–West t values.

The closest comparison is the authors’ [daily realized variance exercise in §3.2.1]({URL}#page=25). They report quarterly t of {pub['daily_variant_t']:.2f} and R² of {pub['daily_variant_r2_pct']:.2f}%. Our t is {paper3.hodrick_t:.2f} and adjusted R² is {paper3.adj_r2_pct:.2f}%. [Table 1 checks](paper_means.csv) show where the samples differ. Mean implied variance was {means.loc['iv','daily_proxy']:.2f} versus their {means.loc['iv','published']:.2f}, while realized variance was {means.loc['rv','daily_proxy']:.2f} versus {means.loc['rv','published']:.2f}. Mean annualized excess return was {means.loc['excess','daily_proxy']:.2f}% versus {means.loc['excess','published']:.2f}%. Switching the return series to the [S&P total return index](paper_total_return.csv) raised that mean to {total.loc[3,'avg_excess']:.2f}% and left the quarterly slope near {total.loc[3,'slope']:.3f}. This is an approximation with daily data.

## Could the rule earn its keep?

{performance}

The primary forecast uses 63 trading sessions and 21 days of realized variance. The rule held SPY for {p.exposure:.2%} of sessions and went to cash {len(pauses)} times. From the October 1, 2008 close through January 2, 2009 it earned {pauses.iloc[1].alternative_net:+.2%} in cash against {pauses.iloc[1].reference_net:+.2%} in SPY. From April 1 through June 1, 2020 it earned {pauses.iloc[-1].alternative_net:+.2%} against {pauses.iloc[-1].reference_net:+.2%}. It ended with {1-(1+p.net)/(1+b.net):.2%} less wealth than holding SPY. [Every departure and re-entry](episodes.csv)

The monthly t of {p.monthly_t:.2f} tests the strategy’s own mean, including its equity exposure. The difference in mean monthly return versus SPY was {bands.loc[primary,'mean_monthly_difference']*100:+.3f} percentage points. A descriptive [paired bootstrap](paired_months.csv) places the 95% interval at {bands.loc[primary,'lower95']*100:+.3f} to {bands.loc[primary,'upper95']*100:+.3f} points. This uses {int(bands.loc[primary,'draws']):,} resamples of six-month circular blocks of complete months. It did not influence model selection or the lock decision.

Across all six long-history cases the premium forecast had **higher error than the expanding historical mean**. At 63/21 the expanding mean, VIX level and premium had mean squared errors of {benchmarks.loc['long_mean_63_21','mse']:.1f}, {benchmarks.loc['long_fear_63_21','mse']:.1f} and {first.mse_alt:.1f} in squared annual percentage points. Directional accuracy went from {first.hit_ref:.1%} for the mean to {first.hit_alt:.1%} for the premium. [Forecast benchmarks](benchmarks.csv) · [Forecast errors and tests](predictive_tests.csv)

### Three stress years

{years}

Each row compounds the actual net returns of the continuing account in that year. Positions carry over. The shorter comparison starts in cash and first trades on January 2, 2018. The long-history model entered 2018 already invested. The nine-day index was unavailable in 2008, so no matched curve result exists for that year. [All annual cases and costs](crisis.csv)

### Horizon, variance and cost attacks

{attacks}

Both fee schedules produced positive growth across all six primary cases. The four neighboring windows of 19, 20, 22 and 23 sessions had Sharpes of {neighbors}, all above half the selected Sharpe ({p.sharpe/2:.3f}). The failures came from the stress years. The year columns use 10 bp per side. Of {len(tests)} [preregistered checks](checks.csv), {sum(failed.family=='primary')} failed for the primary family and {sum(failed.family=='extension')} for the extension. Several checks use the same returns. [All portfolios](development.csv) · [Holdout gate](gate.json)

## Does the curve help?

I used VIX3M minus VIX9D in volatility points. Both models used the **same** training dates, decision dates, target returns and costs. Training starts in October 2013, after [Cboe introduced its nine-day index]({CB}). Earlier backfilled observations are excluded. The first out-of-sample fill is in January 2018.

{curve_table}

OOS R² is one minus augmented mean squared error divided by premium-only error. Positive values favor the curve. Only {sum(tests_curve.oos_r2>0)} of {len(tests_curve)} cases improved on that measure. None met all three requirements of positive OOS R², a Holm-adjusted one-sided p below 0.05 and higher Sharpe. [Clark–West adjusted errors](https://www.kansascityfed.org/documents/5368/pdf-RWP05-05.pdf) use Bartlett standard errors with one or three monthly lags. The correction groups six tests per comparison. [In-sample regression](regressions.csv) gives a 63/21 spread slope of {reg.spread:.3f} and HAC t of {reg.spread_t:.2f}.

For the 63/21 pair, {int(ext.n)} outcomes had matured by the cutoff. The curve changed {int(ext.changed_months)} of {int(ext.decisions)} decisions. It lowered net Sharpe from {m.sharpe:.3f} to {c.sharpe:.3f} and annual growth from {m.cagr:.2%} to {c.cagr:.2%}. This short sample is especially sensitive to 2020.

{switched}

Each interval starts just before the first differing trade and ends just after allocations agree again. It includes both sets of trading costs. The two gaps use different starting balances and cannot be added to get a cumulative return.

## What was known at each decision

1. Start the long training sample in April 1993. At month-end compute $VIX^2/12$ less 21 times the trailing mean of squared daily SPY simple returns in percentage points. This preserves the [copied rule](original.py) in monthly variance units. The earlier paper comparison uses calendar-month log returns.
2. Refit an expanding ordinary least squares regression with intercept on every month-end. A past signal at $s$ enters training once the model observes close $s+1+h$. The target is log adjusted SPY growth less log cash growth from the next close through the following $h$ sessions, times $25{{,}}200/h$. Require 36 completed observations. The first long test decision was in December 2007. A 63-day forecast is refreshed monthly, with a single position.
3. Buy SPY at the next close for a positive forecast. Otherwise earn cash. Mark the previous holding before changing position, and charge 5 bp fee plus 5 bp slippage per side. Stress doubles both components. Include entry and liquidation. Cash accrues using a prior-session [FRED DTB3](https://fred.stlouisfed.org/series/DTB3) quote, a 91-day bill, a 360-day discount basis and calendar gaps. The same starting cash and execution clock apply to holding SPY.
4. Sharpe uses daily net returns at 252 sessions. Excess Sharpe subtracts cash. Drawdown includes initial wealth. Monthly t uses {int(p.months)} complete net months for the primary rule. The partial December 2024 contributes to daily returns only. Yahoo adjusted history and Treasury quotes are revised data. The later SPY study is a historical simulation with a rule developed after the publication sample.

[Source coverage for the paper](paper_inputs.csv) · [SPY, VIX, VIX9D, VIX3M and cash](dev_inputs.csv) · [Walk-forward fits](forecasts.csv) · [Closing allocations](decisions.csv) · [Net daily returns](daily_net.csv.gz) · [Trading costs](daily_cost.csv.gz) · [Monthly returns](monthly.csv)

## Reproduce and audit

Run from the repo root with Python, NumPy and pandas. The [offline check](verify.py) uses the [derived monthly inputs](design.csv.gz) and tracked ledgers. It needs no market-data connection.

```sh
python -B research/bollerslev-variance-risk-premium/verify.py
```

[Verification](validation.json) covers {counts['paper_horizons']} published horizons, {counts['monthly_fits']:,} independent monthly fits, {counts['forecast_tests']} forecast comparisons, {counts['accounts']} accounts, {counts['crisis_records']} stress records including unavailable years and every lock condition. A [separate source replay](audit.py) rebuilt the training data from provider files and reconciled {counts['account_days']:,} [daily account entries](source_audit.csv) using shares and cash.

For a provider rebuild use a fresh checkout with the [recorded packages](requirements.txt) and curl. Daily provider snapshots and the paper stay in the ignored local directory. Provider revisions can change hashes and estimates. Compare the two input manifests to this review before interpreting any differences. All queries stop before the holdout.

```sh
set -e
d=research/bollerslev-variance-risk-premium
mkdir -p "$d/local"
curl -fsSL {URL} -o "$d/local/btz.pdf"
for step in sources paper extension_data study attribution audit
do
    python -B "$d/$step.py"
done
python -B "$d/verify.py" > "$d/validation.json"
python -B "$d/chart.py"
python -B "$d/report.py"
```

## Decision

The stress rule required a positive return in each named year at both cost levels. This additional criterion was fixed before the walk-forward run. A milder loss than SPY still failed it. Full-history and locked statistics remain unavailable. The next experiment would compare timing with a passive SPY and cash mix whose weight is determined from past exposure only.

```text
{verdict}
```
"""
    (D / 'README.md').write_text(note)
    print(verdict)


if __name__ == '__main__':
    output()
