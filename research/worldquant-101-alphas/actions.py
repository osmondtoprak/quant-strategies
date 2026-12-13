"""Retrieve split events within the development boundary for the cap calculation."""
from fetch import D,L,CUT,END,members,yf,pd,ThreadPoolExecutor,time

def splits(hold=False):
    folder=L/('hold' if hold else 'dev')
    if hold: assert (L/'opened').exists()
    yf.set_tz_cache_location(str(L/'cache'))
    def one(s):
        path=folder/f'{s}.split'
        if path.exists() or not (folder/f'{s}.pkl').exists():return
        try:
            t=yf.Ticker(s).history(start=CUT if hold else '2011-01-01',end=END if hold else CUT,
                                   auto_adjust=False,actions=True)
            if t.empty:return
            t.index=t.index.tz_localize(None)
            assert t.index.max()<pd.Timestamp(END if hold else CUT)
            a=t['Stock Splits']
            a[a!=0].to_pickle(path)
        except Exception as exc:print(s,str(exc)[:90],flush=True)
        time.sleep(.3)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(one,members.sort_values('repo',ascending=False).index))
    print('split files',len(list(folder.glob('*.split'))))
if __name__=='__main__':splits()
