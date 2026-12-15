"""Compare regenerated development panels, then audit saved ledgers. No raw holdout access."""
import json
import math
import shutil
import statistics as st
from pathlib import Path
import pandas as pd
import numpy as np
from rebuild import HERE, BASE, DEV, sha

BOOKS=('repo65','sp500')
FIELDS=('ic1','ic5','ic10','day5','day10','turnover','net')

def match():
    files=['manual_checks.csv','formula_audit.csv','correlations.csv','weights.json',
           'selection.csv','survivors.csv','attacks.csv','validation.csv']
    for u in BOOKS:
        files.extend(f'{u}_{name}.csv' for name in ('annual','summary','development','prelock_base','boundary'))
        files.extend(f'{u}_{name}.csv.gz' for name in FIELDS)
    checks=[]
    for name in files:
        old,new=sha(BASE/name),sha(DEV/name)
        checks.append({'file':name,'published_sha256':old,'reconstructed_sha256':new,'identical':old==new})
    frame=pd.DataFrame(checks)
    frame.to_csv(HERE/'reconciliation.csv',index=False)
    print('Rebuilt artifacts',frame.identical.value_counts().to_dict())
    assert frame.identical.all(),frame.loc[~frame.identical,'file'].tolist()
    p=pd.read_csv(DEV/'correlations.csv')
    pd.testing.assert_frame_equal(p.loc[p.source=='direct'].drop(columns='source').reset_index(drop=True),
                                  pd.read_csv(HERE/'direct_pairs.csv'),atol=1e-12,rtol=0)
    # Reconstruct the whole annual filter from daily IC, with no stock-level price access.
    summaries=[]
    annual=[]
    support=[]
    direct=pd.read_csv(DEV/'survivors.csv')
    for u in BOOKS:
        daily=pd.read_csv(DEV/f'{u}_ic1.csv.gz',index_col=0,parse_dates=True)
        assert daily.index.max()<pd.Timestamp('2024-12-12') and daily.iloc[-1].isna().all()
        s=pd.read_csv(DEV/f'{u}_summary.csv')
        s['column']=[f'A{i:03}_{k}' for i,k in zip(s.id,s.source)]
        assert s.column.tolist()==daily.columns.tolist()
        years=daily.groupby(daily.index.year)
        avg=years.mean()
        n=years.count()
        passes=(avg>.01)&(n>=126)
        assert len(avg)==12 and s.id.nunique()==101
        np.testing.assert_array_equal(passes.sum().values,s.years_pass)
        np.testing.assert_array_equal((passes.mean()>=.70).values,s.qualified)
        np.testing.assert_allclose(daily.mean(),s.ic1,atol=1e-10,rtol=0)
        np.testing.assert_allclose(daily.gt(0).sum()/daily.count(),s.positive_share,atol=1e-12,rtol=0)
        # Check whether the minimum observation rule changed any qualifying IDs.
        simple=(avg>.01).mean()>=.70
        for kind in ('direct','OHLC4','HLC3'):
            cols=s.loc[s.source==kind,'column']
            delta=simple[cols].ne(passes[cols].mean()>=.70)
            support.append(dict(universe=u,source=kind,series=len(cols),
                with_floor=int((passes[cols].mean()>=.70).sum()),without_floor=int(simple[cols].sum()),
                changed_ids=int(delta.sum())))
        table=s[['universe','id','source','years_pass','valid_days','ic1','ic5','ic10','day5','day10',
                 'positive_share','turnover_day','net','sharpe','qualified']].copy()
        for y in avg.index:
            table[f'ic_{y}']=avg.loc[y].values
        summaries.append(table)
        ix=direct.loc[direct.universe==u,'id']
        a=pd.read_csv(DEV/f'{u}_annual.csv')
        annual.append(a.loc[a.id.isin(ix)&a.source.eq('direct')])
    pd.DataFrame(support).to_csv(HERE/'annual_minimum.csv',index=False)
    allrows=pd.concat(summaries,ignore_index=True)
    allrows.to_csv(HERE/'all_signals.csv',index=False)
    pd.concat(annual,ignore_index=True).to_csv(HERE/'survivor_years.csv',index=False)
    for name in ('attacks.csv','survivors.csv','selection.csv','validation.csv'):
        shutil.copyfile(DEV/name,HERE/name)

def summarize(ledger):
    equity=peak=1.
    dd=0.
    months={}
    for date,ret in ledger.net.items():
        equity*=1+ret
        peak=max(peak,equity)
        dd=min(dd,equity/peak-1)
        month=date.strftime('%Y-%m')
        months[month]=months.get(month,1.)*(1+ret)
    # The full sample starts on the first trading day of Jan 2013. The first
    # locked month and the final month of both ledgers are partial Decembers.
    assert ledger.index[0].strftime('%F') in ('2013-01-02','2024-12-12')
    assert ledger.index[-1].strftime('%F')=='2026-12-11'
    del months['2026-12']
    if ledger.index[0].year==2024:del months['2024-12']
    xs=[r-1 for r in months.values()]
    return dict(sessions=len(ledger),months=len(xs),net=equity-1,
                sharpe=math.sqrt(252)*st.mean(ledger.net)/st.stdev(ledger.net),maxdd=dd,
                t=math.sqrt(len(xs))*st.mean(xs)/st.stdev(xs),turnover_day=st.mean(ledger.turnover))

