"""Freeze, test on development data, then evaluate both books in one terminal pass."""
from datetime import datetime,timezone
from hashlib import sha256
from pathlib import Path
import json,sys,platform
import numpy as np
import pandas as pd
from market import getdata
from book import targets,allocate,stats
from blend import composite
from fetch import D,L,CUT,END,members,fetch,yf
from coverage import inventory

def digest(path):return sha256(path.read_bytes()).hexdigest()
def now():return datetime.now(timezone.utc).isoformat()
def checked_files():
    extensions=['*.py','*.csv','*.csv.gz']
    files=[D/f for f in ['protocol.md','weights.json','SKILL.md','.gitignore']]
    for glob in extensions:files.extend(D.glob(glob))
    return sorted(files)

def execute(data,sig):
    """One target tape. Carry two cost ledgers side by side through each day's event."""
    assert data['close'].index.equals(sig.index) and data['close'].columns.equals(sig.columns)
    b=sig.index.searchsorted('2013-01-01')
    dates=sig.index[b:]
    raw=targets(sig.iloc[b-1:-1],.1)
    assert len(raw)==len(dates)
    raw[-1]=0.
    live=data['volume'].gt(0).to_numpy()[b:]
    moves=data['returns'].to_numpy()[b:]
    prev={rate:np.zeros(sig.shape[1]) for rate in (10,20)}
    results={rate:[] for rate in prev}
    for date,target,available,returns in zip(dates,raw,live,moves,strict=True):
        for rate,held in prev.items():
            assert np.isfinite(returns[held!=0]).all(),date
            gain=held*np.nan_to_num(returns)
            mark=1+gain.sum()
            assert mark>0
            drift=(held+gain)/mark
            halt=np.any((~available)&((drift!=0)|(target!=0)))
            new,charge=allocate(target,drift,available,rate)
            traded=np.abs(new*(1-charge)-drift).sum()
            assert abs(traded*rate/10000-charge)<1e-12
            assert np.abs(new).sum()<=1+1e-10
            prev[rate]=new
            results[rate].append((mark*(1-charge)-1,traded,mark*charge,np.abs(new).sum(),halt,
                                   (new>0).sum(),(new<0).sum()))
    assert all(not np.any(row) for row in prev.values())
    cols=['net','turnover','cost','gross','halt','long_count','short_count']
    return {r:pd.DataFrame(a,index=dates.rename('date'),columns=cols) for r,a in results.items()}

def compare_dev(u,tapes,hold):
    # Standalone development books flatten on their last day. Continuous books carry.
    ref=pd.read_csv(D/f'{u}_development.csv',index_col=0,parse_dates=True)
    if hold:ref=ref.iloc[:-1]
    errors=[]
    for rate,key in [(10,'base'),(20,'doubled')]:
        sel=tapes[rate].loc[ref.index]
        errors.append(float(np.abs(sel.net-ref[key]).max()))
    assert max(errors)<1e-11
    return max(errors)

def prepare():
    assert not (L/'opened').exists() and not (D/'frozen.json').exists()
    w=json.loads((D/'weights.json').read_text())
    assert list(w)==['repo65','sp500']
    plan=dict(locked_from=CUT,end_exclusive=END,primary='sp500',weights=w,tail=.10,
              signal='close',fill='next close',fees_and_slippage_bps_per_side=[10,20],
              matched_evaluation='single target stream, simultaneous standard and doubled charges',
              fit='development only',neighbors=[.08,.09,.11,.12],vwap='excluded',
              eligibility='20 consecutive positive-volume bars, no future membership adjustments',
              pass_bar='full monthly t>2, positive locked and doubled net, all neighbors at least half of development Sharpe',
              versions=dict(python=platform.python_version(),pandas=pd.__version__,numpy=np.__version__,yfinance=yf.__version__))
    tests={}
    for u,weights in w.items():
        data,groups=getdata(u,need_cap=False)
        sig=pd.read_pickle(L/f'{u}_fitted.pkl')
        # Admission of extra columns, initialized with missing history, cannot change prior targets.
        expected=composite(data,groups,weights)
        pd.testing.assert_frame_equal(sig,expected)
        trials=execute(data,sig)
        err=compare_dev(u,trials,False)
        tests[u]=dict(dev_ledger_max_error=err,signal_sha256=digest(L/f'{u}_fitted.pkl'),
                      last_signal=str(sig.index[-1].date()),development_columns=len(sig.columns))
    plan.update(test=tests,sha256={p.name:digest(p) for p in checked_files()},frozen_utc=now())
    with (D/'frozen.json').open('x') as f:json.dump(plan,f,indent=2);f.write('\n')
    print('Plan',digest(D/'frozen.json'),tests)

