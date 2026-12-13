"""Supplementary diagnostics after the frozen tests. These cannot rescue a failed gate."""
from prepare import D,L,t,pd,np
from strategy import simulate,legs
import strategy

def dollar(b,test):
    # Start with within-sector relative ranks. Remove sector dollars and market beta.
    w=pd.concat([legs(g) for _,g in b.groupby(t.sector) if g.nunique()>1]).reindex(b.index,fill_value=0)
    centered=b-b.groupby(t.sector).transform('mean')
    w=w-w.groupby(t.sector).transform('mean')
    w-=centered*(w@b)/(centered@b)
    w/=w.clip(lower=0)@b
    assert w.groupby(t.sector).sum().abs().max()<1e-9
    return w

x=pd.read_pickle(L/'excess.pkl')
raw=pd.read_pickle(L/'beta1.pkl')
rows=[]
data=[]
for u,cols in [('sp500',t.index.drop('DHR'))]:
    r,m=simulate(u,'excludeDHR',raw[cols],x)
    rows.append(r)
    data.append(m)
strategy.weights=dollar
for u,cols in [('repo65',t.index[t.repo]),('sp500',t.index)]:
    r,m=simulate(u,'sectorDollar',raw[cols],x)
    rows.append(r)
    data.append(m)
pd.DataFrame(rows).to_csv(D/'supplement.csv',index=False)
pd.concat(data).to_csv(D/'supplement_monthly.csv',index=False)
