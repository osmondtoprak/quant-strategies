"""Independent checks of the saved cross sections, labels, filters, timings and dollar ledger."""
import json
from hashlib import sha256
import numpy as np
import pandas as pd
from market import getdata,D,L,CUT,members
from screen import A,score
from blend import composite
from book import Engine,targets

def read(file):return pd.read_csv(D/file,index_col=0,parse_dates=True)
def maxerr(a,b,tol=2e-9):
    np.testing.assert_allclose(a,b,rtol=0,atol=tol,equal_nan=True)
    return np.nanmax(np.abs(np.asarray(a)-np.asarray(b)),initial=0)

def check_screen(u):
    summary=pd.read_csv(D/f'{u}_summary.csv')
    years=pd.read_csv(D/f'{u}_annual.csv')
    audit=pd.read_csv(D/'formula_audit.csv').set_index('id')
    assert len(audit)==101 and (audit.text_check=='pass').all()
    assert summary.id.nunique()==101 and len(summary)==144
    assert (summary.source.ne('direct').to_numpy()==audit.uses_vwap.loc[summary.id].to_numpy()).all()
    assert not summary.duplicated(['source','id']).any()
    idx=lambda q:'A'+q.id.astype(str).str.zfill(3)+'_'+q.source
    years['code']=idx(years)
    summary.index=idx(summary)
    y=years.set_index(['year','code'])
    max_delta=0
    for m in ['ic1','ic5','ic10','day5','day10','net','turnover']:
        x=read(f'{u}_{m}.csv.gz')
        assert x.index.max()<pd.Timestamp(CUT) and x.index.is_unique and x.index.is_monotonic_increasing
        assert len(x)==summary.sessions.iloc[0] and (x.columns==summary.index).all()
        assert not np.isinf(x.values).any()
        if m in ('ic1','ic5','ic10','day5','day10'):
            assert x.abs().max().max()<=1
            assert x.iloc[-int(''.join(i for i in m if i.isdigit())):].isna().all().all()
        if m=='turnover': assert (x>=0).all().all()
        if m=='net':assert (x>-1).all().all()
        f='turnover_day' if m=='turnover' else m
        def agg(z):return (1+z).prod()-1 if m=='net' else z.mean()
        if m=='ic1':
            assert (summary.valid_days==x.count()).all()
            maxerr(summary.positive_share,x.gt(0).sum()/x.count())
        max_delta=max(max_delta,maxerr(summary[f],agg(x)))
        for yr,part in x.groupby(x.index.year):
            expected=y.loc[yr].loc[x.columns]
            max_delta=max(max_delta,maxerr(expected[f],agg(part)))
            if m=='ic1':
                assert (expected.n==part.count()).all()
                maxerr(expected.positive_share,part.gt(0).sum()/part.count())
                assert (expected.win==((part.count()>=126)&(part.mean()>.01))).all()
    count=years.groupby('code').win.sum().loc[summary.index]
    assert (summary.years_pass==count).all()
    assert (summary.qualified==(count>=.7*years.year.nunique())).all()
    return dict(series=len(summary),annual_rows=len(years),daily_sessions=len(x),max_reaggregation_error=max_delta)

def independent_ledger(d,sig,mode,bps):
    # Keep dollar positions and cash. Solve fee by bracketing the post-trade balance.
    px=d['close']
    i0=px.index.searchsorted('2013-01-01')
    # Use total-return-adjusted prices and adjusted units.
    fill=d['open' if mode=='open' else 'close'].to_numpy()
    mark=px.to_numpy()
    live=d['volume'].gt(0).to_numpy()
    nav=cash=1.
    positions=np.zeros(px.shape[1])
    answers=[]
    for i in range(i0,len(px)):
        rank=sig.iloc[i-int(mode!='same')].to_numpy()
        names=np.flatnonzero(np.isfinite(rank))
        ranked=names[np.argsort(rank[names],kind='stable')]
        k=len(names)//10 if len(names)>=20 and np.ptp(rank[names])>0 and i+1<len(px) else 0
        bids=ranked[len(names)-k:]
        offers=ranked[:k]
        bids=bids[live[i,bids]]
        offers=offers[live[i,offers]]
        before=positions*np.nan_to_num(fill[i])
        assert np.isfinite(fill[i][positions!=0]).all()
        equity=cash+before.sum()
        fixed=before.copy()
        fixed[live[i]]=0.
        held_long=fixed.clip(min=0).sum()
        held_short=-fixed.clip(max=0).sum()
        lo,hi=0,equity
        for _ in range(48):
            after=(lo+hi)/2
            wanted=fixed.copy()
            if len(bids): wanted[bids]=max(after/2-held_long,0)/len(bids)
            if len(offers): wanted[offers]=-max(after/2-held_short,0)/len(offers)
            flow=wanted-before
            cost=np.abs(flow).sum()*bps/10000
            if after+cost>equity: hi=after
            else: lo=after
        cash-=flow.sum()+cost
        positions=np.divide(wanted,fill[i],out=np.zeros_like(wanted),where=wanted!=0)
        value=cash+np.nansum(positions*mark[i])
        answers.append([value/nav-1,np.abs(flow).sum()/equity,cost/nav])
        nav=value
    assert not positions.any()
    return np.asarray(answers)