def check_plan():
    plan=json.loads((D/'frozen.json').read_text())
    assert all(digest(D/f)==h for f,h in plan['sha256'].items())
    assert plan['weights']==json.loads((D/'weights.json').read_text())
    for u,entry in plan['test'].items():
        assert digest(L/f'{u}_fitted.pkl')==entry['signal_sha256']
    return plan

def evaluate():
    assert not (L/'opened').exists() and not (D/'terminal_metrics.csv').exists()
    plan=check_plan()
    fetch(locked=True)
    # Input checks are confined to coverage. No per-alpha tests, pruning, refits or timing changes.
    coverage=inventory(True)
    assert not coverage.bars.eq(0).any()
    assert coverage.bad_quotes.eq(0).all() and coverage.gaps.eq(0).all()
    assert coverage['last'].astype(str).eq('2026-12-11').all()
    assert coverage.loc['MSFT','first'].isoformat()==CUT
    dev=pd.read_csv(D/'dev_coverage.csv',index_col=0)
    assert coverage.loc[dev.bars.gt(0),'first'].astype(str).eq(CUT).all()
    with (L/'evaluated').open('x') as f:f.write(now())
    rows=[]
    proof=dict(freeze_sha256=digest(D/'frozen.json'),opened_utc=(L/'opened').read_text(),
               evaluated_utc=(L/'evaluated').read_text(),coverage_sha256=digest(D/'locked_coverage.csv'),
               portfolios={})
    for u,weights in plan['weights'].items():
        d,groups=getdata(u,hold=True,need_cap=False)
        pre=pd.read_pickle(L/f'{u}_fitted.pkl').reindex(columns=d['close'].columns)
        assert pre.index[-1]<pd.Timestamp(CUT)
        held=composite(d,groups,weights).loc[CUT:]
        assert held.index[0]==pd.Timestamp(CUT) and held.index[-1]==pd.Timestamp('2026-12-11')
        sig=pd.concat([pre,held])
        boundary=pd.read_csv(D/f'{u}_boundary.csv',index_col='symbol')
        first=targets(pre.tail(1))[0]
        np.testing.assert_allclose(first,boundary.first_locked_target.reindex(sig.columns,fill_value=0.),atol=1e-12)
        series=execute(d,sig)
        proof['portfolios'][u]=dict(dev_prefix_max_error=compare_dev(u,series,True),
                first_target_matches=True,locked_days=len(held),symbols=len(sig.columns),ids=list(weights))
        for rate,df in series.items():
            df.to_csv(D/f'{u}_continuous_{rate}.csv')
            for tag,part in [('all',df),('locked',df.loc[CUT:])]:
                rows.append(dict(universe=u,bps=rate,period=tag,**stats(part)))
    results=pd.DataFrame(rows)
    results.to_csv(D/'terminal_metrics.csv',index=False)
    proof.update(completed_utc=now(),results_sha256=digest(D/'terminal_metrics.csv'))
    (D/'evaluation.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(results[['universe','bps','period','net','cagr','sharpe','maxdd','t']].to_string(index=False))
if __name__=='__main__':
    if sys.argv[1:]==['freeze']:prepare()
    elif sys.argv[1:]==['evaluate']:evaluate()
    else:raise SystemExit('Specify freeze or evaluate')
