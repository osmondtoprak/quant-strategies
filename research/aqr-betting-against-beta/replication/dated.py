"""Separate diagnostic using January snapshots, intra-year changes and frozen daily price vintages."""

from hashlib import sha1
import sys
import requests
import yaml
import numpy as np
import pandas as pd
from inputs import D, L, START, STOP, digest
from archives import ARC
from archived_bars import CHECKS
from panel import slopes, WINDOWS
from formation import plan
from ledger import run, months, metrics

ENDS = ("2020-03-31", "2021-07-30", "2024-12-11")
# Sensitivity check only. Current issuer histories are imperfect proxies for continuity.
# Split classes .B and -B refer to the same class. Do not backfill pre-merger AGN with Actavis.
MAPPING = dict(
    ABC="COR",
    ANTM="ELV",
    BBT="TFC",
    BK="BNY",
    BLL="BALL",
    FB="META",
    FI="FISV",
    HRS="LHX",
    UTX="RTX",
    TMK="GL",
    HCP="DOC",
    PEAK="DOC",
    FLT="CPAY",
    RE="EG",
    LB="BBWI",
    JEC="J",
    NLOK="GEN",
    SYMC="GEN",
    PKI="RVTY",
    WLTW="WTW",
    WYND="TNL",
    WYN="TNL",
    GPS="GAP",
    FBHS="FBIN",
    HFC="DINO",
    FRC="FRCB",
    CTL="LUMN",
    EQR="VMRK",
    MYL="VTRS",
    KORS="CPRI",
    BHGE="BKR",
    MMC="MRSH",
    ADS="BFH",
    FII="FHI",
    JDSU="VIAV",
    SAI="LDOS",
)
STRICT_ENTRY = {"DD", "DOW", "SNDK", "DELL", "Q", "BKR"}
PRE_REORG = {"CHK", "NE"}


def read_list(year, ref, download=False):
    file = L / "reference" / f"{year}.yaml"
    if download and not file.exists():
        url = ref.url.replace("github.com", "raw.githubusercontent.com").replace("/blob/", "/")
        r = requests.get(url, timeout=20)
        r.raise_for_status()
        file.parent.mkdir(exist_ok=True, parents=True)
        file.write_bytes(r.content)
    data = file.read_bytes()
    h = sha1(b"blob " + str(len(data)).encode() + b"\x00" + data).hexdigest()
    assert h == ref.sha, (year, h)
    config = yaml.safe_load(data)
    assert int(config["year"]) == year
    return config


def lists(dates, download=False):
    records = {}
    ref = pd.read_csv(D / "reference.csv", index_col="year")
    logs = []
    for year in dates.year.unique():
        config = read_list(year, ref.loc[year], download)
        initial = config["tickers_on_Jan_1"]
        changes = sorted((pd.Timestamp(k), v) for k, v in config["changes"].items())
        for dt in dates[dates.year == year]:
            listed = set(initial)
            for when, action in changes:
                if when > dt:
                    break
                listed.difference_update(action.get("difference") or [])
                listed.update(action.get("union") or [])
            members = {s.replace(".", "-") for s in listed}
            assert len(members) == len(listed) and 470 <= len(members) <= 520
            records[dt] = members
            logs.append(
                dict(
                    signal=dt.date(),
                    listed=len(members),
                    jan_list=len(initial),
                    unique_jan=len(set(initial)),
                    updates=sum(when <= dt for when, _ in changes),
                )
            )
    pd.DataFrame(logs).to_csv(D / "reference_counts.csv", index=False)
    return records


def translated(records, current, alias):
    mapped = {}
    events = []
    for dt, listed in records.items():
        resolved = {}
        for symbol in sorted(listed):
            ticker = MAPPING.get(symbol, symbol) if alias else symbol
            why = "as listed" if symbol == ticker else "alias proxy"
            if (
                (ticker in STRICT_ENTRY and dt < current.at[ticker, "entry"])
                or (symbol == "AGN" and dt < pd.Timestamp("2015-03-17"))
                or (symbol == "FI" and dt < pd.Timestamp("2023-06-01"))
            ):
                why = "exclude identity break"
                ticker = None
            if ticker is not None and ticker in resolved:
                why = "duplicate quote"
                ticker = None
            if ticker is not None:
                resolved[ticker] = symbol
            if why != "as listed":
                events.append((symbol, ticker, why, dt))
        mapped[dt] = set(resolved)
    if alias:
        data = pd.DataFrame(events, columns=["listed", "quote", "action", "signal"])
        data.groupby(["listed", "quote", "action"], dropna=False).signal.agg(
            ["min", "max", "count"]
        ).to_csv(D / "reference_aliases.csv")
    return mapped


