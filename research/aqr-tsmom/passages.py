"""Locate original sentences in the published PDF without redistributing it."""
from pathlib import Path
import re
import unicodedata
import pymupdf

pdf = pymupdf.open(Path(__file__).parent/'local/paper.pdf')
assert len(pdf) == 23
for page, anchors in {
    230: ['Our data consist'],
    231: ['Each day, we compute', 'For the equity'],
    233: ['We estimate each', 'where the scalar', 'The parameter', 'To ensure no',
          'For each instrument s and month', 'We set the position size'],
    236: ['For the evaluation', 'Following the convention', 'We size each',
          'The overall return of the strategy']
}.items():
    raw = pdf[page-228].get_text()
    clean = unicodedata.normalize('NFKC', re.sub(r'(?<=[a-z])-\n(?=[a-z])','',raw))
    clean = ' '.join(clean.replace('\x02','−').split())
    for anchor in anchors:
        start = clean.index(anchor)
        end = clean.find('. ', start)
        if anchor.startswith('The overall'):
            end = clean.index('We analyze',start)-1
        print(page, clean[start:end+1])
