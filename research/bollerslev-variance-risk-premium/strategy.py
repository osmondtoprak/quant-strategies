"""Research-only copy of the VRP rule. Expanding monthly fits with next-close fills."""

import numpy as np
import pandas as pd
from sources import CUT, cash_log, load

WINDOWS = (10, 21, 42)
HORIZONS = (21, 63)
NEIGHBORS = (19, 20, 22, 23)
COSTS = (10, 20)
STRESS = (2008, 2018, 2020)
# First training month, first out-of-sample decision.
CLOCKS = {'long': ('1993-04', '2007-12'), 'matched': ('2013-10', '2017-12')}
FEATURES = {'mean': [], 'fear': ['vix'], 'premium': ['premium'], 'curve': ['premium', 'spread']}


def inputs():
    data = load('dev')
    px = data['SPY']
    tape = pd.DataFrame(
        {
            'spy': px,
            'vix': data['VIX'].reindex(px.index),
            'near': data['VIX9D'].reindex(px.index),
            'far': data['VIX3M'].reindex(px.index),
            'cash': cash_log(px.index, data['DTB3']),
        },
        index=px.index,
    )
    assert tape.index.max() < CUT and tape.index.min() == pd.Timestamp('1993-01-29')
    assert tape[['spy', 'vix', 'cash']].iloc[2:].notna().all().all()
    assert tape.loc['2013-10':, ['near', 'far']].notna().all().all()
    tape['spread'] = (tape.far - tape.near).where(tape.index >= pd.Timestamp('2013-10-01'))
    tape['market'] = tape.spy.pct_change(fill_method=None)
    # Only a change of calendar month makes a complete decision date.
    tape['decision'] = tape.index.month != tape.index.to_series().shift(-1).dt.month
    tape.iloc[-1, tape.columns.get_loc('decision')] = False
    return tape


def panel(tape, h, w, scope):
    start, _ = CLOCKS[scope]
    dates = tape.index
    x = tape[['vix', 'spread']].copy()
    x['premium'] = x.vix.pow(2) / 12 - 21 * (100 * tape.market).pow(2).rolling(w).mean()
    if scope == 'long':
        x['spread'] = np.nan
    # For each decision at t, the first fill is t+1. The last earned close is t+1+h.
    cumulative = (np.log1p(tape.market) - tape.cash).cumsum()
    x['target'] = (cumulative.shift(-1 - h) - cumulative.shift(-1)) * (25200 / h)
    x['entry'] = dates.to_series().shift(-1)
    x['maturity'] = dates.to_series().shift(-1 - h)
    x = x.loc[tape.decision].loc[start:].copy()
    assert x.index.to_period('M').equals(pd.period_range(start, x.index[-1], freq='M'))
    assert x.target.isna().equals(x.maturity.isna())
    assert (
        x[['vix', 'premium', 'entry'] + (['spread'] if scope == 'matched' else [])].notna().all().all()
    )
    assert x.maturity.dropna().max() < CUT
    return x


def predict(x, scope, model):
    features = FEATURES[model]
    X = np.column_stack((np.ones(len(x)), x[features].to_numpy()))
    y = x.target.to_numpy()
    released = x.maturity.dropna()
    assert released.is_monotonic_increasing and released.index.equals(x.index[: len(released)])
    rows = []
    for date in x.loc[CLOCKS[scope][1] :].index:
        i = x.index.get_loc(date)
        n = int(released.searchsorted(date, side='right'))
        assert 36 <= n <= i and released.iloc[n - 1] <= date
        assert n == len(released) or released.iloc[n] > date
        b, _, rank, _ = np.linalg.lstsq(X[:n], y[:n], rcond=None)
        assert rank == X.shape[1] and np.isfinite(b).all()
        pred = float(X[i] @ b)
        rows.append(
            dict(
                signal=date,
                fill=x.entry.iloc[i],
                n=n,
                last_train_signal=x.index[n - 1],
                latest_known_end=released.iloc[n - 1],
                forecast=pred,
                hold=int(pred > 0),
                end=x.maturity.iloc[i],
                actual=y[i],
                constant=b[0],
                **{col: x.iloc[i][col] for col in features},
                **{col + '_beta': val for col, val in zip(features, b[1:], strict=True)},
            )
        )
    return pd.DataFrame(rows).set_index('signal')


def trade(tape, targets, bps):
    """Weight is after the rebalance. Each close earns the previous weight first."""
    assert targets.index.is_unique and targets.index.is_monotonic_increasing
    d = tape.loc[targets.index[0] :]
    assert targets.index.isin(d.index).all() and targets.index[-1] < d.index[-1]
    post = targets.reindex(d.index, method='ffill').astype(int)
    post.iloc[-1] = 0
    prior = post.shift(fill_value=0)
    assert post.isin([0, 1]).all()
    cash = np.expm1(d.cash)
    move = d.market.where(prior.eq(1), cash)
    change = post - prior
    rate = bps / 10000
    # Bought notional = pre-trade NAV / (1+rate), sold notional = pre-trade NAV.
    turnover = change.abs() / (1 + rate * change.eq(1))
    charge = (1 + move) * turnover * rate
    out = pd.DataFrame(
        dict(
            net=move - charge,
            cost=charge,
            turnover=turnover,
            holding=post,
            cash=cash,
            market=d.market,
            side=change,
        )
    )
    assert out.notna().all().all() and out.net.gt(-1).all() and out.side.sum() == 0
    return out.rename_axis('date')


def metrics(df):
    net = df.net
    equity = (1 + net).cumprod()
    years = (net.index[-1] - net.index[0]).days / 365.2425
    complete = (1 + net).groupby(net.index.to_period('M')).prod() - 1
    if net.index[-1].to_period('M') == CUT.to_period('M'):
        complete = complete.iloc[:-1]
    sharpe = lambda v: np.sqrt(252) * v.mean() / v.std() if v.std() > 0 else np.nan
    t = complete.mean() / complete.sem() if complete.sem() > 0 else np.nan
    return dict(
        start=str(net.index[0].date()),
        end=str(net.index[-1].date()),
        sessions=len(net),
        months=len(complete),
        net=equity.iloc[-1] - 1,
        cagr=equity.iloc[-1] ** (1 / years) - 1,
        sharpe=sharpe(net),
        excess_sharpe=sharpe(net - df.cash),
        vol=net.std() * np.sqrt(252),
        maxdd=(equity / equity.cummax().clip(lower=1) - 1).min(),
        monthly_t=t,
        exposure=float(df.holding.shift(1, fill_value=df.holding.iloc[0] - df.side.iloc[0]).mean()),
        sides=int(df.side.abs().sum()),
        cost_sum=df.cost.sum(),
        worst_day=net.min(),
        worst_date=str(net.idxmin().date()),
    )


def specs():
    for scope in CLOCKS:
        for h in HORIZONS:
            for w in WINDOWS:
                for model in ('premium', 'curve') if scope == 'matched' else ('premium',):
                    yield scope, h, w, model
            for model in ('mean', 'fear'):
                yield scope, h, 21, model
        for model in ('cash', 'buy_hold'):
            yield scope, 63, 21, model
    for w in NEIGHBORS:
        yield 'long', 63, w, 'premium'


def code(scope, h, w, model):
    return f'{scope}_{model}_{h}_{w}'