def snapshots(f):
    cal = f["returns"].index
    records = []
    overlaps = []
    panel = {}
    for year in (2020, 2021):
        meta = pd.read_csv(ARC / f"{year}_symbols.csv").set_index("Symbol")
        for file in sorted((ARC / f"y{year}").glob("*.csv")):
            name = file.stem
            raw = pd.read_csv(file, index_col=0, parse_dates=True)[["Adj Close", "Volume"]]
            assert raw.index.is_unique and raw.index.is_monotonic_increasing
            assert (
                raw.index.max()
                <= pd.Timestamp(
                    pd.read_csv(D / "archive_sources.csv", index_col="year").loc[year, "updated"]
                )
                < pd.Timestamp(STOP)
            )
            x = raw.loc[START:].apply(pd.to_numeric, errors="coerce").dropna()
            a, z = x.index.min(), x.index.max()
            assert x.index.equals(cal[(cal >= a) & (cal <= z)]), name
            assert (x["Adj Close"] > 0).all() and (x.Volume >= 0).all()
            r = x["Adj Close"].pct_change(fill_method=None)
            check = name in CHECKS
            ok = not check and not (year == 2021 and name in PRE_REORG)
            issuer = meta.loc[name, "Security Name" if year == 2020 else "Company Name"]
            records.append(
                dict(
                    year=year,
                    symbol=name,
                    company=issuer,
                    first=a.date(),
                    last=z.date(),
                    rows=len(x),
                    zero_volume=x.Volume.eq(0).sum(),
                    control=check,
                    permitted=ok,
                    sha256=digest(file),
                )
            )
            if check:
                cur = f["returns"][name].loc[a:z]
                err = (cur - r).abs().dropna()
                corr = cur.corr(r)
                assert len(err) > 750 and corr > 0.99
                overlaps.append(
                    dict(
                        year=year,
                        symbol=name,
                        n=len(err),
                        correlation=corr,
                        median_bp=err.median() * 10000,
                        p99_bp=err.quantile(0.99) * 10000,
                        max_bp=err.max() * 10000,
                    )
                )
            if ok:
                assert name not in f["returns"]
                panel[(year, name)] = (r, x.Volume.gt(0))
    assert len(overlaps) == 2 * len(CHECKS)
    pd.DataFrame(records).to_csv(D / "archive_inventory.csv", index=False)
    pd.DataFrame(overlaps).to_csv(D / "archive_check.csv", index=False)
    z = pd.read_csv(ARC / "2023.csv", usecols=["Company", "Year", "Month", "Day"])
    counts = z.groupby(["Company", "Year", "Month"]).size()
    assert counts.max() == 1
    pd.DataFrame(
        [
            dict(
                file="2023.csv",
                sha256=digest(ARC / "2023.csv"),
                rows=len(z),
                companies=z.Company.nunique(),
                max_rows_per_name_month=counts.max(),
                used=False,
            )
        ]
    ).to_csv(D / "archive_rejected.csv", index=False)
    return panel


def select(f, records, archive, end):
    dates = f["formation"][f["fills"] <= end]
    fills = f["fills"][: len(dates)]
    assert end in f["returns"].index and fills[-1] < end
    chosen = {}
    details = []
    for s in sorted({n for k, n in archive}):
        loc = [i for i, t in enumerate(dates) if s in records[t]]
        rec = dict(
            end=end.date(),
            symbol=s,
            member_months=len(loc),
            vintage=None,
            need_through=None,
            start_signal=None,
            last_signal=None,
            status="no listed month",
        )
        if loc:
            q = min(loc)
            terminal = fills[max(loc) + 1] if max(loc) + 1 < len(dates) else end
            rec.update(
                need_through=terminal.date(),
                start_signal=dates[q].date(),
                last_signal=dates[max(loc)].date(),
            )
            rec["status"] = "missing through last exit"
            for year in (2020, 2021) if end.year == 2020 else (2021, 2020):
                if (year, s) not in archive:
                    continue
                ret, trade = archive[year, s]
                if trade.index[-1] < terminal or trade.index[0] > terminal:
                    continue
                if not trade.at[terminal]:
                    rec["status"] = "no volume on final exit"
                    continue
                if ret.index[0] > dates[max(loc)]:
                    rec["status"] = "listed before first observation"
                    continue
                chosen[s] = year
                rec.update(vintage=year, status="retained")
                break
        details.append(rec)
    return chosen, pd.DataFrame(details)


def sample(f, raw, archive, chosen, end):
    z = {k: f[k].loc[:end].copy() for k in ("returns", "rf", "market", "live")}
    z.update(
        formation=f["formation"][f["fills"] <= end],
        fills=f["fills"][f["fills"] <= end],
        labels=f["labels"],
        cap=f["cap"],
    )
    ret = pd.DataFrame({s: archive[y, s][0] for s, y in chosen.items()}, index=z["returns"].index)
    live = pd.DataFrame({s: archive[y, s][1] for s, y in chosen.items()}, index=ret.index).eq(True)
    valid = live & live.shift(fill_value=False)
    stock = np.log1p(ret.sub(z["rf"], axis=0)).where(valid)
    spy = np.log1p(z["market"] - z["rf"])
    extra = slopes(stock, spy, WINDOWS["base"]).loc["2013":]
    z["returns"] = pd.concat([z["returns"], ret], axis=1)
    z["live"] = pd.concat([z["live"], live], axis=1)
    beta = pd.concat([raw.loc[:end], extra], axis=1)
    assert beta.columns.equals(z["returns"].columns) and beta.columns.is_unique
    return z, beta


