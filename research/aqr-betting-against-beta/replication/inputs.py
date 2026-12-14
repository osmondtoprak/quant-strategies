"""Bounded daily data. All membership reference files are separate from market observations."""

import runpy, sys, re, logging, time, json, hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
import yfinance as yf

D = Path(__file__).resolve().parent
L = D / "local"
START = "2002-01-01"
STOP = "2024-12-12"  # exclusive, preserves the stricter original BAB boundary
ASOF = "2026-12-13"
FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS3MO&cosd=1992-12-01&coed=2024-12-11"
PAPER = "https://pages.stern.nyu.edu/~afrazzin/pdf/Betting%20Against%20Beta%20-%20Frazzini%20and%20Pedersen.pdf"
SOURCES = {
    "current.html": "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies",
    "changes.html": "https://en.wikipedia.org/wiki/Historical_components_of_the_S%26P_500",
    "paper.pdf": PAPER,
}


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def path(s):
    return L / "quotes" / f"bar_{s}.csv"


def universe():
    current = pd.read_html(L / "current.html")[0]
    cur = current[["Symbol", "GICS Sector", "Date added", "CIK"]].copy()
    cur.columns = ["symbol", "sector", "entry", "cik"]
    cur.symbol = cur.symbol.str.replace(".", "-", regex=False)
    repo = runpy.run_path("strategies/_lib/universes.py")["SP65"]
    cur["repo"] = cur.symbol.isin(repo)
    assert len(cur) == 503 and cur.symbol.is_unique and cur.repo.sum() == len(repo) == 65
    cur.entry = pd.to_datetime(cur.entry, format="mixed")
    assert cur.entry.max() <= pd.Timestamp(ASOF)
    cur.to_csv(D / "roster.csv", index=False)
    a = pd.read_html(L / "changes.html")[0].iloc[:, :6].copy()
    a.columns = ["date", "addition", "new_name", "removal", "old_name", "reason"]
    a.date = pd.to_datetime(a.date, format="mixed")
    a = a[(a.date >= "2013-01-01") & (a.date <= ASOF)].sort_values("date", kind="stable")
    for k in ["addition", "removal"]:
        a[k] = a[k].str.strip(" |").str.replace(".", "-", regex=False)
        assert a[k].dropna().str.fullmatch("[A-Z-]+").all()
    a.to_csv(L / "events_with_names.csv", index=False)
    a[["date", "addition", "removal"]].to_csv(D / "events.csv", index=False)
    sources = [dict(source=k, url=url, sha256=digest(L / k)) for k, url in SOURCES.items()]
    assert sources[-1]["sha256"] == "037989a17e89d3977cc11b7de8d568a66482d92b3505b2644c53a3fb1f699968"
    pd.DataFrame(sources).to_csv(D / "sources.csv", index=False)
    old = pd.read_csv(D.parent / "directory.csv", index_col="ticker", parse_dates=["added"])
    assert set(old.index) == set(cur.symbol)
    print(
        "Current directory, repo, dated events, unique removals:",
        len(cur),
        cur.repo.sum(),
        len(a),
        a.removal.nunique(),
    )
    print(
        "Changes to sector or admission",
        (cur.sector != cur.symbol.map(old.sector)).sum(),
        (cur.entry != cur.symbol.map(old.added)).sum(),
    )


def collect(batch):
    assert batch in ["repo", "sp", "removed", "alias"]
    (L / "quotes").mkdir(exist_ok=True, parents=True)
    yf.set_tz_cache_location(str(L / "yf_cache"))
    logging.getLogger("yfinance").setLevel(logging.CRITICAL)
    t = pd.read_csv(D / "roster.csv").set_index("symbol")
    if batch == "repo":
        tickers = ["SPY"] + t[t.repo].index.tolist()
    elif batch == "sp":
        tickers = t[~t.repo].index.tolist()
    elif batch == "removed":
        tickers = sorted(set(pd.read_csv(D / "events.csv").removal.dropna()) - set(t.index))
    else:
        tickers = sorted(set(pd.read_csv(D / "identity.csv").quote.dropna()) - set(t.index))

    def one(s):
        assert re.fullmatch("[A-Z-]+", s)
        p = path(s)
        note = p.with_suffix(".json")
        if p.exists() and note.exists():
            return json.loads(note.read_text())
        error = "unavailable"
        for attempt in range(2):
            if attempt:
                time.sleep(0.65)
            try:
                y = yf.Ticker(s)
                a = y.history(
                    start=START, end=STOP, interval="1d", auto_adjust=False, actions=False, timeout=20
                )
                if a.empty:
                    continue
                a.index = a.index.tz_localize(None)
                assert a.index.is_unique and a.index.is_monotonic_increasing
                assert a.index.min() >= pd.Timestamp(START) and a.index.max() < pd.Timestamp(STOP)
                # Use identifiers already attached to this bounded reply, never request a metadata chart.
                m = y._price_history._history_metadata or {}
                ident = {
                    k: m.get(k)
                    for k in ("currency", "exchangeName", "instrumentType", "longName", "shortName")
                }
                a[["Adj Close", "Close", "Volume"]].to_csv(p)
                record = dict(
                    symbol=s,
                    first=str(a.index.min().date()),
                    last=str(a.index.max().date()),
                    bars=len(a),
                    sha256=digest(p),
                    **ident,
                    status="ok",
                )
                note.write_text(json.dumps(record))
                time.sleep(0.10)
                return record
            except AssertionError:
                raise
            except Exception as exc:
                error = type(exc).__name__
        return dict(symbol=s, bars=0, status=error)

    with ThreadPoolExecutor(5) as pool:
        rows = list(pool.map(one, tickers))
    x = pd.DataFrame(rows)
    x.to_csv(L / f"{batch}_identities.csv", index=False)
    x.drop(columns=["longName", "shortName"], errors="ignore").to_csv(
        D / f"{batch}_coverage.csv", index=False
    )
    print(
        batch,
        "requested",
        len(x),
        "priced",
        x.bars.gt(0).sum(),
        "missing",
        x.bars.eq(0).sum(),
        flush=True,
    )
    if batch in ["repo", "sp"]:
        print(x[x.bars == 0].symbol.tolist(), flush=True)


def rate():
    a = pd.read_csv(FRED, index_col=0, parse_dates=True)
    assert a.index.max() == pd.Timestamp("2024-12-11") and a.columns.tolist() == ["DGS3MO"]
    a.to_csv(L / "cash.csv")
    pd.DataFrame(
        [
            dict(
                series="DGS3MO",
                url=FRED,
                first=a.index.min().date(),
                last=a.index.max().date(),
                n=len(a),
                sha256=digest(L / "cash.csv"),
            )
        ]
    ).to_csv(D / "cash.csv", index=False)
    print("Cash observations", len(a), flush=True)


if __name__ == "__main__":
    for k in sys.argv[1:]:
        if k == "universe":
            universe()
        elif k == "rate":
            rate()
        else:
            collect(k)
