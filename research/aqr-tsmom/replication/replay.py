"""Run 1 independent, pre-lock-only replication. No import of the original engine."""
from pathlib import Path
from hashlib import sha256
from itertools import product
import numpy as np
import pandas as pd

OUT=Path(__file__).resolve().parent
ROOT=OUT.parent
STOP=pd.Timestamp('2024-12-12')
CLASSES=dict(equities='SPY EFA EEM IWM',bonds='TLT IEF',commodities='GLD SLV USO UNG DBA',currencies='FXE FXY FXB FXA FXC')
COLUMNS=' '.join(CLASSES.values()).split()
LOOKBACKS=[1,3,6,9,12]

def inputs():
    records=pd.read_csv(ROOT/'inputs.csv',index_col=0)
    series={}
    for item in COLUMNS+['rf']:
        path=ROOT/'local'/f'{item}.csv'
        assert sha256(path.read_bytes()).hexdigest()==records.at[item,'sha256']
        a=pd.read_csv(path,index_col=0,parse_dates=True).iloc[:,0]
        assert a.index.max()==STOP-pd.Timedelta(days=1) and a.index.is_unique
        series[item]=a
    rf=series.pop('rf').dropna()
    price=pd.DataFrame(series).sort_index()
    dates=price.index
    assert price.SPY.notna().all() and all((s.dropna()>0).all() and s.loc[s.first_valid_index():].notna().all() for _,s in price.items())
    # Use the most recently published yield as of the prior session.
    pos=rf.index.searchsorted(dates[:-1],side='right')-1
    assert min(pos)>=0 and (dates[:-1]-rf.index[pos]).days.max()<=7
    cash=np.r_[0.,rf.to_numpy()[pos]*np.diff(dates.to_numpy().astype('datetime64[D]')).astype(float)/36500]
    raw=price.to_numpy()
    moves=np.vstack([np.full(raw.shape[1],np.nan),raw[1:]/raw[:-1]-1])
    return dates,raw,moves,cash

def independent_signals(dates,raw,excess):
    # Explicit weighted deviations rather than a rolling variance API.
    labels=dates.to_period('M')
    ends=np.flatnonzero(labels[:-1]!=labels[1:])
    decay=60/61
    hist=np.where(np.isfinite(excess),excess,0)
    sigmas=[]
    for i in ends:
        weight=decay**np.arange(i,-1,-1,dtype=float)[:,None]
        good=np.isfinite(excess[:i+1])
        norm=(weight*good).sum(0)
        norm[good.sum(0)<60]=np.nan
        series=hist[:i+1]
        mean=(weight*series).sum(0)/norm
        var=(weight*good*(series-mean)**2).sum(0)/norm
        sigmas.append(np.sqrt(261*var))
    sigmas=np.array(sigmas)
    ratio=np.full((len(LOOKBACKS),len(ends),raw.shape[1]),np.nan)
    for k,months in enumerate(LOOKBACKS):
        for j in range(months,len(ends)):
            begin,end=ends[j-months],ends[j]
            assert labels[end].ordinal-labels[begin].ordinal==months
            growth=(1+excess[begin+1:end+1]).prod(0)
            ratio[k,j]=np.sign(growth-1)/sigmas[j]
    return ends,ratio

def make_weights(ends,ratio):
    meta=[]
    weights=[]
    for style,k,v,omit in product(['desk','factor'],LOOKBACKS,[20,40,60],['all',*CLASSES]):
        b=ratio[LOOKBACKS.index(k)].copy()
        if omit!='all':
            b[:,[COLUMNS.index(s) for s in CLASSES[omit].split()]]=np.nan
        n=np.isfinite(b).sum(axis=1).clip(min=1)
        w=np.nan_to_num(b)*v/100/n[:,None]
        if style=='desk':
            w=w/np.maximum(1,np.abs(w).sum(1))[:,None]
        weights.append(w)
        meta.append((style,k,v,omit))
    return np.array(weights).transpose(1,0,2),pd.DataFrame(meta,columns=['sizing','lookback','target','omit'])

def ledger(dates,moves,cash,ends,weights,start,lag,fee,actual):
    """Excess-index and funded ETF ledgers. Track cash and holdings separately."""
    count=weights.shape[1]
    opening=ends[start]+min(lag,1)
    schedule={int(ends[j]+lag):j for j in range(start,len(ends)) if ends[j]+lag<len(dates)-1}
    pos=np.zeros((count,moves.shape[1]))
    money=np.ones(count)
    nav=money.copy()
    pnl=np.empty((len(dates)-opening,count))
    cost=np.zeros_like(pnl)
    for i in range(opening,len(dates)):
        assert not (np.isnan(moves[i]) & np.any(pos!=0,axis=0)).any()
        rate=cash[i] if actual else 0.
        pos*=1+np.nan_to_num(moves[i] if actual else moves[i]-cash[i])
        money*=1+rate
        pre=pos.sum(1)+money
        after=pre
        if i in schedule or i==len(dates)-1:
            target=weights[schedule[i]] if i in schedule else np.zeros_like(pos)
            # On each linear segment, solve explicitly for post-cost equity.
            for _ in range(8):
                direction=np.sign(target*after[:,None]-pos)
                nxt=(pre+fee*(direction*pos).sum(1))/(1+fee*(direction*target).sum(1))
                if np.allclose(nxt,after,atol=1e-14,rtol=1e-14):
                    after=nxt
                    break
                after=nxt
            new=target*after[:,None]
            charge=fee*np.abs(new-pos).sum(1)
            assert np.allclose(pre-after,charge,atol=1e-12,rtol=1e-10)
            cost[i-opening]=charge/nav
            money-=charge+(new-pos).sum(1)
            pos=new
        assert after.min()>0
        pnl[i-opening]=after/nav-1-rate
        nav=after
    assert (pos==0).all()
    return pd.DataFrame(pnl,index=dates[opening:]),cost

