from fetch import D,L,members,pd,CUT,END
import numpy as np
from hashlib import sha256

def inventory(locked=False):
    folder=L/('hold' if locked else 'dev')
    if locked:assert (L/'opened').exists()
    start,end=('2024-12-12','2026-12-12') if locked else ('2011-01-01',CUT)
    calendar=pd.read_pickle(folder/'MSFT.pkl').index
    rows=[]
    for s in members.index:
        file=folder/f'{s}.pkl'
        if not file.exists():
            rows.append(dict(symbol=s,bars=0));continue
        a=pd.read_pickle(file)
        assert a.index.min()>=pd.Timestamp(start) and a.index.max()<pd.Timestamp(end) and a.index.is_unique and a.index.is_monotonic_increasing
        assert a.index.isin(calendar).all(),s
        f=folder/f'{s}.shares'
        split=folder/f'{s}.split'
        b=pd.read_pickle(f) if f.exists() else pd.Series(dtype=float)
        rows.append(dict(symbol=s,bars=len(a),first=a.index.min().date(),last=a.index.max().date(),
            gaps=len(calendar[calendar>=a.index.min()])-len(a),bad_quotes=int(((a.drop(columns='Volume')<=0)|a.drop(columns='Volume').isna()).any(axis=1).sum()),
            volume_zero=(a.Volume<=0).sum(),shares=len(b),first_share=b.index.min() if len(b) else None,
            split_count=len(pd.read_pickle(split)) if split.exists() else None,
            prices_sha256=sha256(file.read_bytes()).hexdigest(),shares_sha256=sha256(f.read_bytes()).hexdigest() if f.exists() else None,
            splits_sha256=sha256(split.read_bytes()).hexdigest() if split.exists() else None))
    result=pd.DataFrame(rows).set_index('symbol')
    result.to_csv(D/('locked_coverage.csv' if locked else 'dev_coverage.csv'))
    print('no prices',result.index[result.bars==0].tolist())
    print('gaps or invalid quotes',result.loc[(result.gaps>0)|(result.bad_quotes>0),['gaps','bad_quotes','last']].to_string()[:650])
    print('zero volumes',result.volume_zero.sum(),'first',calendar.min(),'last',calendar.max())
    return result
if __name__=='__main__':inventory()
