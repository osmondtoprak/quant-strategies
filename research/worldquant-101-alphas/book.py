"""Self-financing decile simulation. Gross one, 50% each side, daily net of costs."""
import numpy as np
import pandas as pd
from fetch import CUT

def targets(score,tail=.1):
    # score columns already sorted by SHA256. Static tiebreak for deterministic integer tails.
    n=score.count(axis=1).to_numpy()
    k=np.floor(n*tail).astype(int)
    k[(n<20)|(score.max(axis=1)==score.min(axis=1)).to_numpy()]=0
    rank=score.rank(axis=1,method='first').to_numpy()
    lo=rank<=k[:,None]
    hi=rank>(n-k)[:,None]
    w=(hi.astype(float)-lo.astype(float))*(.5/np.maximum(k,1))[:,None]
    return w

def allocate(target,drift,available,bps):
    """Solve post-cost sizing. Where trading halts, retain held amounts and resize liquid names."""
    fee=bps/10000
    usable=target*available
    frozen=drift*(~available)
    long=usable.clip(min=0)
    short=-usable.clip(max=0)
    lsize=long.sum()
    ssize=short.sum()
    fl=frozen.clip(min=0).sum()
    fs=-frozen.clip(max=0).sum()
    c=0.
    for _ in range(7):
        order=frozen.copy()
        if lsize>0:order+=long*max(.5*(1-c)-fl,0)/lsize
        if ssize>0:order-=short*max(.5*(1-c)-fs,0)/ssize
        delta=order-drift
        new=fee*np.abs(delta).sum()
        if abs(new-c)<1e-14:
            c=new
            break
        c=new
    assert np.allclose(order[~available],drift[~available],atol=1e-13)
    return order/(1-c),c

class Engine:
    def __init__(self,data):
        cal=data['close'].index
        self.first=cal.searchsorted('2013-01-01')
        self.dates=cal[self.first:]
        self.columns=data['close'].columns
        self.available=data['volume'].gt(0).values[self.first:]
        self.close=data['returns'].values[self.first:]
        self.open=(data['open']/data['close'].shift()-1).values[self.first:]
        self.intraday=(data['close']/data['open']-1).values[self.first:]
        self.forward={}
        for h in [1,5,10]:
            self.forward['ic'+str(h)]=(data['close'].shift(-h)/data['close']-1).iloc[self.first:]
            if h>1:self.forward['day'+str(h)]=data['returns'].shift(-h).iloc[self.first:]

    def trade(self,score,bps=10,execution='close',tail=.1,keep=False):
        w=targets(score.iloc[self.first-1:],tail)
        w=w[1:] if execution=='same' else w[:-1]
        w[-1]=0
        assert len(w)==len(self.dates)
        missing=~self.available
        first_leg=self.open if execution=='open' else self.close
        end_leg=self.intraday if execution=='open' else None
        # Solve normal days in arrays. Handle a halt and any subsequent drift sequentially.
        pre=np.vstack([np.zeros((1,w.shape[1])),w[:-1]])
        if execution=='open':
            start_marks=pre*(1+np.nan_to_num(np.vstack([np.zeros((1,w.shape[1])),end_leg[:-1]])))
            pre=start_marks/(1+(start_marks-pre).sum(1))[:,None]
        assert np.isfinite(first_leg[pre!=0]).all()
        marked=pre*(1+np.nan_to_num(first_leg))
        before=1+(marked-pre).sum(1)
        drift=marked/before[:,None]
        c=np.zeros(len(w))
        rate=bps/10000
        for _ in range(5):
            c=rate*np.abs(w*(1-c[:,None])-drift).sum(1)
        freeze=(missing&((drift!=0)|(w!=0))).any(1)
        pending=set(np.flatnonzero(freeze).tolist())
        while pending:
            i=min(pending)
            pending.remove(i)
            if i>0:
                previous=w[i-1].copy()
                if end_leg is not None:
                    growth=previous*np.nan_to_num(end_leg[i-1])
                    previous=(previous+growth)/(1+growth.sum())
                assert np.isfinite(first_leg[i,previous!=0]).all()
                change=previous*np.nan_to_num(first_leg[i])
                before[i]=1+change.sum()
                drift[i]=(previous+change)/before[i]
            affected=(missing[i]&((w[i]!=0)|(drift[i]!=0))).any()
            freeze[i]=affected
            w[i],c[i]=allocate(w[i],drift[i],self.available[i],bps)
            if affected and i+1<len(w):pending.add(i+1)
        assert np.allclose(c,rate*np.abs(w*(1-c[:,None])-drift).sum(1),atol=1e-11,rtol=0)
        assert (before>0).all() and (c<1).all() and np.abs(w[-1]).max()<1e-12
        after=before*(1-c)
        if end_leg is not None:
            assert np.isfinite(end_leg[w!=0]).all()
            after*=1+(w*np.nan_to_num(end_leg)).sum(1)
        # The final row liquidates at the applicable execution time.
        df=pd.DataFrame({'net':after-1,'turnover':c/rate,'cost':before*c,
                         'gross':np.abs(w).sum(1),'halt':freeze},index=self.dates)
        df.index.name='date'
        assert (df.gross<1+1e-10).all() and (df.net>-1).all()
        if keep:return df,pd.DataFrame(w,index=self.dates,columns=self.columns)
        return df

def stats(df):
    net=df.net
    eq=(1+net).cumprod()
    month=(1+net).groupby(net.index.to_period('M')).prod()-1
    if net.index[-1].day<27:month=month.iloc[:-1]
    if net.index[0].day>5:month=month.iloc[1:]
    years=(net.index[-1]-net.index[0]).days/365.2425
    return dict(start=net.index.min().date(),end=net.index.max().date(),sessions=len(net),months=len(month),
                net=eq.iloc[-1]-1,cagr=eq.iloc[-1]**(1/years)-1,
                vol=net.std()*np.sqrt(252),sharpe=net.mean()*np.sqrt(252)/net.std() if net.std()>0 else np.nan,
                maxdd=(eq/eq.cummax().clip(lower=1)-1).min(),
                t=month.mean()/month.sem() if month.std()>0 else np.nan,
                turnover_day=df.turnover.mean(),turnover_year=df.turnover.mean()*252,
                charges_year=df.cost.mean()*252,halt_days=int(df.halt.sum()))
