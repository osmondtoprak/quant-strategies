"""Membership controls. References contain dates and identities only, never market results."""

import numpy as np
import pandas as pd
from inputs import D, L, STOP, ASOF


def inputs():
    return (
        pd.read_csv(D / "roster.csv", index_col=0, parse_dates=["entry"]),
        pd.read_csv(D / "events.csv", parse_dates=["date"]),
        pd.concat(
            [
                pd.read_csv(D / (batch + "_coverage.csv"), parse_dates=["first", "last"])
                for batch in ("repo", "sp", "removed", "alias")
            ],
            ignore_index=True,
        ).set_index("symbol"),
    )


def history():
    cur, events, meta = inputs()
    assert meta.index.is_unique and cur.index.is_unique
    aliases = pd.read_csv(D / "identity.csv").set_index("former").quote.to_dict()
    origin = "2013-01-01"
    reentry = {"AMD", "TER", "JBL", "FSLR", "EQT", "PCG", "ILMN"}
    # Distinct predecessors, share classes and recycled IDs. Do not splice these onto later prices.
    exclude = {
        "AA",
        "DD",
        "DOW",
        "DELL",
        "SNDK",
        "Q",
        "ADT",
        "BEAM",
        "BTU",
        "EMC",
        "INFO",
        "NE",
        "S",
        "SE",
        "STI",
        "TE",
        "WLTW",
        "ARNC",
        "DWDP",
    }
    additions = {"UAA": "UA", "UA": "UA-C", "CPRI": "KORS", "DAY": "CDAY"}
    rows = []
    for ev in events.dropna(subset=["removal"]).itertuples():
        s = ev.removal
        quote = aliases.get(s, s)
        a = events[(events.addition == additions.get(s, s)) & (events.date < ev.date)]
        since = a.date.max() if len(a) else pd.Timestamp(origin)
        status = "recovered"
        if s in exclude:
            status = "ambiguous, successor or changed identity"
        elif quote not in meta.index or not meta.loc[quote, "bars"]:
            status = "missing quotes"
        elif meta.loc[quote, "instrumentType"] != "EQUITY" or meta.loc[quote, "currency"] != "USD":
            status = "wrong security type"
        elif meta.loc[quote, "first"] >= ev.date:
            status = "no overlap with membership"
        elif since >= pd.Timestamp(STOP):
            status = "outside development"
        elif s in reentry or quote in cur.index:
            status = "earlier spell"
        rows.append(
            dict(
                former=s,
                quote=quote,
                entry=since.date(),
                exit=ev.date.date(),
                entry_inferred=not len(a),
                status=status,
            )
        )
    resolved = pd.DataFrame(rows)
    resolved.to_csv(D / "former_spells.csv", index=False)
    # A reproducible alternative to guessing the historical repo list. Reverse the specific
    # replacement attached to the seat of each present-day repo stock in the change log.
    current = cur.index[cur.repo]
    slots = []
    for ticker in current:
        dt = cur.at[ticker, "entry"]
        assert not (pd.Timestamp(origin) <= dt < pd.Timestamp(STOP)) or ticker in [
            "META",
            "AVGO",
            "TSLA",
            "AMD",
        ]
        lookup = "FB" if ticker == "META" else ticker
        history = events[(events.addition == lookup) & (events.date == dt)]
        if dt >= pd.Timestamp(origin):
            assert len(history) == 1 and pd.notna(history.removal.iloc[0])
            prev = history.removal.iloc[0]
            # TER left in 2013, URBN in 2017 and AIV in 2020. The predecessor of
            # AVGO is unavailable. No earlier replacement of these predecessors is in-window.
            assert not ((events.addition == prev) & (events.date < dt)).any()
            slots.append(
                dict(
                    slot=ticker,
                    since=dt.date(),
                    predecessor=prev,
                    available=bool(meta.at[prev, "bars"] > 0),
                )
            )
    pd.DataFrame(slots).to_csv(D / "repo_slots.csv", index=False)
    print(resolved.status.value_counts().to_string())
    print("Dated repo seats", slots)


def masks(formation, symbols):
    cur, events, meta = inputs()
    history = pd.read_csv(D / "former_spells.csv", parse_dates=["entry", "exit"])
    history = history[history.status.isin(["recovered", "earlier spell"])]

    def blank():
        return pd.DataFrame(False, index=formation, columns=symbols)

    sp = blank()
    sp.loc[:, cur.index.intersection(symbols)] = True
    repo = blank()
    repo.loc[:, cur.index[cur.repo]] = True
    admitted = blank()
    for s in cur.index.intersection(symbols):
        admitted[s] = formation >= cur.at[s, "entry"]
    spells = admitted.copy()
    recovered = admitted.copy()
    for row in history.itertuples():
        if row.quote not in symbols:
            continue
        active = (formation >= row.entry) & (formation < row.exit)
        recovered.loc[active, row.quote] = True
        if row.quote in cur.index:
            spells.loc[active, row.quote] = True
    seat = repo & admitted
    for row in pd.read_csv(D / "repo_slots.csv", parse_dates=["since"]).itertuples():
        if row.available:
            assert row.predecessor in symbols
            seat.loc[formation < row.since, row.predecessor] = True
    assert (seat.sum(axis=1) <= 65).all()
    # Each comparison holds price, date, exposures, execution and fee rules constant.
    return {
        "repo65": {
            "base": repo,
            "admission": repo & admitted,
            "spells": repo & spells,
            "history": seat,
        },
        "sp500": {"base": sp, "admission": admitted, "spells": spells, "history": recovered},
    }


if __name__ == "__main__":
    history()
