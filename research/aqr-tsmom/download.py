"""Fetch only the development period. Run from repository root."""
from pathlib import Path
import os
import pandas as pd
import yfinance as yf

D = Path(__file__).resolve().parent / 'local'
D.mkdir(exist_ok=True)
yf.set_tz_cache_location(str(D/'yf'))
END = '2024-12-12'
symbols = 'SPY EFA EEM IWM TLT IEF GLD SLV USO UNG DBA FXE FXY FXB FXA FXC'.split()
for s in symbols:
    path = D/f'{s}.csv'
    if path.exists():
        continue
    a = yf.Ticker(s).history(start='1990-01-01', end=END, auto_adjust=True,
                             actions=False, raise_errors=True).Close
    a.index = a.index.tz_localize(None)
    assert a.index.max() == pd.Timestamp('2024-12-11') and (a>0).all()
    a.rename(s).to_csv(path)
    print(s, a.index.min(), len(a), flush=True)
url = 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS3MO&cosd=1992-12-01&coed=2024-12-11'
if not (D/'rf.csv').exists():
    import requests, io
    response = requests.get(url, timeout=40)
    response.raise_for_status()
    rate = pd.read_csv(io.BytesIO(response.content), index_col=0, parse_dates=True)
    assert rate.index.max() < pd.Timestamp(END)
    rate.to_csv(D/'rf.csv')
