"""Pre-lock cross-checks with handwritten survivor expressions and independently ranked pairs."""
import sys
import numpy as np
import pandas as pd
from rebuild import DEV, HERE

sys.path.insert(0,str(DEV))
from market import getdata

def rank(x):
    return x.rank(axis='columns',method='average',pct=True)

def rho(x,y):
    use=x.notna() & y.notna()
    a=x.where(use).rank(axis='columns')
    b=y.where(use).rank(axis='columns')
    # Pearson on pairwise ranks. Constant sides do not have a coefficient.
    with np.errstate(invalid='ignore',divide='ignore'):
        return a.corrwith(b,axis=1).where(use.sum(axis=1)>=20)

def direct(i,d):
    c,h,l,o,v=[d[k] for k in ('close','high','low','open','volume')]
    r=c.pct_change(fill_method=None)
    if i==54:
        num=-(l-c)*o.pow(5)
        den=(l-h)*c.pow(5)
        val=num.div(den.replace(0,np.nan))
    elif i==24:
        # Normalize the change in the trailing price mean by the old price.
        ratio=(c.rolling(100).sum()/100).diff(100)/c.shift(100)
        val=(c.rolling(100).min()-c).where(ratio<=.05,-c.diff(3)).where(ratio.notna())
    elif i==34:
        ratio=r.rolling(2).std()/r.rolling(5).std().replace(0,np.nan)
        val=rank((1-rank(ratio))+(1-rank(c.diff())))
    elif i==35:
        ts=lambda x,n:x.rolling(n).rank(pct=True)
        val=ts(v,32)*(1-ts(c+h-l,16))*(1-ts(r,32))
    elif i==38:
        val=-rank(c.rolling(10).rank(pct=True))*rank(c/o)
    else:
        raise ValueError('Unexpected qualifying formula')
    return val.where(d['eligible']).replace([np.inf,-np.inf],np.nan).loc['2013':]

def main():
    rows=[]
    byyear=[]
    pairs=[]
    for u in ('repo65','sp500'):
        d,_=getdata(u,need_cap=False)
        c=d['close'].loc['2013':]
        assert str(c.index[-1].date())=='2024-12-11'
        r=c.pct_change(fill_method=None)
        # Equal mask dates for each timing comparison. No look-ahead for eligibility.
        fwd={'next_close':r.shift(-1),'next_intraday':(c/d['open'].loc[c.index]-1).shift(-1),
             'second_close':r.shift(-2)}
        s=pd.read_csv(DEV/(u+'_summary.csv'))
        s=s[(s.source=='direct')&s.qualified].sort_values(['ic1','id'],ascending=[False,True])
        kept={}
        weights={}
        def measure(key,signal):
            frame=pd.DataFrame({label:rho(signal,returns) for label,returns in fwd.items()})
            paired=frame.dropna()
            rows.append(dict(universe=u,alpha=key,observations=len(paired),**paired.mean().to_dict()))
            for y,g in paired.groupby(paired.index.year):
                byyear.append(dict(universe=u,alpha=key,year=y,observations=len(g),**g.mean().to_dict()))
            return frame.next_close
        for item in s.itertuples():
            i=item.id
            x=direct(i,d)
            saved=np.load(DEV/'local'/u/f'direct_{i}.npy')[-len(x):]
            np.testing.assert_allclose(saved,x,atol=1e-12,rtol=1e-12)
            actual=measure(str(i),x)
            ref=pd.read_csv(DEV/f'{u}_ic1.csv.gz',index_col=0,parse_dates=True)[f'A{i:03}_direct']
            pd.testing.assert_index_equal(ref.index.as_unit("ns"),actual.index.as_unit("ns"),check_names=False)
            np.testing.assert_allclose(actual,ref,rtol=0,atol=6e-11)
            above=False
            for j,prior in kept.items():
                corr=rho(x,prior)
                pairs.append(dict(universe=u,id=i,better=j,correlation=corr.mean(),days=corr.count(),
                                  above_07=corr.mean()>.7))
                above |= corr.mean()>.7
            if not above:
                kept[i]=x
                weights[i]=item.ic1
        weights={i:w/sum(weights.values()) for i,w in weights.items()}
        numerator=pd.DataFrame(0.,index=c.index,columns=c.columns)
        denominator=numerator.copy()
        for i,x in kept.items():
            p=rank(x)
            z=p.sub(p.mean(axis=1),axis=0).div(p.std(axis=1,ddof=0).replace(0,np.nan),axis=0)
            z.loc[p.nunique(axis=1)<=1]=np.nan
            numerator+=z.fillna(0)*weights[i]
            denominator+=z.notna()*weights[i]
        avg=numerator/denominator.replace(0,np.nan)
        measure('blend',avg)
        print(u,weights,flush=True)
    pd.DataFrame(rows).to_csv(HERE/'timing.csv',index=False)
    pd.DataFrame(byyear).to_csv(HERE/'timing_years.csv',index=False)
    pd.DataFrame(pairs).to_csv(HERE/'direct_pairs.csv',index=False)

if __name__=='__main__':
    main()
