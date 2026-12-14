"""Index the journal's exact rule sentences and equations in place, without republishing the PDF."""

from pathlib import Path
from hashlib import sha256
import csv
import pymupdf as fitz

D = Path(__file__).resolve().parent
L = D / "local"
P = L / "paper.pdf"
URL = "https://pages.stern.nyu.edu/~afrazzin/pdf/Betting%20Against%20Beta%20-%20Frazzini%20and%20Pedersen.pdf"
assert (
    sha256(P.read_bytes()).hexdigest()
    == "037989a17e89d3977cc11b7de8d568a66482d92b3505b2644c53a3fb1f699968"
)
# Journal coordinates in points. Continue across columns and pages where necessary.
rules = [
    ("A", "Stock universe and market benchmark", 6, (40, 631, 264, 694), "3", "15,46-53"),
    ("B", "Benchmark continued and risk-free leg", 6, (285, 347, 508, 370), "3", "54-56,66"),
    ("C", "Excess-return inputs and daily frequency", 8, (285, 358, 508, 422), "3.1", "20-27"),
    ("D", "Volatility ratio multiplied by correlation", 8, (285, 399, 508, 475), "14", "28"),
    ("E", "Separate volatility and correlation horizons", 8, (285, 472, 508, 522), "3.1", "23-27"),
    ("F", "Daily and overlapping three-session log returns", 8, (285, 511, 508, 566), "3.1", "21-27"),
    ("G", "Data sufficiency rules", 8, (285, 555, 508, 608), "3.1", "23-27"),
    ("H", "Shrinkage rationale", 8, (285, 617, 508, 652), "3.1", "29"),
    ("I", "Fixed coefficient and prior", 9, (35, 54, 260, 134), "15", "29"),
    ("J", "Estimation versus realized loading", 9, (35, 195, 260, 302), "3.1", "67-70"),
    ("K", "Direction of rank and leg split", 9, (35, 527, 260, 592), "3.2", "32-40"),
    ("L", "Median split, weighting and frequency", 9, (281, 54, 506, 130), "3.2", "36-42,58"),
    ("M", "Centering and normalizing the ranks", 9, (281, 129, 506, 247), "16", "36-40"),
    ("N", "Leg scaling and financing", 9, (281, 247, 506, 290), "3.2", "41-42"),
    ("O", "Long and short excess payoffs", 9, (281, 285, 506, 331), "17", "41-42,54-65"),
    ("P", "Timing of the monthly information set", 11, (35, 439, 506, 484), "Figure 1", "57-65"),
]
doc = fitz.open(P)
assert len(doc) == 25
toc = []
with (D / "source_index.csv").open("w", newline="") as f:
    out = csv.writer(f, lineterminator="\n")
    out.writerow(
        ["id", "rule", "page", "section_or_equation", "original_lines", "pdf_rectangle", "page_url"]
    )
    for code, name, p, b, ref, lines in rules:
        clip = fitz.Rect(b)
        assert doc[p - 1].get_text(clip=clip).strip()
        toc.append(
            [
                1,
                f"{code}  {name} (p. {p})",
                p,
                {
                    "kind": fitz.LINK_GOTO,
                    "page": p - 1,
                    "to": fitz.Point(b[0] - 4, b[1] - 4),
                    "zoom": 1.65 if p != 11 else 1.1,
                },
            ]
        )
        margin = b[0] - 4 - (1.8 if code in "DFN" else 0)
        mark = doc[p - 1].add_line_annot(fitz.Point(margin, b[1]), fitz.Point(margin, b[3]))
        mark.set_border(width=1.3)
        mark.set_colors(stroke=(0.06, 0.43, 0.47))
        mark.set_info(title=code, content=name)
        mark.update()
        out.writerow([code, name, p, ref, lines, " ".join(map(str, b)), f"{URL}#page={p}"])
doc.set_toc(toc)
dest = L / "paper-with-rule-locations.pdf"
doc.save(dest)
with fitz.open(dest) as proof:
    assert len(proof.get_toc()) == len(rules) and len(proof) == len(doc)
    assert all(proof[i].get_text() == doc[i].get_text() for i in range(len(doc)))
    for p in (6, 8, 9, 11):
        proof[p - 1].get_pixmap(matrix=fitz.Matrix(1.25, 1.25)).save(L / f"map{p}.png")
print("Source verified. In-place rule locations", len(rules))
