"""Reconcile stored trades against daily cash accounting and independent fits."""
from pathlib import Path
from inputs import load,D,L,np,pd,stocks,symbols,etfs,u
from strategy import orders
assert (D/'original.py').read_bytes()==Path('strategies/avellaneda-lee-stat-arb/strategy.py').read_bytes()
frozen=(D/'inputs.csv').read_bytes()
r,rf=load()
assert (D/'inputs.csv').read_bytes()==frozen
assert r.index[-1]==pd.Timestamp('2024-12-11')
grid=pd.read_csv(D/'daily_grid.csv',index_col=0,parse_dates=True)
a=pd.read_csv(D/'summary.csv')
assert len(a)==26 and (a.gate=='fail').sum()==24
for g in a.itertuples():
    ret=grid[f'{g.model}_{g.window}_{g.entry}_{g.bps}_{g.lag}']
    monthly=np.expm1(np.log1p(ret).groupby(ret.index.to_period('M')).sum()).iloc[:-1]
    np.testing.assert_allclose(monthly.mean()/monthly.std()*np.sqrt(len(monthly)),g.t)
    np.testing.assert_allclose(ret.mean()/ret.std()*np.sqrt(252),g.sharpe)
    curve=np.r_[1,(1+ret).cumprod()]
    np.testing.assert_allclose((curve/np.maximum.accumulate(curve)-1).min(),g.dd)
    assert curve[-1]<1
print('All grid and timing return series reconciled')
for model in ['ETF','PCA']:
    day=pd.read_csv(D/f'{model}_daily.csv',index_col=0,parse_dates=True)
    trades=pd.read_csv(D/f'{model}_trades.csv',parse_dates=['open','close'])
    hedge=pd.read_csv(D/f'{model}_hedges.csv',index_col=0,parse_dates=True)
    dates=day.index
    w=np.zeros((len(day),len(symbols)))
    for q in trades.itertuples():
        i,j=dates.get_loc(q.open),dates.get_loc(q.close)
        assert j-i==q.days and i<j
        k=stocks.index(q.stock)
        assert not w[i:j,k].any()
        w[i:j,k]=q.side/len(stocks)
    assert day.gross.max()<1
    w[:,len(stocks):]=hedge.to_numpy()
    np.testing.assert_allclose(np.abs(w).sum(1),day.gross,atol=1e-12)
    assert not w[-1].any() and day.cost.iloc[-1]>0
    prior=np.zeros(len(symbols))
    cash=1.
    nav=1.
    for i,(rr,rate) in enumerate(zip(r.loc[dates].fillna(0).values,rf.loc[dates])):
        marked=prior*(1+rr)
        before=marked.sum()+cash*(1+rate)
        after=before-day.cost.iloc[i]*nav
        delta=w[i]*after-marked
        assert abs(np.abs(delta).sum()*.001-day.cost.iloc[i]*nav)<1e-11
        assert abs(np.abs(delta[len(stocks):]).sum()/before-day.hedge_turn.iloc[i])<1e-10
        assert abs(after/nav-1-rate-day.net.iloc[i])<1e-11
        nav=after
        prior=w[i]*nav
        cash=nav-prior.sum()
    print(model,'stock durations, hedge notional, costs and cash ledger verified')
    for n in [60,120]:
        stored=np.load(L/f'{model}{n}.npy')
        for j in [0,1911,5070,len(day)-2]:
            t=r.index.get_loc(dates[j])
            window=r.iloc[t-252:t]
            stocks_ok=window[stocks].dropna(axis=1)
            valid=stocks_ok.columns
            if model=='PCA':
                ev,V=np.linalg.eigh(stocks_ok.corr().values)
                factors=stocks_ok.values@(V[:,-15:]/stocks_ok.std().values[:,None])
            means=[]; sigmas=[]; slopes=[]
            for name in valid:
                x=window[name].values[-n:]
                hedge_sym='SPY' if model=='PCA' else u['SECTOR_OF'][name]
                h=window[hedge_sym].values[-n:]
                slopes.append(np.cov(x,h)[0,1]/h.var(ddof=1))
                design=np.column_stack((np.ones(n),factors[-n:] if model=='PCA' else h))
                res=x-design@np.linalg.lstsq(design,x,rcond=None)[0]
                path=res.cumsum()
                fit=np.column_stack((np.ones(n-1),path[:-1]))
                c,b=np.linalg.lstsq(fit,path[1:],rcond=None)[0]
                ok=b>0 and -252*np.log(b)>8.4
                means.append(c/(1-b) if ok else np.nan)
                sigmas.append((path[1:]-c-b*path[:-1]).std()/np.sqrt(1-b*b) if ok else np.nan)
            ids=[stocks.index(name) for name in valid]
            np.testing.assert_allclose(stored[j,0,ids],(np.nanmean(means)-means)/np.array(sigmas),atol=1e-7)
            np.testing.assert_allclose(stored[j,1,ids],slopes,atol=1e-9)
print('Independent correlation, regression, OU, centering and lag checks passed')
# Strict cutoffs, invalid-score liquidation, no direct flip.
s=np.zeros((9,2,len(stocks)))
s[:,0,0]=[-1.25,-1.26,-.5,-.49,1.26,.75,np.nan,0,0]
_,state=orders(s,'ETF',1.25,1)
assert state[:,0].tolist()==[0,1,1,0,-1,-1,0,0]
print('Threshold checks passed')
