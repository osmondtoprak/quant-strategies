"""Frazzini–Pedersen BAB, formation weights and net calendar-month accounting."""
from prepare import D,L,t,pd,np

def legs(b,trim=False):
    z=b.rank()
    dz=z-z.mean()
    assert len(b)>=2 and dz.abs().sum()>0
    lo=(-dz).clip(lower=0)
    hi=dz.clip(lower=0)
    if trim:
        lo.loc[lo.nlargest(5).index]=0
        hi.loc[hi.nlargest(5).index]=0
    lo/=lo.sum()
    hi/=hi.sum()
    assert lo@b>0 and hi@b>0
    return lo/(lo@b)-hi/(hi@b)

def weights(b,test):
    if test=='sector':
        parts=[legs(g) for _,g in b.groupby(t.sector) if g.nunique()>1]
        w=pd.concat(parts)/len(parts)
        assert ((w*b).groupby(t.sector).sum().abs()<1e-9).all()
        return w.reindex(b.index,fill_value=0)
    return legs(b,test=='drop5')

def simulate(universe,test,raw,ret):
    shrink={'shrink50':.5,'shrink80':.8}.get(test,.6)
    fee=.002 if test=='doubleCost' else .001
    names=raw.columns
    idx=ret.index
    plan={}
    records=[]
    for date,row in raw.iterrows():
        b=(row*shrink+1-shrink).dropna()
        if test=='admission':
            b=b[t.added.loc[b.index]<=date]
        w=weights(b,test)
        long=w.clip(lower=0)
        short=(-w).clip(lower=0)
        assert np.allclose([long@b,short@b],[1,1])
        if test=='desk':
            w=w/w.abs().sum()
        fill=idx.get_loc(date)+1
        plan[fill]=(w.reindex(names,fill_value=0).values,b.reindex(names,fill_value=0).values)
        records.append(dict(month=idx[fill].strftime('%Y-%m'),signal=date.date(),fill=idx[fill].date(),
            eligible=len(b),long_count=(w>0).sum(),short_count=(w<0).sum(),
            raw_low=1/long.sum(),raw_high=1/short.sum(),gross=w.abs().sum(),
            target_long=w.clip(lower=0)@b,target_short=w.clip(upper=0)@b,target_net=w@b))
    nav=1.
    pos=np.zeros(len(names))
    bet=pos.copy()
    days=[]
    contrib=[]
    array=ret[names].values
    first=min(plan)
    for i in range(first,len(idx)):
        previous=nav
        assert np.isfinite(array[i,pos!=0]).all()
        pnl=pos*np.nan_to_num(array[i])
        long=pnl[pos>0].sum()
        short=pnl[pos<0].sum()
        pos+=pnl
        nav+=pnl.sum()
        drift=pos@bet/nav
        charge=0.
        if i in plan or i==len(idx)-1:
            if i==len(idx)-1:
                target=np.zeros_like(pos)
            else:
                target,bet=plan[i]
            pre=nav
            for _ in range(12):
                charge=np.abs(target*nav-pos).sum()*fee
                nav=pre-charge
            assert abs(charge-fee*np.abs(target*nav-pos).sum())<1e-10*pre
            pos=target*nav
        assert nav>0
        days.append([previous,long/previous,short/previous,charge/previous,nav/previous-1,drift,pos@bet/nav])
        contrib.append(pnl)
    daily=pd.DataFrame(days,index=idx[first:],columns=['opening','long','short','cost','net','before_fill','after_fill'])
    daily['spy']=ret.SPY
    daily.index.name='date'
    key=daily.index.strftime('%Y-%m')
    month=pd.DataFrame(records).set_index('month')
    byname=pd.DataFrame(contrib,index=daily.index,columns=names).groupby(key).sum()
    for k,g in daily.groupby(key):
        nav0=g.opening.iloc[0]
        m=g.spy
        for col in ['long','short','net']:
            month.loc[k,'realized_'+col]=g[col].cov(m)/m.var()
        for col in ['long','short','cost']:
            month.loc[k,col+'_contribution']=g[col]@g.opening/nav0
        month.loc[k,'peak_est_abs']=g[['before_fill','after_fill']].abs().max().max()
        month.loc[k,'net']=(1+g.net).prod()-1
        byname.loc[k]/=nav0
    assert np.allclose(byname.sum(axis=1)-month.cost_contribution,month.net)
    month['complete']=month.index!='2024-12'
    month['realized_breach']=month.realized_net.abs()>.1
    month['estimated_breach']=month.peak_est_abs>.1
    if test in ['base','desk']:
        daily.to_csv(D/f'{universe}_{test}_daily.csv')
        if test=='base':
            byname.to_csv(D/f'{universe}_attribution.csv')
            pd.DataFrame([p[0] for p in plan.values()],columns=names,index=month.index).to_csv(D/f'{universe}_targets.csv')
    m=month[month.complete]
    eq=(1+daily.net).cumprod()
    yrs=(daily.index[-1]-daily.index[0]).days/365.2425
    summary=dict(universe=universe,test=test,cagr=eq.iloc[-1]**(1/yrs)-1,vol=daily.net.std()*np.sqrt(252),
        sharpe=daily.net.mean()/daily.net.std()*np.sqrt(252),dd=(eq/eq.cummax().clip(lower=1)-1).min(),
        t=m.net.mean()/m.net.sem(),months=len(m),targetMax=month.target_net.abs().max(),
        driftMax=month.peak_est_abs.max(),driftFails=month.estimated_breach.sum(),
        realizedFails=m.realized_breach.sum(),realizedMax=m.realized_net.abs().max(),
        worst=m.net.idxmin(),loss=m.net.min(),min_names=month.eligible.min(),max_names=month.eligible.max())
    return summary,month.assign(universe=universe,test=test).reset_index()

if __name__=='__main__':
    ret=pd.read_pickle(L/'excess.pkl')
    assert ret.index.max()==pd.Timestamp('2024-12-11')
    stats,months=[],[]
    for u,names in [('repo65',t.index[t.repo]),('sp500',t.index)]:
        for test in ['base','half','double','shrink50','shrink80','sector','doubleCost','drop5','admission','desk']:
            scale={'half':.5,'double':2}.get(test,1)
            raw=pd.read_pickle(L/f'beta{scale}.pkl')[names]
            row,m=simulate(u,test,raw,ret)
            stats.append(row)
            months.append(m)
    a=pd.DataFrame(stats)
    a['screen']=(a.cagr>0)&(a.driftFails==0)&(a.realizedFails==0)&(a.targetMax<=.1)
    for u in a.universe.unique():
        base=(a.universe==u)&(a.test=='base')
        near=(a.universe==u)&a.test.isin(['half','double','shrink50','shrink80'])
        a.loc[near,'screen'] &= a.loc[near,'sharpe']>=a.loc[base,'sharpe'].iloc[0]/2
        a.loc[base,'screen'] &= a.loc[base,'t']>2
    a.to_csv(D/'summary.csv',index=False)
    pd.concat(months).to_csv(D/'monthly.csv',index=False)
    print(a.round(3).to_string(index=False))
