"""Run the two prespecified development studies in order. Cannot read terminal observations."""

import json
import numpy as np
import pandas as pd
from inputs import D, L, STOP, digest
from formation import plan, CASES, NEAR, ATTACKS
from ledger import run, months, metrics


def gz(df, name):
    df.to_csv(
        D / (name + ".csv.gz"),
        index=False,
        compression={"method": "gzip", "mtime": 0, "compresslevel": 5},
    )


def study():
    panel = pd.read_pickle(L / "panel.pkl")
    assert panel["returns"].index[-1] < pd.Timestamp(STOP)
    assert (panel["formation"] < pd.Timestamp(STOP)).all()
    raw = {key: pd.read_pickle(L / f"beta_{key}.pkl") for key in ["base", "half", "double"]}
    assert all(x.index.max() < pd.Timestamp(STOP) for x in raw.values())
    summaries = []
    records = []
    deferred = []
    removals = []
    for u in ("repo65", "sp500"):
        daily_data = []
        for case in CASES:
            cur = raw.get(case, raw["base"])
            w, b, t, excluded, shrink = plan(panel, u, case, cur)
            removals += excluded
            bps = 20 if case == "doubleCost" else 10
            daily, attr, late = run(panel, w, b, cur, shrink, bps, case == "spyHedge", case == "base")
            month = months(daily, t, attr)
            m = metrics(daily, month)
            summaries.append(dict(universe=u, case=case, bps=bps, **m))
            records.append(month.assign(universe=u, case=case, bps=bps).reset_index())
            if len(late):
                deferred.append(late.assign(universe=u, case=case))
            daily_data.append(daily.assign(case=case).reset_index())
            if case == "base":
                daily.to_csv(D / f"{u}_daily.csv")
                month.to_csv(D / f"{u}_monthly.csv")
                attr.to_csv(D / f"{u}_attribution.csv")
                # Use all eligible names, including the neutral median, in the rank audit.
                rows = []
                for date in w.index:
                    v = b.loc[date].dropna()
                    wt = w.loc[date, v.index]
                    rows.append(
                        pd.DataFrame(
                            dict(
                                formation=date.date(),
                                symbol=v.index,
                                raw=cur.loc[date, v.index].values,
                                shrunk=v.values,
                                rank=v.rank().values,
                                weight=wt.values,
                                exposure=wt.values * v.values,
                            )
                        )
                    )
                gz(pd.concat(rows, ignore_index=True), u + "_targets")
            if case in [
                "base",
                "history",
                "spells",
                "admission",
                "capSample",
                "dropCap5",
                "sectorBeta",
                "sectorDollar",
            ]:
                w.to_pickle(L / f"{u}_{case}_w.pkl")
            print(
                f"{u} {case} CAGR={m['cagr']:.4%} Sharpe={m['sharpe']:.4f} breaches={m['realized_fails']}/{m['months']} worst={m['worst']}",
                flush=True,
            )
        gz(pd.concat(daily_data, ignore_index=True), u + "_all_daily")
    all_stats = pd.DataFrame(summaries)
    all_stats.to_csv(D / "summary.csv", index=False)
    all_months = pd.concat(records, ignore_index=True)
    all_months.to_csv(D / "monthly.csv", index=False)
    pd.DataFrame(removals).to_csv(D / "removed_positions.csv", index=False)
    pd.concat(deferred, ignore_index=True).to_csv(D / "deferred.csv", index=False)
    gate(all_stats)


def gate(a):
    tests = []
    for u, data in a.groupby("universe", sort=False):
        base = data.loc[data["case"] == "base"].iloc[0]
        for case in ("base",) + ATTACKS:
            r = data[data.case == case].iloc[0]
            x = dict(
                universe=u,
                case=case,
                net_positive=bool(r.net > 0),
                target_in_band=bool(r.max_target <= 0.1),
                fill_in_band=bool(r.max_fill <= 0.1),
                drift_in_band=bool(r.max_drift <= 0.1),
                updated_in_band=bool(r.max_updated <= 0.1),
                realized_in_band=bool(r.max_realized <= 0.1),
                t_above_2=bool(r.t > 2) if case == "base" else None,
                half_sharpe=bool(r.sharpe >= base.sharpe / 2) if case in NEAR else None,
            )
            x["passed"] = all(
                v for k, v in x.items() if k not in ("universe", "case") and v is not None
            )
            tests.append(x)
    tab = pd.DataFrame(tests)
    tab.to_csv(D / "gate.csv", index=False)
    go = bool(tab.passed.all())
    proof = dict(
        last_input=a.end.max().isoformat(),
        locked_data_accessed=False,
        permitted=go,
        tests=len(tab),
        failed=int((~tab.passed).sum()),
        protocol_sha256=digest(D / "protocol.md"),
        monthly_sha256=digest(D / "monthly.csv"),
        summary_sha256=digest(D / "summary.csv"),
    )
    (D / "holdout.json").write_text(json.dumps(proof, indent=2) + "\n")
    print("Permission to request a terminal sample", go)


if __name__ == "__main__":
    study()
