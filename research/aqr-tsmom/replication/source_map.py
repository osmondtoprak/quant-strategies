"""Add reader bookmarks to the locally held paper. Never publish the source PDF."""
from pathlib import Path
from hashlib import sha256
import pymupdf as pdf

D=Path(__file__).resolve().parents[1]/'local'
src=D/'paper.pdf'
assert sha256(src.read_bytes()).hexdigest()=='7682f8e97eb4b77591dc85e36731ff51ed031970cdde81678108734db9478379'
# Labels and bounding boxes are navigation metadata only. Journal page coordinates in points.
ranges=[
('A   Instruments and coverage',230,(283,548,510,602)),
('B   Daily excess returns and compounding',231,(34,96,261,192)),
('C   Volatility model and equation 1',233,(34,107,260,235)),
('D   Annualization, decay and timing',233,(34,236,260,364)),
('E   Direction and inverse-volatility sizing',233,(279,431,505,499)),
('F   Holding periods and return timing',233,(279,567,505,694)),
('G   Return timing continued',234,(38,619,265,695)),
('H   Study dates and availability',236,(38,84,265,171)),
('I   Choice of lookback and holding period',236,(38,298,265,386)),
('J   Per-instrument target',236,(38,419,265,514)),
('K   Single-instrument equation 5',236,(38,590,265,648)),
('L   Equal aggregation over available signals',236,(283,221,510,276))]
doc=pdf.open(src)
toc=[]
for label,page,box in ranges:
    n=page-228
    area=pdf.Rect(box)
    assert doc[n].get_text(clip=area).strip()
    toc.append([1,f'{label} (p. {page})',n+1,{'kind':pdf.LINK_GOTO,'page':n,'to':pdf.Point(area.x0-5,area.y0-9),'zoom':1.6}])
    mark=doc[n].add_rect_annot(area)
    mark.set_border(width=.7)
    mark.set_colors(stroke=(.02,.42,.42))
    mark.update()
doc.set_toc(toc)
dest=D/'paper-rule-bookmarks.pdf'
doc.save(dest)
with pdf.open(dest) as review:
    assert len(review.get_toc())==len(ranges)
    assert all(a[2]==b[1]-227 for a,b in zip(review.get_toc(),ranges))
print('Source bookmarks checked:',len(ranges))
