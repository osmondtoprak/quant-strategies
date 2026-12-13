"""Daily estimation with date-local data and no look-ahead."""
from inputs import D,L,np,pd,load,stocks,etfs,u
N=len(stocks)
mapping=np.array([etfs.index(u['SECTOR_OF'][s]) for s in stocks])
windows=(60,120)
models=('ETF','PCA')

def score(e):
    # Appendix A: X1 ... Xn, n-1 consecutive pairs, AR(1) with intercept.
    path=e.cumsum(axis=0)
    x,y=path[:-1],path[1:]
    dx=x-x.mean(0)
    den=(dx**2).sum(0)
    b=(dx*(y-y.mean(0))).sum(0)/np.where(den>1e-18,den,np.nan)
    a=y.mean(0)-b*x.mean(0)
    var=((y-a-b*x)**2).mean(0)
    good=(b>0)&(b<np.exp(-8.4/252))&(var>1e-18)
    s=np.full(len(b),np.nan)
    if good.any():
        m=a[good]/(1-b[good])
        s[good]=-(m-m.mean())/np.sqrt(var[good]/(1-b[good]**2))
    return s

def slope(y,x):
    return (x*y).sum(0)/(x*x).sum(0)

def estimate(data):
    # Exactly the trailing 252 rows. Sectors and PCA use identical eligibility.
    keep=np.isfinite(data[:,:N]).all(0)
    stock=data[:,:N][:,keep]
    sd=stock.std(axis=0,ddof=1)
    assert len(stock)==252 and len(sd)>15 and (sd>0).all()
    z=(stock-stock.mean(0))/sd
    vals,vec=np.linalg.eigh(z.T@z/251)
    factors=stock@(vec[:,-15:]/sd[:,None])
    out={}
    for n in windows:
        y=stock[-n:]-stock[-n:].mean(0)
        sector=data[-n:,N+mapping[keep]]
        sector=sector-sector.mean(0)
        market=data[-n:,-1:]
        market=market-market.mean(0)
        beta=slope(y,sector)
        out['ETF',n]=(score(y-sector*beta),beta)
        f=factors[-n:]-factors[-n:].mean(0)
        q,r=np.linalg.qr(f,mode='reduced')
        assert np.abs(np.diag(r)).min()>1e-10
        out['PCA',n]=(score(y-q@(q.T@y)),slope(y,market))
    return keep,vals[-15:].sum()/vals.sum(),out

if __name__=='__main__':
    rets,_=load()
    arr=rets.to_numpy()
    start=rets.index.searchsorted('2000-01-01')-1
    estimates={(m,n):np.full((len(arr)-start,2,N),np.nan) for m in models for n in windows}
    rows=[]
    for i in range(start,len(arr)):
        keep,frac,day=estimate(arr[i-251:i+1])
        for key,(s,b) in day.items():
            estimates[key][i-start,0,keep]=s
            estimates[key][i-start,1,keep]=b
        rows.append([rets.index[i],keep.sum(),frac])
    for (m,n),v in estimates.items():
        np.save(L/f'{m}{n}.npy',v)
    pd.DataFrame(rows,columns=['date','eligible','pca_variance_share']).to_csv(D/'universe.csv',index=False)
    print('Daily estimates complete',len(rows))