def dated_mask(z, records):
    names = z["returns"].columns
    return pd.DataFrame(
        [names.isin(records[d]) for d in z["formation"]], index=z["formation"], columns=names
    )


def compare(f, raw, records, direct, archive, current, end):
    chosen, detail = select(f, records, archive, end)
    z, beta = sample(f, raw, archive, chosen, end)
    dates = z["formation"]
    names = beta.columns
    cur = names.isin(current.index)
    orig = names.isin(f["returns"].columns)
    dated = dated_mask(z, records)
    plain = dated_mask(z, direct)

    def fixed(u, case):
        return f["membership"][u][case].reindex(index=dates, columns=names, fill_value=False)

    controls = {
        "repo65": {"base": fixed("repo65", "base"), "seats": fixed("repo65", "history")},
        "sp500": {
            "base": fixed("sp500", "base"),
            "datedCurrent": dated & cur,
            "datedAvailable": dated & orig,
            "datedArchives": dated,
            "directOnly": plain,
        },
    }
    metrics_out = []
    monthly = []
    coverage = []
    used = []
    base_saved = pd.read_csv(D / "monthly.csv").set_index("month")
    for u, masks in controls.items():
        for case, mask in masks.items():
            z["membership"] = {u: {"base": mask}}
            w, b, targets, excluded, share = plan(z, u, "base", beta)
            d, _, blocked = run(z, w, b, beta, share)
            m = months(d, targets, None)
            scores = metrics(d, m)
            if case == "base" or case == "seats":
                prev = base_saved[
                    (base_saved.universe == u)
                    & (base_saved.case == ("history" if case == "seats" else case))
                ]
                common = m.index if end == pd.Timestamp(ENDS[-1]) else m.index[:-1]
                assert np.allclose(m.loc[common, "net"], prev.loc[common, "net"], rtol=0, atol=2e-13)
            holding = w.ne(0)
            added = w[list(chosen)].ne(0)
            assert not (holding & ~mask).any().any()
            assert not set(blocked.symbol) & set(chosen)
            info = dict(universe=u, case=case, endpoint=end.date())
            metrics_out.append(
                dict(
                    **info,
                    **scores,
                    weighted_names=holding.any().sum(),
                    archived_names=added.any().sum(),
                    archived_positions=added.to_numpy().sum(),
                )
            )
            for s in added.columns[added.any()]:
                use = added.index[added[s]]
                used.append(
                    dict(
                        **info,
                        symbol=s,
                        vintage=chosen[s],
                        weighted_months=len(use),
                        first_signal=use[0].date(),
                        last_signal=use[-1].date(),
                    )
                )
            monthly.append(m.reset_index().assign(**info))
            available = mask & z["returns"].loc[dates].notna()
            eligible = b.notna()
            coverage.append(
                pd.DataFrame(
                    dict(
                        **info,
                        signal=dates,
                        matched=mask.sum(axis=1),
                        priced=available.sum(axis=1),
                        eligible=eligible.sum(axis=1),
                        weighted=holding.sum(axis=1),
                        added=added.sum(axis=1),
                    )
                )
            )
            print(
                u, end.date(), case, int(added.any().sum()), "new", round(scores["cagr"], 6), flush=True
            )
    return (
        pd.DataFrame(metrics_out),
        pd.concat(monthly),
        pd.concat(coverage),
        pd.DataFrame(used),
        detail,
    )


def main():
    f = pd.read_pickle(L / "panel.pkl")
    raw = pd.read_pickle(L / "beta_base.pkl")
    assert raw.index.max() == f["returns"].index.max() < pd.Timestamp(STOP)
    current = pd.read_csv(D / "roster.csv", index_col=0, parse_dates=["entry"])
    ref = lists(f["formation"], "fetch" in sys.argv)
    records = translated(ref, current, True)
    direct = translated(ref, current, False)
    archive = snapshots(f)
    outputs = [compare(f, raw, records, direct, archive, current, pd.Timestamp(end)) for end in ENDS]
    names = [
        "archive_comparison",
        "archive_monthly",
        "membership_coverage",
        "archive_used",
        "archive_decisions",
    ]
    for name, frames in zip(names, zip(*outputs)):
        out = pd.concat(frames, ignore_index=True)
        if name == "membership_coverage":
            counts = (
                pd.read_csv(D / "reference_counts.csv", parse_dates=["signal"])
                .set_index("signal")
                .listed
            )
            out["reference_size"] = np.where(
                out.universe == "sp500", out.signal.map(counts), int(current.repo.sum())
            )
            out["unpriced_or_excluded"] = out.reference_size - out.priced
            out.loc[
                (out.universe == "sp500") & (out.case == "base"),
                ["reference_size", "unpriced_or_excluded"],
            ] = np.nan
        out.to_csv(D / (name + ".csv"), index=False)


if __name__ == "__main__":
    main()
