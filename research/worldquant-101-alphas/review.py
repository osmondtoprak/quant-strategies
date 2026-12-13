"""Run from a clean checkout. No network, raw prices or local caches required."""
from pathlib import Path
import json,math,random
from hashlib import sha256
import pandas as pd
import numpy as np
from verify_results import verify
from verify_dev import check_screen
from alphas import compile_alpha

D=Path(__file__).resolve().parent
def inspect():
    f=json.loads((D/'frozen.json').read_text())
    a=pd.read_csv(D/'formula_audit.csv')
    manual=pd.read_csv(D/'manual_checks.csv')
    assert manual.id.tolist()==sorted(random.Random(20261212).sample(range(1,102),10))
    assert manual.mask_mismatches.eq(0).all() and manual['errors_over_1e-9'].eq(0).all()
    for r in a.itertuples():
        s,inputs=compile_alpha(r.id)
        assert sha256(s.encode()).hexdigest()==r.parser_hash and r.uses_vwap==('vwap' in inputs)
    chosen=pd.read_csv(D/'selection.csv')
    pairs=pd.read_csv(D/'correlations.csv')
    terminal=pd.read_csv(D/'terminal_metrics.csv').set_index(['universe','bps','period'])
    attacks=pd.read_csv(D/'attacks.csv').set_index(['universe','case'])
    data=[]
    gates=[]
    for u,w in f['weights'].items():
        print('Checking',u,check_screen(u))
        subs=chosen[chosen.universe==u]
        summary=pd.read_csv(D/f'{u}_summary.csv')
        for kind in ['direct','OHLC4','HLC3']:
            entries=summary[(summary.source==kind)&summary.qualified].sort_values(['ic1','id'],ascending=[False,True])
            selection=subs[subs.source==kind].set_index('id')
            assert entries.id.tolist()==selection.index.tolist()
            used={}
            for r in entries.itertuples():
                q=pairs[(pairs.universe==u)&(pairs.source==kind)&(pairs.id==r.id)]
                assert q.better.tolist()==list(used) and q.days.gt(0).all()
                hits=q[q.correlation>.7]
                if len(hits):
                    assert hits.better.iloc[0]==selection.loc[r.id,'drop_for']
                    assert selection.loc[r.id,'weight']==0
                else:
                    assert pd.isna(selection.loc[r.id,'drop_for'])
                    used[r.id]=r.ic1
            for k,val in used.items():
                frac=val/sum(used.values())
                assert abs(frac-selection.loc[k,'weight'])<1e-12
                if kind=='direct':assert abs(w[str(k)]-frac)<1e-12
            if kind=='direct':assert set(map(int,w))==set(used)
        daily=pd.read_csv(D/f'{u}_continuous_10.csv',index_col=0,parse_dates=True)
        for label,part in [('all',daily),('locked',daily.loc[f['locked_from']:])]:
            data.append(dict(universe=u,period=label,
                     mean_net_bps=part.net.mean()*10000,mean_charge_bps=part.cost.mean()*10000,
                     daily_turnover=part.turnover.mean(),annual_charges=part.cost.mean()*252,
                     up_days=(part.net>0).sum(),sessions=len(part)))
        t=terminal.loc[(u,10,'all'),'t']
        locked=terminal.loc[(u,10,'locked'),'net']
        gates.append([u,'t above 2',t,2,t>2])
        gates.append([u,'locked return',locked,0,locked>0])
        for tag,ret in [('development',attacks.loc[(u,'doubled'),'net']),
                        ('full',terminal.loc[(u,20,'all'),'net']),
                        ('locked',terminal.loc[(u,20,'locked'),'net'])]:
            gates.append([u,tag+' at doubled costs',ret,0,ret>0])
        threshold=attacks.loc[(u,'base'),'sharpe']/2
        for neighbor in f['neighbors']:
            key=f'tail_{neighbor*100:.0f}'
            sharpe=attacks.loc[(u,key),'sharpe']
            gates.append([u,key+' Sharpe',sharpe,threshold,sharpe>=threshold])
    pd.DataFrame(data).to_csv(D/'trading_costs.csv',index=False)
    g=pd.DataFrame(gates,columns=['universe','test','actual','threshold','passed'])
    g.to_csv(D/'criteria.csv',index=False)
    p=f['primary']
    result=g[g.universe==p].passed.all()
    full=terminal.loc[(p,10,'all')]
    locked=terminal.loc[(p,10,'locked')]
    reason='all thresholds passed' if result else 'turnover and locked losses'
    if not result:
        assert locked.net<0 and full.turnover_day>1
    verdict=(f"WORLDQUANT-101 | {'SURVIVES' if result else 'DIES'} | SHARPE ALL / LOCKED "
             f"{full.sharpe:.2f} / {locked.sharpe:.2f} | MAX DD {full.maxdd:.2%} | T-STAT {full.t:.2f} | "
             f"{reason} | NEXT TEST weekly rebalancing")
    (D/'verdict.txt').write_text(verdict+'\n')
    print(verdict)
if __name__=='__main__':
    verify()
    inspect()
