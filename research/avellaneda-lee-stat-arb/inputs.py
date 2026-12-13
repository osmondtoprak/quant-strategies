from download import D,L,pd,stocks,etfs,symbols,u
import hashlib
import numpy as np
def load():
    info=[]
    def read(s):
        file=L/f'{s}.csv'
        a=pd.read_csv(file,index_col=0,parse_dates=True).iloc[:,0]
        assert a.index.is_monotonic_increasing and a.index.is_unique
        assert a.index.max()==pd.Timestamp('2024-12-11')
        info.append([s,a.index.min().date(),a.index.max().date(),a.count(),hashlib.sha256(file.read_bytes()).hexdigest()])
        return a
    prices=pd.concat([read(s) for s in symbols],axis=1).sort_index()
    assert prices.SPY.notna().all()
    for s,a in prices.items():
        assert (a.loc[a.first_valid_index():]>0).all(),s
    rate=read('cash').dropna().reindex(prices.index,method='ffill',tolerance=pd.Timedelta(days=7))
    assert rate.notna().all()
    pd.DataFrame(info,columns=['ticker','first','last','bars','sha256']).to_csv(D/'inputs.csv',index=False)
    return prices.pct_change(fill_method=None),rate.shift()*prices.index.to_series().diff().dt.days/36500
if __name__=='__main__':
    r,rf=load()
    print(r.shape,r.index.min(),r.index.max(),r[stocks].loc['1999'].count().ge(252).sum())
