"""Read the journal's original sentences and equations on demand from its PDF."""
from pathlib import Path
import hashlib
import pymupdf
import re
p=Path(__file__).parent/'local/paper.pdf'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='3e3d712fbec2980fda7e9c4767a21a448df1bbb6f4e2670c3c28f7a863829fc5'
doc=pymupdf.open(p)
# Source ranges point into the reader's own PDF. PDF glyph extraction can
# corrupt formulas, so the browser can also open the original typeset page.
ranges=[
 ('Window',763,'For each stock, the estimation','The length of the window'),
 ('Standardization and correlation',764,'Since some stocks','The dimensions of'),
 ('PCA estimation horizon',764,'In this paper, we always','The commonly used solution'),
 ('Eigenvalue ordering',764,'We consider the eigenvectors','A cursory analysis'),
 ('Factor returns and projection',764,'For each index j','Thus, the PCA approach'),
 ('Sector mapping',767,'We associate to','3. A relative-value'),
 ('OLS and cumulative path',781,'The first step is','The vanishing of'),
 ('OU and eligibility',781,'The estimation of the OU','Notice that the s-score'),
 ('Centered score',782,'The last caveat','782 M.'),
 ('Entries, exits, hedge units',770,'Our basic trading signal','The rationale for opening'),
 ('Daily rejection and costs',771,'Estimation of parameters','Let Et'),
 ('Sizing',771,'The last line in','For example, if we expect'),
 ('Mean centering',772,'We introduced the adjusted','The results of back-testing'),
 ('PCA hedge and factor count',773,'The back-testing results','The first set of results')]
for label,page,start,end in ranges:
    s=re.sub(' +',' ',doc[page-760].get_text().replace('\n',' '))
    i=s.index(start)
    j=s.index(end,i)
    print(f'\n{label} (p. {page}, PDF page {page-759})\n{s[i:j].strip()}')
