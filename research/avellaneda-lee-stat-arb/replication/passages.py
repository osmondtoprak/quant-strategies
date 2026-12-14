"""Local source reader. Anchor each rule to the authors' original typesetting."""

from pathlib import Path
from hashlib import sha256
import csv
import pymupdf as fitz

D = Path(__file__).resolve().parent
L = D / "local"
URL = "https://traders.berkeley.edu/papers/Statistical%20arbitrage%20in%20the%20US%20equities%20market.pdf"
HASH = "3e3d712fbec2980fda7e9c4767a21a448df1bbb6f4e2670c3c28f7a863829fc5"
# One cover sheet precedes journal page 761. A passage can continue in the next column.
RANGES = [
    (
        "A0",
        "Daily estimation, sample dates and stock coverage",
        3,
        (299, 612, 546, 758),
        "1",
        "48–57, 67–68",
    ),
    ("A", "Universe and point-in-time size filter", 4, (51, 64, 298, 124), "1", "48–57"),
    ("B", "Estimation window", 4, (51, 123, 298, 244), "1", "20, 66–76"),
    ("C", "Information available and trading costs", 4, (51, 243, 298, 387), "1", "67–68, 88"),
    ("D", "Factor regression", 4, (307, 64, 553, 287), "4–5", "26–33"),
    ("D1", "Net portfolio betas", 4, (307, 287, 554, 408), "6", "82–85"),
    ("D2", "Stocks used to estimate PCA", 4, (307, 619, 554, 742), "2.1", "PCA"),
    ("E", "Adjusted returns and standardization", 5, (42, 63, 289, 317), "2.1", "57"),
    ("F", "Sample correlation and 252-session history", 5, (42, 317, 289, 606), "8", "PCA"),
    ("G", "Descending eigensystem", 5, (42, 605, 289, 739), "2.1", "PCA"),
    ("H", "Tradable eigenportfolio weights and returns", 5, (299, 393, 548, 647), "9", "PCA"),
    ("I", "One sector fund per stock", 8, (51, 756, 297, 787), "2.3", "51–61"),
    ("J", "Sector regression continued", 8, (307, 312, 554, 396), "2.3", "26–33"),
    ("K", "OU mean reversion and stationary variance", 10, (51, 423, 300, 583), "13–14", "34–42"),
    ("L", "Speed threshold and pure s-score", 10, (307, 515, 554, 762), "15", "21–22, 39–45"),
    ("M", "Four strict directions and hedge amounts", 11, (42, 389, 288, 565), "16", "23, 77–85"),
    ("N", "Numerical opening and closing bands", 11, (42, 564, 288, 760), "4.1", "23, 77–81"),
    ("N1", "Signal without a drift adjustment", 12, (51, 187, 297, 393), "4.2", "43–45"),
    ("O", "Daily review, invalid fits, close and costs", 12, (51, 451, 298, 612), "5", "67–81, 88"),
    ("P", "Portfolio cash and stock accounting", 12, (51, 609, 299, 736), "5", "82–88"),
    ("Q", "Equal stock allocation and financing assumptions", 12, (307, 63, 553, 219), "5", "82"),
    ("Q1", "Leverage and holding the full stock position", 12, (307, 219, 553, 472), "5", "82"),
    ("Q2", "SPY identified for the market hedge", 12, (307, 680, 553, 715), "5.1", "PCA"),
    ("R", "Existing positions and entry-only sizing", 12, (51, 742, 554, 783), "5 footnote", "82"),
    ("S", "Cross-sectional centering across models", 13, (42, 613, 289, 785), "18", "43–45"),
    ("T", "Traded sector ETFs", 13, (299, 622, 547, 784), "5.2", "82–85"),
    ("U", "Daily SPY hedge and 15 eigenportfolios", 14, (51, 548, 299, 704), "5.3", "PCA"),
    ("V", "Variable explained variance alternative", 14, (307, 593, 554, 785), "5.4", "PCA diagnostic"),
    ("W", "OLS with an intercept", 22, (51, 577, 299, 761), "Appendix A", "26–32"),
    ("X", "Cumulative residuals and zero endpoint", 22, (307, 63, 554, 330), "Appendix A", "33"),
    ("Y", "AR pairs, intercept, speed and scale", 22, (307, 328, 554, 616), "A1", "34–42"),
    ("Z", "Rejection and equilibrium score", 22, (307, 618, 554, 760), "Appendix A", "39–45"),
    ("AA", "Zero endpoint and centered mean", 23, (42, 61, 289, 177), "Appendix A", "43–45"),
    ("AA1", "Centered score continued", 23, (299, 61, 546, 160), "A2", "43–45"),
]


def main():
    source = L / "paper.pdf"
    if not source.exists():
        import requests

        r = requests.get(URL, timeout=35)
        r.raise_for_status()
        assert sha256(r.content).hexdigest() == HASH
        L.mkdir(exist_ok=True)
        source.write_bytes(r.content)
    assert sha256(source.read_bytes()).hexdigest() == HASH
    doc = fitz.open(source)
    assert len(doc) == 23
    before = [p.get_text() for p in doc]
    toc = []
    with (D / "source_index.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "id",
                "rule",
                "journal_page",
                "pdf_page",
                "section_or_equation",
                "upstream_lines",
                "rectangle",
                "url",
            ]
        )
        for code, label, page, box, section, lines in RANGES:
            p = doc[page - 1]
            rect = fitz.Rect(box)
            assert p.get_text(clip=rect).strip(), (code, box)
            toc.append(
                [
                    1,
                    f"{code}   {label}  ·  p. {page+759}",
                    page,
                    dict(
                        kind=fitz.LINK_GOTO,
                        page=page - 1,
                        to=fitz.Point(rect.x0 - 9, rect.y0 - 7),
                        zoom=1.4 if rect.width < 360 else 1.0,
                    ),
                ]
            )
            x = box[0] - 4
            note = p.add_line_annot((x, box[1]), (x, box[3]))
            note.set_colors(stroke=(0.02, 0.42, 0.44))
            note.set_border(width=1.3)
            note.set_info(title=code, content=label)
            note.update()
            w.writerow(
                [
                    code,
                    label,
                    page + 759,
                    page,
                    section,
                    lines,
                    " ".join(map(str, box)),
                    URL + "#page=" + str(page),
                ]
            )
    doc.set_toc(toc)
    target = L / "paper-with-rule-locations.pdf"
    doc.save(target)
    with fitz.open(target) as verified:
        assert len(verified.get_toc()) == len(RANGES)
        assert [p.get_text() for p in verified] == before
        for n in sorted({row[2] for row in RANGES}):
            verified[n - 1].get_pixmap(matrix=fitz.Matrix(1.07, 1.07)).save(L / f"rule-{n}.png")
    print("Verified all rule bookmarks against original text", len(toc))


if __name__ == "__main__":
    main()