def confirm():
    f=json.loads((BASE/'frozen.json').read_text())
    rec=json.loads((BASE/'evaluation.json').read_text())
    assert all(sha(BASE/k)==v for k,v in f['sha256'].items())
    assert sha(BASE/'frozen.json')==rec['freeze_sha256']
    assert sha(BASE/'terminal_metrics.csv')==rec['results_sha256']
    assert sha(BASE/'locked_coverage.csv')==rec['coverage_sha256']
    assert f['frozen_utc']<rec['opened_utc']<rec['evaluated_utc']<rec['completed_utc']
    assert f['weights']==json.loads((DEV/'weights.json').read_text())
    saved=pd.read_csv(BASE/'terminal_metrics.csv').set_index(['universe','bps','period'])
    results=[]
    for u in BOOKS:
        assert list(f['weights'][u])==rec['portfolios'][u]['ids']
        assert rec['portfolios'][u]['first_target_matches']
        dev=pd.read_csv(DEV/f'{u}_development.csv',index_col=0,parse_dates=True)
        for rate,case in [(10,'base'),(20,'doubled')]:
            fname=f'{u}_continuous_{rate}.csv'
            df=pd.read_csv(BASE/fname,index_col=0,parse_dates=True)
            assert df.index.is_unique and df.index.is_monotonic_increasing and df.notna().all().all()
            assert df.net.gt(-1).all() and df.gross.max()<=1+1e-10 and df.gross.iloc[-1]==0
            assert (df.loc[~df.halt,'long_count']==df.loc[~df.halt,'short_count']).all()
            assert df[df.index<f['locked_from']].index.equals(dev.index)
            np.testing.assert_allclose(dev[case].iloc[:-1],df.net.iloc[:len(dev)-1],atol=1e-11,rtol=0)
            for name,x in [('all',df),('locked',df.loc[f['locked_from']:])]:
                if name=='locked': assert len(x)==rec['portfolios'][u]['locked_days']
                calc=summarize(x)
                ref=saved.loc[(u,rate,name)]
                err=max(abs(a-ref[k]) for k,a in calc.items())
                # Daily cost in prior close equity. Turnover in current pretrade equity.
                gap=(x.cost-(1+x.net+x.cost)*x.turnover*rate/10000).abs().max()
                assert err<1e-10 and gap<1e-12
                results.append(dict(universe=u,bps=rate,period=name,**calc,
                             daily_net_bp=1e4*x.net.mean(),daily_cost_bp=1e4*x.cost.mean(),
                             worst_day=x.net.min(),worst_date=x.net.idxmin().date(),
                             ledger_sha256=sha(BASE/fname),max_metric_error=err,max_cost_error=gap))
    z=pd.DataFrame(results)
    z.to_csv(HERE/'ledger_check.csv',index=False)
    a=pd.read_csv(HERE/'attacks.csv').set_index(['universe','case'])
    stats=z.set_index(['universe','bps','period'])
    gates=[]
    for u in BOOKS:
        threshold=a.loc[(u,'base'),'sharpe']/2
        tests={'monthly_t':stats.loc[(u,10,'all'),'t']>2,
               'positive_locked':stats.loc[(u,10,'locked'),'net']>0,
               'positive_double':min(a.loc[(u,'doubled'),'net'],stats.loc[(u,20,'all'),'net'],
                                     stats.loc[(u,20,'locked'),'net'])>0,
               'four_neighbors':all(a.loc[(u,f'tail_{100*t:.0f}'),'sharpe']>=threshold for t in f['neighbors'])}
        gates.append(dict(universe=u,**tests,verdict='SURVIVES' if all(tests.values()) else 'DIES'))
    g=pd.DataFrame(gates).set_index('universe')
    g.to_csv(HERE/'gates.csv')
    u=f['primary']
    row=stats.loc[(u,10,'all')]
    held=stats.loc[(u,10,'locked')]
    assert held.net<0 and row.turnover_day>1
    verdict=(f"WORLDQUANT-101 | {g.loc[u,'verdict']} | SHARPE ALL / LOCKED {row.sharpe:.2f} / "
             f"{held.sharpe:.2f} | MAX DD {row.maxdd:.2%} | T-STAT {row.t:.2f} | "
             "turnover and locked losses | NEXT TEST weekly rebalancing")
    assert verdict==(BASE/'verdict.txt').read_text().strip()
    (HERE/'verdict.txt').write_text(verdict+'\n')
    print(verdict)

if __name__=='__main__':
    if not __debug__: raise RuntimeError('Assertions are required')
    match()
    confirm()
