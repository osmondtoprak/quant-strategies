"""Show the authors' rule sentences directly from a local copy of the journal PDF."""
from pathlib import Path
import pymupdf
import re
import unicodedata
doc=pymupdf.open(Path(__file__).parent/'local/paper.pdf')
assert len(doc)==25
for page, phrases in {
    6:['Our US equity data','Excess returns are above'],
    8:['We estimate preranking','Whenever possible','Our estimated beta','First, we use','Second, we use','We require at least'],
    9:['for simplicity, instead','When we regress','To construct each BAB','The ranked securities','The low-','In each portfolio','The portfolios are','More formally','The portfolio weights','To construct the BAB','The BAB is']
}.items():
    s=unicodedata.normalize('NFKC',doc[page-1].get_text())
    s=' '.join(re.sub(r'(?<=[a-z])-\n(?=[a-z])','',s).split())
    for key in phrases:
        start=s.index(key.replace('preranking','pre-ranking'))
        stop=re.search(r'\.(?=\d* [A-Z]|$)',s[start:])
        print(page,s[start:start+stop.end()] if stop else s[start:])