def check_portfolio(u,weights):
    d,groups=getdata(u,need_cap=False)
    sig=composite(d,groups,weights)
    assert '56' not in weights and all('vwap' not in A.compile_alpha(int(i))[1] for i in weights)
    assert not sig.isna().all(axis=1).loc['2013':].any()
    cases=read(u+'_development.csv')
    q=Engine(d)
    assert q.dates.equals(cases.index)
    # Discard later input, and prove the same signals are produced without it.
    prefix={k:v.loc[:'2020-12-31'] for k,v in d.items()}
    sample=composite(prefix,groups,weights)
    sdiff=maxerr(sample,sig.loc[sample.index],1e-11)
    assert np.array_equal(targets(sample),targets(sig.loc[sample.index]))
    ic=read(f'{u}_ic1.csv.gz')
    nchecks=0
    max_ic=0
    for item in weights:
        raw=score(int(item),d,groups)
        for i in range(q.first,len(sig)-1,17):
            a=raw.iloc[i]
            b=d['close'].iloc[i+1]/d['close'].iloc[i]-1
            z=pd.concat([a,b],axis=1).dropna().rank()
            r=z.iloc[:,0].corr(z.iloc[:,1]) if len(z)>=20 else np.nan
            max_ic=max(max_ic,maxerr(r,ic.at[raw.index[i],f'A{int(item):03}_direct']))
            nchecks+=1
    max_net=max_traded=max_cost=0
    for cname,method,bps in [('base','close',10),('doubled','close',20),('next_open','open',10),('same_close','same',10)]:
        test=independent_ledger(d,sig,method,bps)
        stored=q.trade(sig,bps,method)
        max_net=max(max_net,maxerr(test[:,0],cases[cname],1e-11),maxerr(stored.net,cases[cname],1e-11))
        max_traded=max(max_traded,maxerr(test[:,1],stored.turnover,1e-11))
        max_cost=max(max_cost,maxerr(test[:,2],stored.cost,1e-11))
    # Cached scores preserve the historical decisions while admitting new entrants later.
    sig.to_pickle(L/f'{u}_fitted.pkl')
    info=pd.DataFrame({'date':sig.index[-1],'symbol':sig.columns,'score':sig.iloc[-1].values,
                       'first_locked_target':targets(sig.iloc[-1:])[0]})
    info.to_csv(D/f'{u}_boundary.csv',index=False)
    return dict(prefix_error=sdiff,independent_ic_days=nchecks,ic_max_error=max_ic,ledger_days=4*len(q.dates),
                net_max_error=max_net,turnover_max_error=max_traded,cost_max_error=max_cost)

def main():
    assert not (L/'opened').exists()
    manual=pd.read_csv(D/'manual_checks.csv')
    assert len(manual)==10 and manual.mask_mismatches.sum()==manual['errors_over_1e-9'].sum()==0
    assert members.index.is_unique and members.repo.sum()==65 and len(members)==503
    weights=json.loads((D/'weights.json').read_text())
    selected=pd.read_csv(D/'survivors.csv')
    rows=[]
    for u,series in weights.items():
        q=selected[selected.universe==u].set_index('id')
        assert set(map(int,series))==set(q.index) and len(q)>0
        for k,w in series.items(): assert abs(q.loc[int(k),'ic']/q.ic.sum()-w)<1e-12
        record=check_screen(u)
        record.update(check_portfolio(u,series))
        print(u,record,flush=True)
        rows.append(dict(universe=u,**record))
    pd.DataFrame(rows).to_csv(D/'validation.csv',index=False)
if __name__=='__main__':main()
