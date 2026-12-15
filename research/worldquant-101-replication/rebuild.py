"""Recreate the pre-lock screen and attacks from Run 4 inputs. No terminal code is staged."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys

import pandas as pd

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "worldquant-101-alphas"
LOCAL = HERE / "local"
DEV = LOCAL / "rebuild"
UPSTREAM = Path("strategies/worldquant-101-alphas")
FILES = ("_formulas.py alphas.py fetch.py market.py screen.py blend.py book.py "
         "verify_dev.py members.csv protocol.md dev_coverage.csv audit_parser.py").split()

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def stage():
    if not __debug__:
        raise RuntimeError('Verification requires assertions')
    LOCAL.mkdir(exist_ok=True)
    src = LOCAL / 'upstream'
    if not src.exists():
        shutil.copytree(UPSTREAM,src)
    sources = {k:sha(src/k) for k in ('SKILL.md','_formulas.py','alphas.py','run.py')}
    for k,h in sources.items():
        assert sha(UPSTREAM/k)==h
    for k in ('SKILL.md','_formulas.py','run.py'):
        assert sha(BASE/('original.py' if k=='run.py' else k))==sources[k]
    plan = json.loads((BASE/'frozen.json').read_text())
    assert plan['locked_from']=='2024-12-12'
    fresh = pd.read_html(LOCAL/'today.html',attrs={'id':'constituents'})[0]
    fresh.index=fresh.Symbol.str.replace('.','-',regex=False)
    old=pd.read_csv(BASE/'members.csv',index_col='ticker')
    small=runpy.run_path('strategies/_lib/universes.py')['SP65']
    assert sorted(small)==sorted(old.index[old.repo])
    assert fresh.index.is_unique and sorted(old.index)==sorted(fresh.index)
    assert fresh['GICS Sector'].eq(old.loc[fresh.index,'sector']).all()
    assert fresh['GICS Sub-Industry'].eq(old.loc[fresh.index,'subindustry']).all()
    coverage=pd.read_csv(BASE/'dev_coverage.csv',index_col='symbol')
    assert sorted(old.index)==sorted(coverage.index)
    assert coverage['last'].dropna().lt(plan['locked_from']).all()
    assert sha(LOCAL/'paper.pdf')=='1f9c21afe32dcb3ee77b31548acdaea00451fbfa1c0ee10c907867bcc736fce9'
    dest=DEV/'local'
    dest.mkdir(parents=True,exist_ok=True)
    for name in FILES:
        assert sha(BASE/name)==plan['sha256'][name]
        shutil.copyfile(BASE/name,DEV/name)
    assert not (DEV/'terminal.py').exists() and not (dest/'hold').exists()
    if not (dest/'dev').exists():
        shutil.copytree(BASE/'local/dev',dest/'dev')
    shutil.copyfile(LOCAL/'paper.pdf',dest/'source.pdf')
    (HERE/'inputs.json').write_text(json.dumps(dict(
        membership_source='https://en.wikipedia.org/wiki/List_of_S%26P_500_companies',
        membership_date=dt.datetime.fromtimestamp((LOCAL/'today.html').stat().st_mtime,dt.timezone.utc).isoformat(),
        membership_sha256=sha(LOCAL/'today.html'),paper_sha256=sha(LOCAL/'paper.pdf'),
        current_securities=len(fresh),repo_count=len(small),membership_changes=0,
        sector_or_subindustry_changes=0,original_code=sources,development_end=coverage['last'].max(),
        priced=int(coverage.bars.gt(0).sum()),unpriced=sorted(coverage.index[coverage.bars.eq(0)]),
        no_share_history=sorted(coverage.index[coverage.bars.gt(0)&coverage.shares.fillna(0).eq(0)]),
        freeze=sha(BASE/'frozen.json')),indent=2)+'\n')
    print('Membership and source checks complete.',flush=True)

def execute(*names):
    env=os.environ.copy()
    # Optional local PyMuPDF wheel installation from the momentum study.
    extra=HERE.parent/'aqr-tsmom/local'
    command='import sys,runpy;sys.path.insert(0,sys.argv[1]);sys.path.append(sys.argv[2]);runpy.run_path(sys.argv[3],run_name="__main__")'
    for name in names:
        assert name in ('audit_parser','screen','blend','verify_dev')
        print('Reconstruction:',name,flush=True)
        subprocess.run([sys.executable,'-B','-c',command,str(DEV),str(extra),str(DEV/(name+'.py'))],
                       check=True,env=env)
if __name__=='__main__':
    stage()
    execute('audit_parser','screen','blend','verify_dev')
