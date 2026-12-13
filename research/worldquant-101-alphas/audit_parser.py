"""Appendix A text check and independently hand-translated random formulas."""
from hashlib import sha256
import random,re
import pymupdf
from market import D,L,np,pd,getdata,proxy
import alphas as A

def compare_source():
    path=L/'source.pdf'
    assert sha256(path.read_bytes()).hexdigest()=='1f9c21afe32dcb3ee77b31548acdaea00451fbfa1c0ee10c907867bcc736fce9'
    pdf=pymupdf.open(path)
    s=' '.join(pdf[i].get_text().split('\n',1)[1] for i in range(7,15)).split('A.1. Functions')[0]
    f=re.findall(r'Alpha#(\d+):\s*(.*?)(?=Alpha#\d+:|$)',s,re.S)
    norm=lambda text: re.sub(r'\s+','',text.lower().replace('–','-'))
    assert len(f)==101
    rows=[]
    for key,expr in f:
        n=int(key)
        code,names=A.compile_alpha(n)
        assert norm(A.FORMULAS[n])==norm(expr)
        page=next(i+1 for i in range(7,15) if f'Alpha#{n}:' in pdf[i].get_text())
        rows.append([n,page,'pass','vwap' in names,','.join(sorted(names)),sha256(code.encode()).hexdigest()])
    pd.DataFrame(rows,columns=['id','pdf_page','text_check','uses_vwap','fields','parser_hash']).to_csv(D/'formula_audit.csv',index=False)

def hand(data,groups,vw):
    # Translated directly from pages 9, 10, 12, 13 and 14. No parser operators.
    c,o,h,l,v,r,dol=[data[k] for k in ['close','open','high','low','volume','returns','dollars']]
    rank=lambda x:x.rank(axis='columns',method='average',pct=True)
    rolling_rank=lambda x,n:x.rolling(n).rank(pct=True)
    adv=lambda n: dol.rolling(n).mean()
    def smooth(x,n):
        weights=np.arange(1,n+1)
        return x.rolling(n).apply(lambda a: a@weights/weights.sum(),raw=True)
    def group(x,g):
        result=x.copy()
        for key in g.unique():
            cols=g[g==key].index
            result[cols]=x[cols].sub(x[cols].mean(axis=1),axis=0)
        return result
    def corr(x,y,n):
        # Direct centered matrix product, with complete constant windows set to zero.
        out=x*np.nan
        for j in range(n-1,len(x)):
            a=x.values[j+1-n:j+1]; b=y.values[j+1-n:j+1]
            flat=(np.ptp(a,axis=0)==0)|(np.ptp(b,axis=0)==0)
            a=a-a.mean(axis=0);b=b-b.mean(axis=0)
            z=np.linalg.norm(a,axis=0)*np.linalg.norm(b,axis=0)
            with np.errstate(invalid='ignore',divide='ignore'):
                val=np.sum(a*b,axis=0)/z
            val[flat&np.isfinite(z)]=0
            out.iloc[j]=val.clip(-1,1)
        return out
    ans={}
    ans[13]=-rank(rank(c).rolling(5).cov(rank(v)))
    center=c.rolling(8).mean()
    std=c.rolling(8).std()
    fast=c.rolling(2).mean()
    volume_signal=(v>=adv(20)).astype(float)*2-1
    ans[21]=volume_signal.where(v.notna()&adv(20).notna()).mask(fast<center-std,1).mask(fast>center+std,-1).where(std.notna())
    ans[35]=rolling_rank(v,32)*(1-rolling_rank(c+h-l,16))*(1-rolling_rank(r,32))
    ans[37]=rank(corr((o-c).shift(),c,200))+rank(o-c)
    recent=1-rank(smooth(v/adv(20),9))
    ans[39]=-rank(c.diff(7)*recent)*(1+rank(r.rolling(250).sum()))
    neutral=group(c,groups.industry)
    u=rank(smooth(neutral.diff(2),8))
    z=corr(.318108*vw+(1-.318108)*o,adv(180).rolling(37).sum(),13)
    ans[63]=rank(smooth(z,12))-u
    ans[70]=-rank(vw.diff(1)).pow(rolling_rank(corr(neutral,adv(50),17),17))
    v_sector=group(v,groups.sector)
    u=rank(smooth(o.diff(1),14))
    z=rolling_rank(smooth(corr(v_sector,.634196*o+(1-.634196)*o,17),6),13)
    ans[82]=-np.minimum(u,z)
    spread=(h-l)/c.rolling(5).mean()
    ans[83]=(rank(spread.shift(2))*rank(rank(v)))/(spread/(vw-c).replace(0,np.nan))
    ans[83]=ans[83].replace([np.inf,-np.inf],np.nan)
    u=rolling_rank(smooth(corr(.967285*l+(1-.967285)*l,adv(10),6),5),3)
    z=rolling_rank(smooth(group(vw,groups.industry).diff(3),10),15)
    ans[89]=u-z
    return ans

if __name__=='__main__':
    compare_source()
    sample=sorted(random.Random(20261212).sample(range(1,102),10))
    data,t=getdata('repo65')
    d={k:v.iloc[-504:].copy() for k,v in data.items()}
    vw=proxy(d,'OHLC4')
    manual=hand(d,t,vw)
    assert sorted(manual)==sample
    results=[]
    for n in sample:
        computed=A.evaluate(n,d,t,vw)
        expected=manual[n]
        mask=expected.notna()&computed.notna()
        errors=(computed-expected).abs()
        row=[n,int(mask.sum().sum()),int((computed.isna()!=expected.isna()).sum().sum()),
             int((errors>1e-9).sum().sum()),errors.max().max()]
        print(row,flush=True)
        results.append(row)
    df=pd.DataFrame(results,columns=['id','paired','mask_mismatches','errors_over_1e-9','max_error'])
    df.to_csv(D/'manual_checks.csv',index=False)
    assert (df.paired>0).all() and (df.mask_mismatches==0).all() and (df['errors_over_1e-9']==0).all()
