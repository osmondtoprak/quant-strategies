"""Daily US stock and ETF inputs, exclusive end date. Raw market data stay local."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import runpy
import time
import sys
import pandas as pd
import numpy as np

D = Path(__file__).resolve().parent
L = D / "local"
START = "1998-01-01"
STOP = "2024-12-12"
LAST = "2024-12-11"
TRADE = "2000-01-01"
PAPER = "https://traders.berkeley.edu/papers/Statistical%20arbitrage%20in%20the%20US%20equities%20market.pdf"
PAPER_SHA = "3e3d712fbec2980fda7e9c4767a21a448df1bbb6f4e2670c3c28f7a863829fc5"
RATE = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS3MO&cosd=1997-12-01&coed=2024-12-11"


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def directory():
    u = runpy.run_path("strategies/_lib/universes.py")
    names = u["SP65"]
    sector = sorted(u["SECTOR"])
    assert len(names) == 65 and len(sector) == 9
    rows = (
        [(s, "stock", u["SECTOR_OF"][s]) for s in names]
        + [(k, "sector", k) for k in sector]
        + [("SPY", "market", "SPY")]
    )
    frame = pd.DataFrame(rows, columns=["ticker", "asset", "fund"])
    assert frame.ticker.is_unique
    frame.to_csv(D / "universe.csv", index=False)
    return frame


def file(s):
    return L / "bars" / ("daily_" + s + ".csv")


def fetch():
    import yfinance as yf
    import requests

    rec = directory()
    (L / "bars").mkdir(exist_ok=True, parents=True)
    yf.set_tz_cache_location(str(L / "yf"))

    def get(row):
        s = row.ticker
        fp = file(s)
        if not fp.exists():
            for trial in range(3):
                t = yf.Ticker(s)
                try:
                    q = t.history(
                        start=START,
                        end=STOP,
                        interval="1d",
                        auto_adjust=False,
                        actions=False,
                        timeout=22,
                    )
                    if q.empty:
                        raise ValueError("no data")
                except Exception:
                    if trial == 2:
                        raise
                    time.sleep(1 + trial)
                    continue
                q.index = q.index.tz_localize(None)
                assert q.index.min() >= pd.Timestamp(START) and q.index.max() == pd.Timestamp(
                    LAST
                ) < pd.Timestamp(STOP)
                meta = t._price_history._history_metadata or {}
                assert meta.get("currency") == "USD"
                assert meta.get("instrumentType") == ("EQUITY" if row.asset == "stock" else "ETF"), s
                q[["Adj Close", "Volume"]].to_csv(fp)
                time.sleep(0.22)
                break
        q = pd.read_csv(fp, index_col=0, parse_dates=True)
        assert q.index.is_monotonic_increasing and q.index.is_unique
        assert (q["Adj Close"] > 0).all() and q.Volume.ge(0).all()
        return [
            s,
            row.asset,
            q.index[0].date(),
            q.index[-1].date(),
            len(q),
            q.Volume.eq(0).sum(),
            digest(fp),
        ]

    with ThreadPoolExecutor(4) as ex:
        rows = list(ex.map(get, rec.itertuples()))
    r = L / "rate.csv"
    if not r.exists():
        cash = pd.read_csv(RATE, index_col=0, parse_dates=True)
        assert cash.columns.tolist() == ["DGS3MO"] and cash.index.max() == pd.Timestamp(LAST)
        cash.to_csv(r)
    cash = pd.read_csv(r, index_col=0, parse_dates=True)
    rows.append(
        ["DGS3MO", "cash", cash.index[0].date(), cash.index[-1].date(), len(cash), None, digest(r)]
    )
    info = pd.DataFrame(
        rows, columns=["ticker", "asset", "first", "last", "observations", "zero_volume", "sha256"]
    )
    info.to_csv(D / "inputs.csv", index=False)
    if not (L / "paper.pdf").exists():
        response = requests.get(PAPER, timeout=30)
        response.raise_for_status()
        assert sha256(response.content).hexdigest() == PAPER_SHA
        (L / "paper.pdf").write_bytes(response.content)
    assert digest(L / "paper.pdf") == PAPER_SHA
    print(
        info.groupby("asset").agg(
            n=("ticker", "count"),
            first=("first", "min"),
            last=("last", "max"),
            zero=("zero_volume", "sum"),
        )
    )
    print("zero volume names", list(info[info.zero_volume > 0].ticker))
    panel()


def panel():
    rec = pd.read_csv(D / "universe.csv")
    meta = pd.read_csv(D / "inputs.csv", index_col=0)
    assert meta["last"].eq(LAST).all() and LAST < STOP
    series = {}
    for k in rec.ticker:
        fp = file(k)
        assert digest(fp) == meta.loc[k, "sha256"], k
        a = pd.read_csv(fp, index_col=0, parse_dates=True)
        assert (
            a.index.is_monotonic_increasing
            and a.index.is_unique
            and len(a) == meta.loc[k, "observations"]
        )
        assert a.index.max() == pd.Timestamp(LAST) and a.index.min() >= pd.Timestamp(START)
        series[k] = a
    ix = series["SPY"].index
    for s, table in series.items():
        assert table.index.equals(ix[ix >= table.index[0]]), s
    p = pd.DataFrame({k: q["Adj Close"] for k, q in series.items()}, index=ix)
    live = pd.DataFrame({k: q.Volume for k, q in series.items()}, index=ix).gt(0)
    assert p.columns.tolist() == rec.ticker.tolist()
    assert digest(L / "rate.csv") == meta.loc["DGS3MO", "sha256"]
    cash = pd.read_csv(L / "rate.csv", index_col=0, parse_dates=True).DGS3MO.dropna()
    assert cash.index[-1] == ix[-1]
    rf = (
        cash.reindex(ix, method="ffill", tolerance=pd.Timedelta(days=7)).shift()
        * ix.to_series().diff().dt.days
        / 36500
    )
    r = p.pct_change(fill_method=None)
    assert rf.iloc[1:].notna().all() and (r.dropna() > -1).all().all()
    assert (
        ix.searchsorted(TRADE) >= 253
        and r.loc[TRADE:, rec[rec.asset != "stock"].ticker].notna().all().all()
    )
    assert live.loc[TRADE:, rec[rec.asset != "stock"].ticker].all().all()
    return rec, p, live, r, rf


if __name__ == "__main__":
    fetch()
