"""Check saved results, independent beta calculation and worst-month attribution."""
from prepare import D,L,t,pd,np
from pathlib import Path
assert (D/'original.py').read_bytes()==Path('strategies/aqr-betting-against-beta/strategy.py').read_bytes()
x=pd.read_pickle(L/'excess.pkl')
assert x.index.max()==pd.Timestamp('2024-12-11')
assert (x.RF!=x.SPY).any() and x.RF.min()<0
m=pd.read_csv(D/'monthly.csv')
a=pd.read_csv(D/'summary.csv')
assert not a.screen.any()
for row in a.itertuples():
    s=m[(m.universe==row.universe)&(m.test==row.test)]
    assert s.target_net.abs().max()<1e-10
    assert np.allclose(s.long_contribution+s.short_contribution-s.cost_contribution,s.net)
    q=s[s.complete]
    assert len(q)==row.months and (q.realized_net.abs()>.1).sum()==row.realizedFails
    np.testing.assert_allclose(q.net.mean()/q.net.std()*np.sqrt(len(q)),row.t)
    if row.test not in ('base','desk'): continue
    days=pd.read_csv(D/f'{row.universe}_{row.test}_daily.csv',index_col=0,parse_dates=True)
    assert days.index.max()==x.index.max()
    assert days.cost.iloc[0]>0 and days.cost.iloc[-1]>0
    np.testing.assert_allclose(days.long+days.short-days.cost,days.net,atol=1e-12)
    for k,g in days.groupby(days.index.strftime('%Y-%m')):
        obs=s[s.month==k].iloc[0]
        for field in ['long','short','net']:
            slope=np.linalg.lstsq(np.c_[g.spy,np.ones(len(g))],g[field],rcond=None)[0][0]
            np.testing.assert_allclose(slope,obs['realized_'+field],atol=1e-11)
        np.testing.assert_allclose((1+g.net).prod()-1,obs.net,atol=1e-12)
    if row.test=='base':
        names=pd.read_csv(D/f'{row.universe}_attribution.csv',index_col=0)
        np.testing.assert_allclose(names.sum(axis=1).values-s.cost_contribution.values,s.net,atol=1e-11)
        weights=pd.read_csv(D/f'{row.universe}_targets.csv',index_col=0)
        b=pd.read_pickle(L/'beta1.pkl')[weights.columns]*.6+.4
        np.testing.assert_allclose((weights.clip(lower=0).values*b.fillna(0).values).sum(axis=1),1)
        np.testing.assert_allclose((weights.clip(upper=0).values*b.fillna(0).values).sum(axis=1),-1)
        for date in b.index[::20]:
            r=np.log1p(x.loc[:date,['AAPL','SPY']])
            c=r.rolling(3).sum().tail(1260).corr().iloc[0,1]
            sig=r.tail(252).std()
            np.testing.assert_allclose(b.at[date,'AAPL'],.6*c*sig.AAPL/sig.SPY+.4,rtol=1e-9)
print('PASS: formation legs, exposure violations, monthly OLS, P&L, costs, t, attribution, source snapshot and cutoff')
