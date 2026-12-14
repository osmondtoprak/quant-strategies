"""Only use archived daily panels explicitly sourced from yfinance and published before the lock."""

import json, requests, time, zipfile
from urllib.parse import quote
from inputs import D, L, STOP, digest, pd

BASE = "https://www.kaggle.com/api/v1/datasets/"
ARC = L / "archive"
DATA = {
    2020: ("jacksoncrow/stock-market-dataset", 2),
    2021: ("sheepb/stock-market-dataset-20002021", 1),
    2023: ("alexanderkuznetsovow/s-and-p-500-companies-price-dynamics", 8),
}


def metadata(yr):
    ref, ver = DATA[yr]
    original = L / (ref.replace("/", "--") + ".json")
    if not original.exists():
        r = requests.get(BASE + "view/" + ref, timeout=20)
        r.raise_for_status()
        original.write_text(json.dumps(r.json()))
    j = json.loads(original.read_text())
    assert int(j["currentVersionNumber"]) == ver and j["lastUpdated"][:10] < STOP
    assert "yfinance" in j["description"].lower()
    return dict(
        year=yr,
        ref=ref,
        version=ver,
        updated=j["lastUpdated"][:10],
        license=j["licenseName"],
        url="https://www.kaggle.com/datasets/" + ref + "/versions/" + str(ver),
    )


def download(yr, name, target):
    if target.exists():
        return
    record = metadata(yr)
    url = BASE + "download/" + record["ref"] + ("/" + quote(name, safe="") if name else "")
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_suffix(".partial")
    for retry in range(3):
        try:
            with requests.get(
                url, params={"datasetVersionNumber": record["version"]}, stream=True, timeout=(12, 75)
            ) as r:
                r.raise_for_status()
                assert "text/html" not in r.headers.get("Content-Type", "")
                with temp.open("wb") as f:
                    for buf in r.iter_content(1024 * 512):
                        f.write(buf)
                        if f.tell() > 650_000_000:
                            raise ValueError("unexpected size")
            if name and zipfile.is_zipfile(temp):
                with zipfile.ZipFile(temp) as z:
                    assert len(z.namelist()) == 1 and z.infolist()[0].file_size < 25_000_000
                    target.write_bytes(z.read(z.namelist()[0]))
            else:
                if not name:
                    assert zipfile.is_zipfile(temp)
                temp.rename(target)
            return
        except (requests.RequestException, AssertionError) as exc:
            if retry == 2:
                raise RuntimeError(f"{yr} {name} unavailable ({type(exc).__name__})") from None
            time.sleep(1 + retry)


def setup():
    rows = [metadata(k) for k in DATA]
    pd.DataFrame(rows).to_csv(D / "archive_sources.csv", index=False)
    for y, n, t in [
        (2020, "symbols_valid_meta.csv", "2020_symbols.csv"),
        (2023, "clean_sp500_stock_2018_2023.csv", "2023.csv"),
        (2021, "symbol_company.csv", "2021_symbols.csv"),
        (2021, "", "2021.zip"),
    ]:
        try:
            download(y, n, ARC / t)
            print(t, (ARC / t).stat().st_size, digest(ARC / t), flush=True)
        except Exception as e:
            print(str(e)[:145], flush=True)


if __name__ == "__main__":
    setup()
