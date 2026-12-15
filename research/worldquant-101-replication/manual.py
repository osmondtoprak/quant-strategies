"""Second sample translated by hand from the downloaded Appendix A, pp. 8–14."""
import random
import runpy
import sys
import numpy as np
import pandas as pd
from rebuild import HERE, LOCAL, DEV, sha

sys.path.insert(0,str(DEV))
from market import getdata
import alphas

def rolling_corr(x,y,n):
    # Direct Pearson by trailing block. Complete constant windows use the desk's zero convention.
    result = x.copy() * np.nan
    for end in range(n,len(x)+1):
        a,b = x.iloc[end-n:end].to_numpy(),y.iloc[end-n:end].to_numpy()
        valid = np.isfinite(a).all(0) & np.isfinite(b).all(0)
        flat = (np.ptp(a,axis=0)==0)|(np.ptp(b,axis=0)==0)
        a = a - a.mean(0)
        b = b - b.mean(0)
        den = np.linalg.norm(a,axis=0)*np.linalg.norm(b,axis=0)
        with np.errstate(divide='ignore',invalid='ignore'):
            out = (a*b).sum(0)/den
        out[valid&flat]=0
        result.iloc[end-1]=np.clip(out,-1,1)
    return result

def hand(d,vwap):
    c,h,l,o,v,dollars = [d[k] for k in ('close','high','low','open','volume','dollars')]
    daily = c.diff()
    adv = dollars.rolling(20).mean()
    def rank(x):
        return x.rank(axis='columns',method='average',pct=True)
    def ts(x,n):
        return x.rolling(n).rank(pct=True)
    def decay(x,n):
        # Explicit newest-to-oldest order fixes rounding in exact ties before ranks.
        return x.rolling(n).apply(lambda a:sum((n-j)*a[-1-j] for j in range(n))/(n*(n+1)/2),raw=True)
    out = {}
    # 5: opening deviation from the volume-price mean, signed by the closing rank.
    out[5] = -rank(o-vwap.rolling(10).sum()/10)*rank(c-vwap).abs()
    # 10: keep a four-day trend, reverse mixed days or a zero change.
    same = (daily.rolling(4).min()>0)|(daily.rolling(4).max()<0)
    out[10] = rank(daily.where(same,-daily).where(daily.rolling(4).count()==4))
    # 11: sum extreme spread ranks, then apply the volume-change rank.
    spread = (vwap-c).rolling(3)
    out[11] = (rank(spread.max())+rank(spread.min()))*rank(v.diff(3))
    out[12] = -daily*np.sign(v.diff())
    out[22] = -rolling_corr(h,v,5).diff(5)*rank(c.rolling(20).std())
    # 31: three separately ranked or scaled components.
    slow = decay(-rank(rank(c.diff(10))),10)
    relation = rolling_corr(adv,l,12)
    scaled = relation.div(relation.abs().sum(axis=1).replace(0,np.nan),axis='index')
    out[31] = rank(rank(rank(slow)))+rank(-c.diff(3))+np.sign(scaled)
    impulse = c.diff(7)*(1-rank(decay(v/adv,9)))
    out[39] = -rank(impulse)*(1+rank(d['returns'].rolling(250).sum()))
    out[40] = -rank(h.rolling(10).std())*rolling_corr(h,v,10)
    out[44] = -rolling_corr(h,rank(v),5)
    # 88: the right operand of min is a panel, so compare elements. Floor fractional windows.
    a = rank(decay((rank(o)+rank(l))-(rank(h)+rank(c)),8))
    b = rolling_corr(ts(c,8),ts(dollars.rolling(60).mean(),20),8)
    out[88] = np.minimum(a,ts(decay(b,6),2))
    return out

def main():
    upstream = runpy.run_path(str(LOCAL/'upstream/alphas.py'))
    assert sha(LOCAL/'upstream/_formulas.py') == sha(DEV/'_formulas.py')
    identical = [upstream['compile_alpha'](i)==alphas.compile_alpha(i) for i in range(1,102)]
    assert all(identical)
    ids=sorted(random.Random(20261214).sample(range(1,102),10))
    data,groups=getdata('repo65',need_cap=False)
    d={key:value.iloc[-504:].copy() for key,value in data.items()}
    assert d['close'].index.max() < pd.Timestamp('2024-12-12')
    src=pd.read_csv(DEV/'formula_audit.csv').set_index('id')
    results=[]
    for name,price in [('OHLC4',(d['open']+d['high']+d['low']+d['close'])/4),
                       ('HLC3',(d['high']+d['low']+d['close'])/3)]:
        answers=hand(d,price)
        assert sorted(answers)==ids
        for i in ids:
            vw=src.loc[i,'uses_vwap']
            if not vw and name=='HLC3':continue
            parsed=alphas.evaluate(i,d,groups,price if vw else None)
            manual=answers[i]
            diff=(manual-parsed).abs()
            paired=manual.notna() & parsed.notna()
            ranks=(manual.rank(axis=1)-parsed.rank(axis=1)).abs()
            results.append(dict(id=i,page=src.loc[i,'pdf_page'],input=name if vw else 'direct',
                                valid=int(paired.sum().sum()),missing_mismatch=int((manual.isna()!=parsed.isna()).sum().sum()),
                                max_error=diff.max().max(),above_1e_9=int((diff>1e-9).sum().sum()),
                                different_ranks=int((ranks>0).sum().sum())))
    summary=pd.DataFrame(results)
    print('Identical compiled expressions:',sum(identical))
    print(summary.to_string(index=False))
    summary.to_csv(HERE/'translations.csv',index=False)
    assert summary.valid.min()>0 and summary[['missing_mismatch','above_1e_9','different_ranks']].sum().sum()==0
if __name__=='__main__':
    main()
