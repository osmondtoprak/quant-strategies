"""Check the replication evidence after cloning, using only tracked reports and ledgers."""
from pathlib import Path
from hashlib import sha256
import csv
import json
from math import isclose
import random
from statistics import mean,stdev
from math import sqrt

D=Path(__file__).resolve().parent
P=D.parent/'worldquant-101-alphas'

def rows(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))

def verify():
    if not __debug__: raise ValueError("Enable assertions")
    log=json.loads((P/'evaluation.json').read_text())
    plan=json.loads((P/'frozen.json').read_text())
    digest=lambda p:sha256(p.read_bytes()).hexdigest()
    assert digest(P/'frozen.json')==log['freeze_sha256']==json.loads((D/'inputs.json').read_text())['freeze']
    assert digest(P/'terminal_metrics.csv')==log['results_sha256']
    assert digest(P/'locked_coverage.csv')==log['coverage_sha256']
    assert plan['frozen_utc']<log['opened_utc']<log['evaluated_utc']<log['completed_utc']
    for file,h in plan['sha256'].items():
        assert digest(P/file)==h
    checks=rows(D/'reconciliation.csv')
    assert len({x['file'] for x in checks})==32
    for row in checks:
        name=row['file']
        assert digest(P/name)==row['published_sha256']==row['reconstructed_sha256']
        if (D/name).is_file(): assert digest(D/name)==row['published_sha256']
    trans=rows(D/'translations.csv')
    assert sorted({int(r['id']) for r in trans})==sorted(random.Random(20261214).sample(range(1,102),10))
    assert all(float(r['max_error'])<1e-9 and int(r['valid'])>0 and
               all(int(r[k])==0 for k in ('above_1e_9','different_ranks','missing_mismatch')) for r in trans)
    allsignals=rows(D/'all_signals.csv')
    assert len(allsignals)==288
    keys=['universe','source','id']
    for u in plan['weights']:
        annual=rows(P/f'{u}_annual.csv')
        raw=rows(P/f'{u}_summary.csv')
        saved=[r for r in allsignals if r['universe']==u]
        assert {int(r['id']) for r in saved}==set(range(1,102))
        for r,s in zip(saved,raw,strict=True):
            assert all(r[k]==s[k] for k in keys)
            for k in ('ic1','ic5','ic10','day5','day10','positive_share','turnover_day','net','sharpe'):
                assert isclose(float(r[k]),float(s[k]),abs_tol=1e-12)
            years=[v for v in annual if v['source']==r['source'] and v['id']==r['id']]
            assert len(years)==12
            n=0
            for year in years:
                ic=r['ic_'+year['year']]
                if not ic:
                    assert year['ic1']=='' and int(year['n'])==0
                else:
                    assert isclose(float(ic),float(year['ic1']),abs_tol=1e-10)
                    n+=int(int(year['n'])>=126 and float(ic)>.01)
            assert n==int(r['years_pass']) and (n>=9)==(r['qualified']=='True')
        survivors={a['id']:float(a['weight']) for a in rows(D/'survivors.csv') if a['universe']==u}
        assert survivors==plan['weights'][u]
    ledgers=rows(D/'ledger_check.csv')
    assert len(ledgers)==8
    for entry in ledgers:
        path=P/(entry['universe']+'_continuous_'+entry['bps']+'.csv')
        assert digest(path)==entry['ledger_sha256']
        panel=rows(path)
        if entry['period']=='locked':
            panel=[r for r in panel if r['date']>=plan['locked_from']]
        assert len(panel)==int(entry['sessions'])
        series=[float(r['net']) for r in panel]
        assert isclose(sqrt(252)*mean(series)/stdev(series),float(entry['sharpe']),abs_tol=1e-10)
    assert (D/'verdict.txt').read_bytes()==(P/'verdict.txt').read_bytes()
    print('Verified published manifests, parser sample, signal panels, weights and portfolio ledgers.')
    print((D/'verdict.txt').read_text().strip())
if __name__=='__main__': verify()
