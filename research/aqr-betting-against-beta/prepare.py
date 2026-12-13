from pathlib import Path
import pandas as pd
import numpy as np
import hashlib

D=Path(__file__).resolve().parent
L=D/'local'
t=pd.read_csv(D/'directory.csv',index_col='ticker',parse_dates=['added'])
def read(s):
    path=L/f'stock_{s}.csv' if s=='RF' else L/f'{s}.csv'
    if not path.exists():
        return pd.Series(dtype=float,index=pd.DatetimeIndex([]),name=s)
    a=pd.read_csv(path,index_col=0,parse_dates=True).iloc[:,0]
    assert a.index.max()<pd.Timestamp('2024-12-12') and a.index.is_unique
    assert a.index.is_monotonic_increasing
    return a

def prepare():
    m=read('SPY')
    assert m.index.max()==pd.Timestamp('2024-12-11')
    px=pd.DataFrame({s:read(s) for s in t.index},index=m.index)
    px['SPY']=m
    assert not (px<=0).any().any()
    audit=[]
    for s,a in px.items():
        path=L/f'stock_{s}.csv' if s=='RF' else L/f'{s}.csv'
        valid=a.dropna()
        gaps=len(a.loc[valid.index.min():])-len(valid) if len(valid) else 0
        audit.append([s,a.first_valid_index(),a.last_valid_index(),len(valid),gaps,
                     hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else ''])
    out=pd.DataFrame(audit,columns=['symbol','first','last','n','gaps','sha256'])
    out.to_csv(D/'coverage.csv',index=False)
    print(out[(out.gaps>0)|(out.n==0)].iloc[:,:5].to_string(index=False),flush=True)
    rf=read('cash_rate').dropna().reindex(m.index,method='ffill',tolerance=pd.Timedelta(days=7))
    assert rf.notna().all()
    cash=rf.shift()*m.index.to_series().diff().dt.days/36500
    x=px.pct_change(fill_method=None).sub(cash,axis=0)
    assert not (x<=-1).any().any()
    x.to_pickle(L/'excess.pkl')
    ends=x.groupby(x.index.to_period('M')).tail(1).loc['2013':].index[:-1]
    for scale in [.5,1,2]:
        pieces=[]
        for part in np.array_split(np.arange(len(t)),10):
            daily=np.log1p(x[t.index[part]])
            market=np.log1p(x.SPY)
            v=daily.rolling(int(252*scale),min_periods=int(120*scale)).std()
            vm=market.rolling(int(252*scale),min_periods=int(120*scale)).std()
            c=daily.rolling(3).sum().rolling(int(1260*scale),min_periods=int(750*scale)).corr(market.rolling(3).sum())
            pieces.append((c*v.div(vm,axis=0)).loc[ends].where(px.loc[ends,t.index[part]].notna()))
        pd.concat(pieces,axis=1).to_pickle(L/f'beta{scale}.pkl')
if __name__=='__main__':
    prepare()
