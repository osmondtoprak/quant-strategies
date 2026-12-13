"""End-bounded data only. No full-history API requests."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import runpy
import time
import shutil
import pandas as pd
import yfinance as yf
D=Path(__file__).resolve().parent
L=D/'local'
L.mkdir(exist_ok=True)
u=runpy.run_path('strategies/_lib/universes.py')
stocks=u['SP65']
etfs=sorted(u['SECTOR'])
symbols=stocks+etfs+['SPY']
def fetch(s):
    path=L/f'{s}.csv'
    if path.exists(): return
    a=yf.Ticker(s).history(start='1998-01-01',end='2024-12-12',auto_adjust=True,actions=False)
    if a.empty: return
    a.index=a.index.tz_localize(None)
    assert a.index.max()==pd.Timestamp('2024-12-11')
    a.Close.rename(s).to_csv(path)
    time.sleep(.25)
if __name__=='__main__':
    yf.set_tz_cache_location(str(L/'cache'))
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(fetch,symbols))
    missing=[s for s in symbols if not (L/f'{s}.csv').exists()]
    print('unavailable',missing)
    assert not missing
    prior=Path('research/aqr-tsmom/local/rf.csv')
    if prior.exists():
        shutil.copyfile(prior,L/'cash.csv')
    else:
        a=pd.read_csv('https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS3MO&cosd=1992-12-01&coed=2024-12-11',index_col=0,parse_dates=True)
        assert a.index.max()==pd.Timestamp('2024-12-11')
        a.to_csv(L/'cash.csv')
