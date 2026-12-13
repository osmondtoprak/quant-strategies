"""Independent checks against saved run artifacts, no network."""
import numpy as np
import pandas as pd
from strategy import D, LOCK, NEAR, load, targets, simulate
from pathlib import Path

assert (D/'original.py').read_bytes()==Path('strategies/aqr-tsmom/strategy.py').read_bytes()
manifest=(D/'inputs.csv').read_bytes()
px,x=load()
assert manifest==(D/'inputs.csv').read_bytes()
assert x.index.max()<LOCK
for label in ('desk','factor'):
    a=pd.read_csv(D/f'{label}.csv',index_col=0)
    m=pd.read_csv(D/f'{label}_monthly.csv',index_col=0)
    s=pd.read_csv(D/f'{label}_daily.csv',index_col=0,parse_dates=True)
    w=pd.read_csv(D/f'{label}_targets.csv',index_col=0,parse_dates=True)
    assert len(a)==21 and len(m)-1==370 and s.index.max()<LOCK
    assert (w.index.day>=26).all() and w.index.max()<s.index.max()
    if label=='desk':
        assert w.abs().sum(axis=1).max()<=1+1e-10
    assert s.cost.iloc[0]>0 and s.cost.iloc[-1]>0
    np.testing.assert_allclose((1+m).prod()-1,a.net,atol=1e-10)
    z=m.iloc[:-1]
    np.testing.assert_allclose(z.mean()/z.sem(),a.t,atol=1e-10)
    q=(1+s.net).cumprod()
    np.testing.assert_allclose(q.iloc[-1]-1,a.loc['12/40','net'])
    np.testing.assert_allclose((q/np.maximum.accumulate(np.maximum(1,q))-1).min(),a.loc['12/40','dd'])
    for y,row in pd.read_csv(D/f'{label}_years.csv',index_col=0).iterrows():
        np.testing.assert_allclose((1+s.net.loc[str(y)]).prod()-1,row.net)
    assert (a.loc[NEAR,'sharpe']>=a.loc['12/40','sharpe']/2).all()
    assert set(a.index[~a['pass']])=={'1/20','1/40','1/60','3/40','3/60'}
    # Truncate after a later month end, check all earlier signals.
    cut=px.index[len(px)//2]
    short=targets(px.loc[:cut],x.loc[:cut],12,.4,capped=label=='desk')
    np.testing.assert_allclose(short,w.loc[short.index],atol=1e-12)
    print(label,'checks passed')
# Toy single instrument. Signal-day and fill-day moves must not enter P&L.
idx=pd.bdate_range('2001-01-01',periods=5)
r=pd.DataFrame({'a':[.3,.2,.1,0.,0.]},index=idx)
weights=pd.DataFrame({'a':[1.]},index=idx[:1])
for delay,move in [(1,.1),(2,0.)]:
    sim=simulate(r,weights,0,delay)
    np.testing.assert_allclose((1+sim.net).prod(),(1+move)*.999/1.001)
print('Timing, drift and round-trip cost checks passed')
