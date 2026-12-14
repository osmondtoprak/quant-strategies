"""Recover delisted names exclusively from documented pre-embargo yfinance snapshots."""

from archives import ARC, download, zipfile, pd, D, time, digest
from concurrent.futures import ThreadPoolExecutor
import sys

EXCLUDE = set(
    "AA ADT ALTR ARNC BEAM BTU CTRA DD DELL DOW IGT LIFE LSI MON PLL SE WLTW S XL DNB".split()
)
CHECKS = set("AAPL MSFT JPM XOM KO PFE AMD GME AIV URBN".split())


def wanted(year):
    symbols = pd.read_csv(ARC / f"{year}_symbols.csv", usecols=["Symbol"]).Symbol
    q = pd.read_csv(D / "former_spells.csv")
    extinct = set(q[~q.status.isin(["recovered", "earlier spell"])].former) - EXCLUDE
    return sorted((extinct | CHECKS) & set(symbols))


def get20():
    dest = ARC / "y2020"

    def get(s):
        try:
            download(2020, "stocks/" + s + ".csv", dest / (s + ".csv"))
        except Exception as e:
            print("unavailable", s, type(e).__name__, flush=True)
        time.sleep(0.4)

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(get, wanted(2020)))
    print("2020", len(list(dest.glob("*.csv"))), "files", flush=True)


def get21():
    dest = ARC / "y2021"
    dest.mkdir(exist_ok=True)
    selection = set(wanted(2021))
    assert (
        digest(ARC / "2021.zip") == "22f61a91843c579577a1757bd31653fd998ba8054723da3d4b41d994cda46373"
    )
    with zipfile.ZipFile(ARC / "2021.zip") as z:
        assert z.getinfo("full_stock_df.csv").file_size < 2200_000_000
        with z.open("full_stock_df.csv") as src:
            fields = ["Date", "Adj Close", "Close", "Volume", "Name"]
            kept = []
            for df in pd.read_csv(src, usecols=fields, chunksize=200000, na_filter=False):
                keep = df[df.Name.isin(selection)]
                if len(keep):
                    kept.append(keep)
            out = pd.concat(kept)
            for sym, rows in out.groupby("Name"):
                assert sym in selection
                rows.drop(columns="Name").to_csv(dest / f"{sym}.csv", index=False)
        print("2021", out.Name.nunique(), "files", flush=True)


if __name__ == "__main__":
    if "2020" in sys.argv:
        get20()
    if "2021" in sys.argv:
        get21()
