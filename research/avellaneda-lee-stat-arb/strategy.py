"""Daily stock and hedge execution, charged on actual drift-adjusted trades."""
from signals import N,models,windows,mapping,etfs,stocks,D,L,load,np,pd
BANDS=(1.,1.25,1.5)

def orders(est,model,band,lag):
    s=est[:-1,0] if lag else est[1:,0]
    b=est[:-1,1] if lag else est[1:,1]
    state=np.zeros_like(s)
    prev=np.zeros(N)
    for i,row in enumerate(s[:-1]):
        flat=prev==0
        long=(flat&(row < -band))|((prev==1)&(row<=-.50))
        short=(flat&(row > band))|((prev==-1)&(row>=.75))
        prev=long.astype(float)-short
        state[i]=prev
    # Last row remains zero to force liquidation.
    w=np.zeros((len(s),N+len(etfs)+1))
    w[:,:N]=state/N
    h=-np.nan_to_num(b)*w[:,:N]
    if model=='ETF':
        for j in range(len(etfs)):
            w[:,N+j]=h[:,mapping==j].sum(axis=1)
    else:
        w[:,-1]=h.sum(axis=1)
    w/=np.maximum(1,np.abs(w).sum(1))[:,None]
    return w,state

def durations(state,dates):
    records=[]
    for j,sym in enumerate(stocks):
        active=state[:,j]!=0
        changes=np.diff(active.astype(int),prepend=0)
        opens,closes=np.where(changes==1)[0],np.where(changes==-1)[0]
        assert len(opens)==len(closes)
        for a,b in zip(opens,closes):
            records.append([sym,dates[a],dates[b],int(state[a,j]),b-a])
    return pd.DataFrame(records,columns=['stock','open','close','side','days'])

def account(w,returns,rf,bps):
    # Each row earns yesterday's post-close book, then pays for this close's fills.
    prior=np.vstack([np.zeros(w.shape[1]),w[:-1]])
    assert np.isfinite(returns[prior!=0]).all()
    r=np.nan_to_num(returns)
    excess=prior*(r-rf[:,None])
    pre=1+rf+excess.sum(1)
    drift=prior*(1+r)/pre[:,None]
    cost=np.zeros(len(pre))
    for _ in range(7):
        trade=np.abs(w*(1-cost[:,None])-drift)
        cost=trade.sum(1)*bps/10000
    assert np.allclose(cost,np.abs(w*(1-cost[:,None])-drift).sum(1)*bps/10000,atol=1e-13,rtol=0)
    net=pre*(1-cost)-1-rf
    assert (net>-1).all()
    return pd.DataFrame(dict(net=net,stock_turn=trade[:,:N].sum(1),hedge_turn=trade[:,N:].sum(1),
                             cost=pre*cost,gross=np.abs(w).sum(1)))

def summary(a,holds):
    r=a.net
    eq=(1+r).cumprod()
    monthly=(1+r).resample('ME').prod()-1
    full=monthly.iloc[:-1]
    years=(r.index[-1]-r.index[0]).days/365.2425
    return dict(cagr=eq.iloc[-1]**(1/years)-1,vol=r.std()*np.sqrt(252),
                sharpe=r.mean()/r.std()*np.sqrt(252),dd=(eq/eq.cummax().clip(lower=1)-1).min(),
                t=full.mean()/full.sem(),months=len(full),hold=holds.days.mean(),trades=len(holds),
                turnover=(a.stock_turn+a.hedge_turn).mean()*252,hedge_turn=a.hedge_turn.mean()*252,
                mean_cost_pa=a.cost.mean()*252,peak_gross=a.gross.max())

def run():
    prices,cash=load()
    rets=prices.loc['2000':]
    stats,events,days=[],[],{}
    for model in models:
        for n in windows:
            est=np.load(L/f'{model}{n}.npy')
            for band in BANDS:
                base=n==60 and band==1.25
                for lag in ([1,0] if base else [1]):
                    w,state=orders(est,model,band,lag)
                    holds=durations(state,rets.index)
                    if base and lag:
                        holds.to_csv(D/f'{model}_trades.csv',index=False)
                        pd.DataFrame(w[:,N:],index=rets.index,columns=etfs+['SPY']).to_csv(D/f'{model}_hedges.csv')
                    for bps in ([10,20] if lag else [10]):
                        a=account(w,rets.values,cash.loc[rets.index].values,bps)
                        a.index=rets.index
                        a.index.name='date'
                        label=f'{model}_{n}_{band}_{bps}_{lag}'
                        stats.append(dict(model=model,window=n,entry=band,bps=bps,lag=lag,**summary(a,holds)))
                        days[label]=a.net
                        if base and lag and bps==10:
                            a.to_csv(D/f'{model}_daily.csv')
                            for period in ['2007-08','2020-03']:
                                q=a.loc[period]
                                eq=(1+q.net).cumprod()
                                closed=holds[holds.close.dt.strftime('%Y-%m')==period]
                                events.append(dict(model=model,period=period,net=eq.iloc[-1]-1,
                                    dd=(eq/eq.cummax().clip(lower=1)-1).min(),hold=closed.days.mean(),
                                    turnover=(q.stock_turn+q.hedge_turn).sum(),hedge_turn=q.hedge_turn.sum()))
    a=pd.DataFrame(stats)
    a['gate']='diagnostic'
    for model in models:
        grid=(a.model==model)&(a.lag==1)
        base=grid&(a.window==60)&(a.entry==1.25)&(a.bps==10)
        near=grid&(a.bps==10)&~base&~((a.window==120)&(a.entry==1.5))
        assert near.sum()==4
        passed=a.cagr>0
        passed.loc[base]&=a.loc[base,'t']>2
        passed.loc[near]&=a.loc[near,'sharpe']>=a.loc[base,'sharpe'].iloc[0]/2
        a.loc[grid,'gate']=np.where(passed[grid],'pass','fail')
    a.to_csv(D/'summary.csv',index=False)
    pd.DataFrame(events).to_csv(D/'crisis.csv',index=False)
    pd.DataFrame(days).to_csv(D/'daily_grid.csv')
    print(a[['model','window','entry','bps','lag','cagr','sharpe','dd','t','hold','turnover','gate']].round(4).to_string(index=False))
    print(pd.DataFrame(events).round(5).to_string(index=False))
if __name__=='__main__':
    run()
