"""Daily prices and lagged shares. Limit all input by phase and manifest."""
from fetch import D,L,members,pd,CUT,END
import numpy as np
from hashlib import sha256

def getdata(universe,hold=False,need_cap=True):
    if hold:assert (L/'opened').exists() and (D/'frozen.json').exists()
    roster=members[members.repo] if universe=='repo65' else members
    syms=sorted(roster.index,key=lambda s:sha256(s.encode()).digest())
    sets=['dev','hold'] if hold else ['dev']
    manifest=pd.read_csv(D/'dev_coverage.csv',index_col=0)
    inputs={}
    for s in syms:
        items=[]
        for tag in sets:
            path=L/tag/(s+'.pkl')
            if not path.exists():
                if tag=='dev':
                    assert manifest.at[s,'bars']==0
                continue
            if tag=='dev':
                assert sha256(path.read_bytes()).hexdigest()==manifest.at[s,'prices_sha256']
            a=pd.read_pickle(path)
            if tag=='dev':assert a.index.max()<pd.Timestamp(CUT)
            else:assert a.index.min()>=pd.Timestamp(CUT) and a.index.max()<pd.Timestamp(END)
            items.append(a)
        if items:
            inputs[s]=pd.concat(items)
    frame=pd.concat(inputs,axis=1).sort_index()
    assert frame.index.is_unique and frame.index.equals(inputs['MSFT'].index)
    def field(col):return frame.xs(col,axis=1,level=1).astype(float)
    adj=field('Adj Close')
    close=field('Close')
    factor=adj/close
    vol=field('Volume')
    data={'close':adj,'high':field('High')*factor,'low':field('Low')*factor,
          'open':field('Open')*factor,'volume':vol,'dollars':close*vol,
          'returns':adj.pct_change(fill_method=None)}
    data['eligible']=(vol>0).rolling(20).sum().eq(20)&(adj>0)
    if need_cap:
        caps={}
        for s in inputs:
            f=L/'dev'/f'{s}.shares'
            if not f.exists():continue
            assert sha256(f.read_bytes()).hexdigest()==manifest.at[s,'shares_sha256']
            shares=pd.read_pickle(f)
            split_path=L/'dev'/f'{s}.split'
            assert sha256(split_path.read_bytes()).hexdigest()==manifest.at[s,'splits_sha256']
            events=pd.read_pickle(split_path)
            if hold:
                if (L/'hold'/f'{s}.shares').exists():
                    shares=pd.concat([shares,pd.read_pickle(L/'hold'/f'{s}.shares')])
                # Never recompute past capitalizations from holdout events.
                if (L/'hold'/f'{s}.split').exists():
                    lock_events=pd.read_pickle(L/'hold'/f'{s}.split')
                else:lock_events=pd.Series(dtype=float)
            if len(shares)==0:continue
            valid=shares[shares>0].copy()
            for dt,k in events.items():
                valid.loc[valid.index<dt]*=k
            lagged=valid.reindex(close.index,method='ffill',tolerance=pd.Timedelta(days=180)).shift()
            caps[s]=lagged*close[s]
            if hold:
                dates=close.loc[CUT:].index
                for dt,k in lock_events.items():
                    valid.loc[valid.index<dt]*=k
                caps[s].loc[dates]=valid.reindex(close.index,method='ffill',tolerance=pd.Timedelta(days=180)).shift().loc[dates]*close[s].loc[dates]
        data['cap']=pd.DataFrame(caps,index=close.index).reindex(columns=close.columns)
    return data,roster.loc[close.columns]

def proxy(data,key):
    if key=='direct':return None
    if key=='OHLC4':return (data['open']+data['high']+data['low']+data['close'])/4
    if key=='HLC3':return (data['high']+data['low']+data['close'])/3
    raise ValueError(key)
