"""Save a local hash-checked copy of the authors' paper, keeping it out of the review branch."""

from hashlib import sha256
from pathlib import Path
from csv import DictReader
import requests

D = Path(__file__).resolve().parent
with (D / "sources.csv").open() as f:
    ref = next(r for r in DictReader(f) if r["source"] == "paper.pdf")
file = D / "local" / "paper.pdf"
if not file.exists():
    result = requests.get(ref["url"], timeout=(10, 45))
    result.raise_for_status()
    assert result.content.startswith(b"%PDF") and sha256(result.content).hexdigest() == ref["sha256"]
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(result.content)
assert sha256(file.read_bytes()).hexdigest() == ref["sha256"]
print("Author PDF matches the frozen source.")
