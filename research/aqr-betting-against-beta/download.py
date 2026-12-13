"""Freeze static identifiers separately from the end-bounded market series."""
import runpy, time, shutil
from pathlib import Path
import pandas as pd
import yfinance as yf
from concurrent.futures import ThreadPoolExecutor
D=Path(__file__).resolve().parent
L=D/'local'
L.mkdir(exist_ok=True)
yf.set_tz_cache_location(str(L/'cache'))
if not (D/'directory.csv').exists():
    t=pd.read_html(L/'list.html')[0][['Symbol','Security','GICS Sector','Date added']]
    t.columns=['ticker','company','sector','added']
    t.ticker=t.ticker.str.replace('.','-',regex=False)
    u=runpy.run_path('strategies/_lib/universes.py')['SP65']
    t['repo']=t.ticker.isin(u)
    assert t.repo.sum()==65 and t.ticker.is_unique
    t.to_csv(D/'directory.csv',index=False)
t=pd.read_csv(D/'directory.csv')
shutil.copyfile('research/aqr-tsmom/local/rf.csv',L/'rf.csv')
def fetch(s):
    path=L/f'{s}.csv'
    if path.exists(): return
    try:
        a=yf.Ticker(s).history(start='2002-01-01',end='2024-12-12',auto_adjust=True,actions=False)
        if a.empty: return
        a.index=a.index.tz_localize(None)
        assert a.index.max()<pd.Timestamp('2024-12-12')
        a.Close.rename(s).to_csv(path)
    except Exception as e:
        print(s,type(e).__name__,flush=True)
    time.sleep(.25)
fetch('SPY')
with ThreadPoolExecutor(4) as pool:
    list(pool.map(fetch,t.sort_values('repo',ascending=False).ticker))
print('Unavailable:',[s for s in t.ticker if not (L/f'{s}.csv').exists()])
