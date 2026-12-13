"""Pre-lock screen only. Never reads the locked input directory."""
from market import D,L,CUT,getdata,proxy,pd,np
from book import Engine,stats
import alphas as A
import time,sys,json
from hashlib import sha256

def spearman(a,b):
    mask=a.notna()&b.notna()
    x=a.where(mask).rank(axis=1).values
    y=b.where(mask).rank(axis=1).values
    n=mask.sum(axis=1).values
    x=np.nan_to_num(x-(n[:,None]+1)/2)
    y=np.nan_to_num(y-(n[:,None]+1)/2)
    denom=np.sqrt(np.einsum('ij,ij->i',x,x)*np.einsum('ij,ij->i',y,y))
    v=np.divide(np.einsum('ij,ij->i',x,y),denom,out=np.full(len(x),np.nan),where=(n>=20)&(denom>0))
    return pd.Series(v,index=a.index)

def score(i,d,t,px=None):
    value=A.evaluate(i,d,t,px)
    return value.where(d['eligible']).replace([np.inf,-np.inf],np.nan)

def one(i,key,d,t,q,px,folder):
    start=time.monotonic()
    sig=score(i,d,t,px)
    a=sig.iloc[q.first:]
    ics={field:spearman(a,returns) for field,returns in q.forward.items()}
    perday=q.trade(sig)
    for col,series in ics.items():perday[col]=series
    annual=[]
    for year,days in perday.groupby(perday.index.year):
        ic=days.ic1.dropna()
        annual.append(dict(year=year,n=len(ic),positive_share=(ic>0).mean(),win=bool(len(ic)>=126 and ic.mean()>.01),
            turnover_day=days.turnover.mean(),turnover_total=days.turnover.sum(),net=(1+days.net).prod()-1,
            **{field:days[field].mean() for field in ics}))
    ic=perday.ic1.dropna()
    wins=sum(y['win'] for y in annual)
    assert len(annual)==12
    summary=dict(valid_days=len(ic),positive_share=(ic>0).mean(),years_pass=wins,
                  qualified=wins/len(annual)>=.70,**{field:v.mean() for field,v in ics.items()},**stats(perday))
    if summary['qualified']:
        np.save(folder/f'{key}_{i}.npy',sig.to_numpy())
    perday.to_pickle(folder/f'{key}_{i}.pkl')
    pd.DataFrame(annual).to_csv(folder/f'{key}_{i}_years.csv',index=False)
    pd.DataFrame([summary]).to_csv(folder/f'{key}_{i}_summary.csv',index=False)
    print(key,i,'valid',len(ic),'years',wins,'sec',round(time.monotonic()-start,2),flush=True)

def screen(u):
    folder=L/u
    folder.mkdir(exist_ok=True)
    data,groups=getdata(u)
    engine=Engine(data)
    assert engine.dates.max()<pd.Timestamp(CUT)
    fingerprint=sha256(b''.join((D/f).read_bytes() for f in ['alphas.py','_formulas.py','market.py','book.py','screen.py','members.csv','dev_coverage.csv','protocol.md'])).hexdigest()
    stamp=folder/'build'
    if stamp.exists():assert stamp.read_text()==fingerprint,'source changed, use a new cache'
    else:stamp.write_text(fingerprint)
    params=[(i,key) for i in range(1,102) for key in (['OHLC4','HLC3'] if 'vwap' in A.compile_alpha(i)[1] else ['direct'])]
    summaries,years=[],[]
    panel={}
    for i,key in params:
        f=folder/f'{key}_{i}_summary.csv'
        if not f.exists():
            one(i,key,data,groups,engine,proxy(data,key),folder)
        summaries.append(pd.read_csv(f).assign(id=i,source=key,universe=u))
        years.append(pd.read_csv(folder/f'{key}_{i}_years.csv').assign(id=i,source=key,universe=u))
        panel[f'A{i:03}_{key}']=pd.read_pickle(folder/f'{key}_{i}.pkl')
    result=pd.concat(summaries,ignore_index=True)
    assert len(result)==144 and result.id.nunique()==101
    result.to_csv(D/f'{u}_summary.csv',index=False)
    pd.concat(years,ignore_index=True).to_csv(D/f'{u}_annual.csv',index=False)
    for field in ['ic1','ic5','ic10','day5','day10','turnover','net']:
        wide=pd.DataFrame({key:df[field] for key,df in panel.items()})
        wide.to_csv(D/f'{u}_{field}.csv.gz',float_format='%.10g',compression={'method':'gzip','mtime':0,'compresslevel':5})
    print('COMPLETED',u,flush=True)

if __name__=='__main__':
    for universe in ['repo65','sp500']:
        screen(universe)
