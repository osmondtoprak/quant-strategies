from fetch import D,L,members,yf,pd,CUT,END,ThreadPoolExecutor,time
def collect(hold=False,selected=None):
    folder=L/('hold' if hold else 'dev')
    if hold: assert (L/'opened').exists()
    yf.set_tz_cache_location(str(L/'sharescache'))
    def one(s):
        path=folder/f'{s}.shares'
        if path.exists() or not (folder/f'{s}.pkl').exists():return
        try:
            a=yf.Ticker(s).get_shares_full(start=CUT if hold else '2011-01-01',end=END if hold else CUT)
            if a is not None and len(a):
                a.index=a.index.tz_localize(None).normalize()
                a=a[(a.index>=pd.Timestamp(CUT if hold else '2011-01-01'))&(a.index<pd.Timestamp(END if hold else CUT))]
                a.groupby(level=0).median().to_pickle(path)
        except Exception as e:print(s,type(e).__name__,flush=True)
        time.sleep(.35)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(one,members.sort_values('repo',ascending=False).index if selected is None else selected))
    print('shares files',len(list(folder.glob('*.shares'))))
if __name__=='__main__':collect()
