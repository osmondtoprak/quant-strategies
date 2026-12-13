from pathlib import Path
import pandas as pd
import yfinance as yf
import time
from datetime import datetime,timezone
from concurrent.futures import ThreadPoolExecutor
D=Path(__file__).resolve().parent
L=D/'local'
CUT='2024-12-12'
END='2026-12-12'
if not (D/'members.csv').exists():
    t=pd.read_csv('research/aqr-betting-against-beta/directory.csv')
    h=pd.read_html('research/aqr-betting-against-beta/local/list.html')[0]
    h.index=h.Symbol.str.replace('.','-',regex=False)
    t['subindustry']=t.ticker.map(h['GICS Sub-Industry'])
    assert t.subindustry.notna().all() and t.repo.sum()==65
    t.to_csv(D/'members.csv',index=False)
members=pd.read_csv(D/'members.csv',index_col='ticker')
def fetch(locked=False):
    folder=L/('hold' if locked else 'dev')
    folder.mkdir(exist_ok=True,parents=True)
    yf.set_tz_cache_location(str(L/'cache'))
    start,end=(CUT,END) if locked else ('2011-01-01',CUT)
    tickers=members.sort_values('repo',ascending=False).index.tolist()
    if locked:
        assert (D/'frozen.json').exists()
        assert not (L/'evaluated').exists() and not (D/'terminal_metrics.csv').exists()
        assert not any(folder.glob('*.pkl'))
        with (L/'opened').open('x') as f: f.write(datetime.now(timezone.utc).isoformat())
    def one(s):
        path=folder/f'{s}.pkl'
        if path.exists():return
        try:
            a=yf.Ticker(s).history(start=start,end=end,auto_adjust=False,actions=False)
            if a.empty:return
            a.index=a.index.tz_localize(None)
            assert a.index.min()>=pd.Timestamp(start) and a.index.max()<pd.Timestamp(end)
            a[['Open','High','Low','Close','Adj Close','Volume']].to_pickle(path)
        except Exception as exc: print(s,str(exc)[:100],flush=True)
        time.sleep(.2)
    pending=tickers
    for attempt in range(4 if locked else 1):
        if attempt:time.sleep(2**attempt)
        with ThreadPoolExecutor(5) as pool:
            list(pool.map(one,pending))
        pending=[s for s in pending if not (folder/f'{s}.pkl').exists()]
        if not pending:break
    print('No bars:',[s for s in tickers if not (folder/f'{s}.pkl').exists()],flush=True)
if __name__=='__main__':fetch()
