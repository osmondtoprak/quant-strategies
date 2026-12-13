"""Development only. Output is an excess-return index, after costs."""
from pathlib import Path
import hashlib
import numpy as np
import pandas as pd

D = Path(__file__).resolve().parent
GROUPS = dict(equities='SPY EFA EEM IWM', bonds='TLT IEF',
              commodities='GLD SLV USO UNG DBA', currencies='FXE FXY FXB FXA FXC')
LOCK = pd.Timestamp('2024-12-12')
NEAR = ['9/40','12/20','12/60','9/20']


def load():
    records = []
    def read(name):
        path = D/'local'/f'{name}.csv'
        s = pd.read_csv(path, index_col=0, parse_dates=True).iloc[:,0]
        assert s.index.is_unique and s.index.is_monotonic_increasing
        assert s.index.max() == LOCK-pd.Timedelta(days=1)
        records.append([name, s.index.min().date(), s.index.max().date(), s.count(),
                        hashlib.sha256(path.read_bytes()).hexdigest()])
        return s
    px = pd.concat([read(sym) for sym in ' '.join(GROUPS.values()).split()], axis=1).sort_index()
    assert len(px.columns)==16 and px.SPY.notna().all()
    assert all((s.loc[s.first_valid_index():]>0).all() for _,s in px.items())
    rate = read('rf').dropna().reindex(px.index, method='ffill', tolerance=pd.Timedelta(days=7))
    assert rate.notna().all()
    pd.DataFrame(records, columns=['input','start','end','observations','sha256']).to_csv(D/'inputs.csv',index=False)
    cash = rate.shift(1)*px.index.to_series().diff().dt.days/36500
    excess = px.pct_change(fill_method=None).sub(cash,axis=0)
    return px, excess


def targets(px, x, months, target, omit=None, capped=True):
    # The first observed close anchors each ETF's cumulative excess index.
    wealth = (1+x.fillna(0)).cumprod().where(px.notna())
    ends = px.groupby(px.index.to_period('M')).tail(1).index[:-1]
    signs = np.sign(wealth.loc[ends].pct_change(months,fill_method=None))
    sigma = (261*x.ewm(com=60,min_periods=60).var(bias=True)).pow(.5).loc[ends]
    raw = signs*target/sigma.where(sigma>0)
    if omit:
        raw[GROUPS[omit].split()] = np.nan
    w = raw.div(raw.count(axis=1).replace(0,np.nan),axis=0).dropna(how='all').fillna(0)
    if capped:
        w = w.div(w.abs().sum(axis=1).clip(lower=1),axis=0)
    return w


def simulate(x, w, start, delay=1, bps=10):
    fills = dict(zip(x.index.get_indexer(w.index)+delay,w.to_numpy()))
    amounts = np.zeros(x.shape[1])
    nav = 1.
    rows = []
    for i in range(start,len(x)):
        prev = nav
        day = x.iloc[i].to_numpy()
        assert np.isfinite(day[amounts!=0]).all()
        pnl = amounts*np.nan_to_num(day)
        nav += pnl.sum()
        amounts += pnl
        cost = 0.
        if i in fills or i==len(x)-1:
            dest = np.zeros_like(amounts) if i==len(x)-1 else fills[i]
            # Solve for desired post-cost exposure including liquidation.
            pre = nav
            for _ in range(12):
                cost = np.abs(dest*nav-amounts).sum()*bps/10000
                nav = pre-cost
            assert abs(cost-np.abs(dest*nav-amounts).sum()*bps/10000)<1e-10*pre
            amounts = dest*nav
        assert nav>0
        rows.append((nav/prev-1,cost/prev))
    return pd.DataFrame(rows,index=x.index[start:],columns=['net','cost'])


def stats(r):
    eq = (1+r).cumprod()
    m = (1+r).groupby(r.index.to_period('M')).prod()-1
    m = m[m.index<LOCK.to_period('M')]
    years = (r.index[-1]-r.index[0]).days/365.2425
    return dict(start=str(r.index[0].date()),end=str(r.index[-1].date()),
                net=eq.iloc[-1]-1,cagr=eq.iloc[-1]**(1/years)-1,
                vol=r.std()*np.sqrt(252),sharpe=r.mean()/r.std()*np.sqrt(252),
                dd=(eq/eq.cummax().clip(lower=1)-1).min(),months=len(m),
                t=m.mean()/m.std()*np.sqrt(len(m)))


def main():
    px,x = load()
    start = x.index.get_loc(targets(px,x,12,.4).index[0])+1
    tests = [(f'{k}/{v}',k,v,None,1,10) for k in [1,3,6,9,12] for v in [20,40,60]]
    tests += [('no '+g,12,40,g,1,10) for g in GROUPS]
    tests += [('double cost',12,40,None,1,20),('late',12,40,None,2,10)]
    for label in ['desk','factor']:
        results, daily, years = {}, {}, {}
        for name,k,v,omit,delay,bps in tests:
            w = targets(px,x,k,v/100,omit,label=='desk')
            sim = simulate(x,w,start,delay,bps)
            daily[name] = sim.net
            results[name] = stats(sim.net)
            if name=='12/40':
                w.to_csv(D/f'{label}_targets.csv')
                sim.to_csv(D/f'{label}_daily.csv')
                for yr in [2008,2020,2022]:
                    years[yr] = stats(sim.net.loc[str(yr)])
        a = pd.DataFrame(results).T
        a['pass'] = a.net>0
        a.loc[NEAR,'pass'] &= a.loc[NEAR,'sharpe']>=a.at['12/40','sharpe']/2
        a.at['12/40','pass'] = bool(a.at['12/40','pass'] and a.at['12/40','t']>2)
        a.to_csv(D/f'{label}.csv')
        pd.DataFrame(years).T.to_csv(D/f'{label}_years.csv')
        monthly = (1+pd.DataFrame(daily)).resample('ME').prod()-1
        monthly.index = monthly.index.strftime('%Y-%m')
        monthly.to_csv(D/f'{label}_monthly.csv')
        print(label, a.index[~a['pass']].tolist())
        print(pd.read_csv(D/f'{label}.csv',index_col=0)[['cagr','vol','sharpe','dd','t']].round(4))
        print(pd.read_csv(D/f'{label}_years.csv',index_col=0).round(4).to_string())


if __name__=='__main__':
    main()
