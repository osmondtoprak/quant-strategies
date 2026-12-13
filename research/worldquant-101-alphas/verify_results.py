"""Audit the saved output tables only. This script never requests market data."""
import json,statistics,math
from pathlib import Path
from hashlib import sha256
import pandas as pd
import numpy as np

D=Path(__file__).resolve().parent
def digest(file):return sha256((D/file).read_bytes()).hexdigest()
def read_daily(file):return pd.read_csv(D/file,index_col=0,parse_dates=True)
def independently(daily):
    arr=daily.net.tolist()
    peak=balance=1.
    dd=0.
    months={}
    for day,change in daily.net.items():
        balance*=1+change
        peak=max(balance,peak)
        dd=min(dd,balance/peak-1)
        k=(day.year,day.month)
        months[k]=months.get(k,1.)*(1+change)
    # These samples end in mid-December. The held-out slice begins in mid-December too.
    final=daily.index[-1]
    assert final.month==12 and final.day==11
    months.pop((final.year,final.month))
    start=daily.index[0]
    if start.month==12:months.pop((start.year,start.month))
    else:assert start.month==1 and start.day<=4
    ret=[r-1 for r in months.values()]
    stdev=statistics.stdev(arr)
    return dict(net=balance-1,cagr=math.expm1(math.log(balance)*365.2425/(final-start).days),
                vol=stdev*math.sqrt(252),sharpe=statistics.mean(arr)/stdev*math.sqrt(252),
                maxdd=dd,t=statistics.mean(ret)*math.sqrt(len(ret))/statistics.stdev(ret),
                turnover_day=statistics.mean(daily.turnover),charges_year=statistics.mean(daily.cost)*252,
                months=len(ret),sessions=len(arr),halt_days=int(daily.halt.sum()))

def verify():
    f=json.loads((D/'frozen.json').read_text())
    log=json.loads((D/'evaluation.json').read_text())
    assert log['freeze_sha256']==digest('frozen.json')
    assert log['coverage_sha256']==digest('locked_coverage.csv')
    assert log['results_sha256']==digest('terminal_metrics.csv')
    assert all(digest(file)==h for file,h in f['sha256'].items())
    chronology=[f['frozen_utc'],log['opened_utc'],log['evaluated_utc'],log['completed_utc']]
    assert chronology==sorted(chronology) and len(set(chronology))==4
    audit=pd.read_csv(D/'formula_audit.csv').set_index('id')
    assert all(not audit.loc[int(k),'uses_vwap'] for w in f['weights'].values() for k in w)
    stats=pd.read_csv(D/'terminal_metrics.csv').set_index(['universe','bps','period'])
    assert stats.index.is_unique and len(stats)==8
    records=[]
    monthly=[]
    for u in f['weights']:
        assert log['portfolios'][u]['first_target_matches']
        dev=read_daily(u+'_development.csv')
        for fee,name in [(10,'base'),(20,'doubled')]:
            daily=read_daily(f'{u}_continuous_{fee}.csv')
            assert daily.index.is_unique and daily.index.is_monotonic_increasing
            assert not daily.isna().any().any() and (daily.net>-1).all()
            assert (daily.cost>=0).all() and (daily.turnover>=0).all()
            assert daily.gross.iloc[-1]==0 and daily.gross.max()<=1.000000001
            assert daily.cost.iloc[0]>0 and daily.cost.iloc[-1]>0
            np.testing.assert_allclose(daily.net.loc[dev.index[:-1]],dev[name].iloc[:-1],rtol=0,atol=1e-11)
            # Trading costs are expressed in yesterday's NAV. Turnover uses pre-trade NAV.
            error=(daily.cost-(1+daily.net+daily.cost)*daily.turnover*(fee/10000)).abs().max()
            assert error<1e-11
            for month,rows in daily.groupby(daily.index.to_period('M')):
                monthly.append(dict(universe=u,bps=fee,month=str(month),sessions=len(rows),
                                    net=math.prod(1+x for x in rows.net)-1,
                                    turnover=rows.turnover.sum(),includes_locked=rows.index[-1]>=pd.Timestamp(f['locked_from']),
                                    crosses_boundary=rows.index[0]<pd.Timestamp(f['locked_from'])<=rows.index[-1]))
            for label,part in [('all',daily),('locked',daily.loc[f['locked_from']:])]:
                check=independently(part)
                row=stats.loc[(u,fee,label)]
                err=max(abs(row[k]-v) for k,v in check.items())
                assert err<1e-10
                assert str(part.index[0].date())==row.start and str(part.index[-1].date())==row.end
                if label=='locked':assert len(part)==log['portfolios'][u]['locked_days']
                records.append(dict(universe=u,bps=fee,period=label,metrics_checked=len(check),
                                    max_error=err,cost_identity_max_error=error,
                                    unhalted_imbalance_days=int(((part.long_count!=part.short_count)&~part.halt).sum()),
                                    mean_long_names=part.long_count.mean(),mean_short_names=part.short_count.mean()))
    report=pd.DataFrame(records)
    assert not report.unhalted_imbalance_days.sum()
    report.to_csv(D/'terminal_validation.csv',index=False)
    pd.DataFrame(monthly).to_csv(D/'monthly.csv',index=False)
    print(report.to_string(index=False))
if __name__=='__main__':verify()
