"""Optional alternative reading of 'biggest' using the observed share-count subset."""

import time, logging
from concurrent.futures import ThreadPoolExecutor
from inputs import D, L, path, START, STOP, pd, np, yf, digest


def sizes():
    logging.getLogger("yfinance").setLevel(logging.CRITICAL)
    dest = L / "capital"
    dest.mkdir(exist_ok=True, parents=True)
    yf.set_tz_cache_location(str(L / "size_cache"))
    stocks = pd.read_csv(D / "roster.csv").sort_values("repo", ascending=False).symbol

    def one(s):
        base = dict(symbol=s, observations=0)
        if not path(s).exists():
            return dict(**base, status="no price")
        fp = dest / (s + ".csv")
        sp = dest / (s + ".splits")
        try:
            if not fp.exists():
                t = yf.Ticker(s)
                a = t.get_shares_full(start=START, end=STOP)
                if a is None or a.empty:
                    return dict(**base, status="no shares")
                a.index = a.index.tz_localize(None).normalize()
                a = a[(a > 0) & (a.index >= pd.Timestamp(START)) & (a.index < pd.Timestamp(STOP))]
                if a.empty:
                    return dict(**base, status="outside dates")
                a.groupby(level=0).median().sort_index().rename("shares").to_csv(fp)
            if not sp.exists():
                h = yf.Ticker(s).history(
                    start=START, end=STOP, interval="1d", auto_adjust=False, actions=True
                )
                if h.empty:
                    return dict(**base, status="missing split file")
                h.index = h.index.tz_localize(None)
                assert h.index.min() >= pd.Timestamp(START) and h.index.max() < pd.Timestamp(STOP)
                h.loc[h["Stock Splits"] > 0, "Stock Splits"].to_csv(sp)
            a = pd.read_csv(fp, index_col=0, parse_dates=True).iloc[:, 0]
            assert a.index.max() < pd.Timestamp(STOP)
            return dict(
                symbol=s,
                observations=len(a),
                status="ok",
                first=a.index[0].date(),
                last=a.index[-1].date(),
                shares_sha256=digest(fp),
                splits_sha256=digest(sp),
            )
        except AssertionError:
            raise
        except Exception as e:
            return dict(**base, status=type(e).__name__)
        finally:
            time.sleep(0.25)

    with ThreadPoolExecutor(4) as pool:
        out = pd.DataFrame(pool.map(one, stocks.tolist()))
    out.to_csv(D / "size_coverage.csv", index=False)
    print(out.status.value_counts().to_string())


if __name__ == "__main__":
    sizes()
