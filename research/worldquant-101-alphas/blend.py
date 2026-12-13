"""Select, prune and weight on the development sample only."""
import json
from market import D,L,np,pd,getdata,proxy
from screen import spearman,score,A
from book import Engine,stats

def fit(universe,kind,data,labels,stats_df):
    candidates=stats_df[stats_df.qualified&(stats_df.source==kind)].sort_values(['ic1','id'],ascending=[False,True])
    comparisons=[]
    decisions=[]
    retained={}
    ranks={}
    for r in candidates.itertuples():
        name=int(r.id)
        x=pd.DataFrame(np.load(L/universe/f'{kind}_{name}.npy'),index=data['close'].index,columns=data['close'].columns)
        x=x.loc['2013':]
        reason=None
        for better,other in ranks.items():
            rho=spearman(x,other)
            value=rho.mean()
            comparisons.append(dict(universe=universe,source=kind,id=name,better=better,
                                    correlation=value,days=int(rho.count()),above_07=value>.7))
            if value>.7 and reason is None:reason=better
        if reason is None:
            retained[name]=max(r.ic1,0.)
            ranks[name]=x
        decisions.append(dict(universe=universe,source=kind,id=name,years_pass=r.years_pass,ic=r.ic1,
                              positive=r.positive_share,ic5=r.ic5,ic10=r.ic10,day5=r.day5,day10=r.day10,
                              turnover=r.turnover_day,drop_for=reason))
    total=sum(retained.values())
    weights={str(k):float(v/total) for k,v in retained.items() if v>0}
    for r in decisions:
        r['weight']=weights.get(str(r['id']),0.)
    if weights: assert abs(sum(weights.values())-1)<1e-12
    return weights,comparisons,decisions

def composite(data,groups,weights,kind='direct'):
    """Apply already fitted coefficients, without factoring in any outcome."""
    assert weights
    num=np.zeros_like(data['close'].values)
    den=np.zeros_like(num)
    px=proxy(data,kind)
    for i,weight in weights.items():
        assert ('vwap' in A.compile_alpha(int(i))[1])==(kind!='direct')
        signal=score(int(i),data,groups,px)
        rank=signal.rank(axis=1,pct=True)
        z=rank.sub(rank.mean(axis=1),axis=0).div(rank.std(axis=1,ddof=0).replace(0,np.nan),axis=0)
        z.loc[~(rank.max(axis=1)>rank.min(axis=1))]=np.nan
        valid=np.isfinite(z.values)
        num+=np.where(valid,z.values,0.)*weight
        den+=valid*weight
    raw=np.divide(num,den,out=np.full_like(den,np.nan),where=den>0)
    return pd.DataFrame(raw,index=data['close'].index,columns=data['close'].columns)

def pretest(u,groups,data,fitted):
    engine=Engine(data)
    results=[]
    daily={}
    def record(sig,case,tail=.1,bps=10,mode='close'):
        series=engine.trade(sig,bps,mode,tail)
        results.append(dict(universe=u,case=case,tail=tail,bps=bps,execution=mode,**stats(series)))
        daily[case]=series.net
        if case=='base':
            series.to_csv(D/f'{u}_prelock_base.csv')
    if fitted['direct']:
        sig=composite(data,groups,fitted['direct'])
        record(sig,'base')
        record(sig,'doubled',bps=20)
        record(sig,'next_open',mode='open')
        record(sig,'same_close',mode='same')
        for tail in [8,9,11,12]:record(sig,f'tail_{tail}',tail=tail/100)
        if len(fitted['direct'])==1:
            ref=pd.read_pickle(L/u/f'direct_{next(iter(fitted["direct"]))}.pkl')
            np.testing.assert_allclose(ref.net,daily['base'],atol=1e-12)
    if fitted['OHLC4']:
        for kind in ['OHLC4','HLC3']:
            sig=composite(data,groups,fitted['OHLC4'],kind)
            record(sig,'proxy_'+kind)
    if daily:pd.DataFrame(daily).to_csv(D/f'{u}_development.csv')
    return results

def main():
    assert not (L/'opened').exists()
    rows=[]
    decisions=[]
    pairs=[]
    all_weights={}
    for u in ['repo65','sp500']:
        d,t=getdata(u)
        universe_weights={}
        summary=pd.read_csv(D/f'{u}_summary.csv')
        for kind in ['direct','OHLC4','HLC3']:
            weights,c,log=fit(u,kind,d,t,summary)
            decisions.extend(log)
            pairs.extend(c)
            universe_weights[kind]=weights
        rows.extend(pretest(u,t,d,universe_weights))
        all_weights[u]=universe_weights['direct']
    pd.DataFrame(pairs,columns=['universe','source','id','better','correlation','days','above_07']).to_csv(D/'correlations.csv',index=False)
    p=pd.DataFrame(decisions)
    p.to_csv(D/'selection.csv',index=False)
    final=p[(p.source=='direct')&(p.weight>0)]
    final.to_csv(D/'survivors.csv',index=False)
    a=pd.DataFrame(rows)
    a.to_csv(D/'attacks.csv',index=False)
    (D/'weights.json').write_text(json.dumps(all_weights,indent=2)+'\n')
    print('Survivors',final[['universe','id','ic','weight']].round(6).to_string(index=False))
    print(a[['universe','case','cagr','sharpe','t','turnover_day']].round(4).to_string(index=False))
if __name__=='__main__':main()