def stats(r,charges):
    curve=(1+r).cumprod()
    monthly=(1+r).groupby(r.index.strftime('%Y-%m')).prod()-1
    full=monthly.iloc[:-1] if r.index[-1].month==12 and r.index[-1].day<28 else monthly
    if r.index[0].day>=25: full=full.iloc[1:]
    years=(r.index[-1]-r.index[0]).days/365.2425
    out=pd.DataFrame(dict(start=str(r.index[0].date()),end=str(r.index[-1].date()),
                          net=curve.iloc[-1]-1,cagr=curve.iloc[-1]**(1/years)-1,
                          vol=r.std()*np.sqrt(252),sharpe=r.mean()/r.std()*np.sqrt(252),
                          dd=(curve/curve.cummax().clip(lower=1)-1).min(),
                          months=len(full),t=full.mean()/full.sem(),
                          annual_charges=charges.mean(0)*252))
    return out,monthly

def original_name(row,lag,bps):
    k,v,o=row.lookback,row.target,row.omit
    if lag==1 and bps==10 and o=='all':return f'{k}/{v}'
    if k==12 and v==40:
        if lag==1 and bps==10:return 'no '+o
        if o=='all' and lag==1 and bps==20:return 'double cost'
        if o=='all' and lag==2 and bps==10:return 'late'
    return None

def main():
    dates,raw,moves,cash=inputs()
    ends,ratio=independent_signals(dates,raw,moves-cash[:,None])
    first=np.flatnonzero(np.isfinite(ratio[-1]).any(1))[0]
    common=np.flatnonzero(np.isfinite(ratio[-1]).all(1))[0]
    w,meta=make_weights(ends,ratio)
    baseline=(meta.lookback==12)&(meta.target==40)&(meta.omit=='all')
    checks=[]
    reference={}
    for style in ['desk','factor']:
        j=meta.index[baseline&(meta.sizing==style)][0]
        reference[style]=pd.read_csv(ROOT/f'{style}_monthly.csv',index_col=0)
        expected=pd.read_csv(ROOT/f'{style}_targets.csv',index_col=0,parse_dates=True)
        assert expected.index.equals(dates[ends[first:]])
        delta=np.max(np.abs(w[first:,j]-expected[COLUMNS].values))
        checks.append([style,'target',len(expected)*len(COLUMNS),delta])
    tests=[]
    yearcases=[]
    for sample,start,actual in [('matched',first,False),('funded',first,True),('common',common,False)]:
        for lag,bps in product([1,2],[10,20]):
            r,cost=ledger(dates,moves,cash,ends,w,start,lag,bps/1e4,actual)
            out,monthly=stats(r,cost)
            out=pd.concat([meta,out],axis=1).assign(sample=sample,delay=lag,bps=bps)
            names=[original_name(m,lag,bps) for m in meta.itertuples()]
            out['original_test']=names
            tests.append(out)
            if sample=='matched':
                for j,name in enumerate(names):
                    if not name:continue
                    style=meta.at[j,'sizing']
                    truth=reference[style][name]
                    assert truth.index.equals(monthly.index)
                    checks.append([style,name,len(monthly),float(np.max(np.abs(monthly[j]-truth)))])
                    if name=='12/40':
                        day=pd.read_csv(ROOT/f'{style}_daily.csv',index_col=0,parse_dates=True)
                        assert r.index.equals(day.index)
                        for field,source in [('daily_net',day.net-r[j]),('daily_cost',day.cost-cost[:,j])]:
                            checks.append([style,field,len(day),np.abs(source).max()])
            if lag==1 and bps==10 and sample!='common':
                for year in (2008,2020,2022):
                    mask=r.index.year==year
                    st,_=stats(r[mask],cost[mask])
                    yearcases.append(pd.concat([meta,st],axis=1).loc[baseline].assign(sample=sample,year=year))
    r,cost=ledger(dates,moves,cash,ends,w,first,0,.001,False)
    same,_=stats(r,cost)
    same=pd.concat([meta,same],axis=1).loc[baseline].assign(sample='same_close',delay=0,bps=10)
    a=pd.concat(tests+[same],ignore_index=True)
    a['positive']=a.net>0
    table=pd.DataFrame(checks,columns=['sizing','check','values','max_error'])
    assert len(table)==48 and table.max_error.max()<1e-9
    table.to_csv(OUT/'validation.csv',index=False)
    a.to_csv(OUT/'all_cases.csv',index=False)
    pd.concat(yearcases).to_csv(OUT/'calendar_years.csv',index=False)
    grouped=a.groupby(['sample','sizing']).positive.agg(['size','sum']).rename(columns={'size':'cases','sum':'positive'})
    grouped['lost']=grouped.cases-grouped.positive
    grouped.to_csv(OUT/'interaction_counts.csv')
    sub=a[a.original_test.notna()]
    sub.to_csv(OUT/'requested.csv',index=False)
    gate=sub[(sub['sample']=='matched')&(sub.sizing=='desk')]
    assert len(gate)==21 and (~gate.positive).any()
    print('max absolute discrepancy',table.max_error.max(), 'values checked',table['values'].sum())
    print(grouped)
    print(a[(a.lookback==12)&(a.target==40)&(a.bps==10)&(a.delay<2)&a.omit.isin(['equities','all'])][['sample','sizing','omit','start','cagr','sharpe','dd','t']].round(4).to_string(index=False))
if __name__=='__main__':main()
