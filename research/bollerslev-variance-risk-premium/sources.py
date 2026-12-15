"""Bounded daily inputs. Default fetch ends with the paper sample. There is no automatic holdout download."""

from pathlib import Path
from hashlib import sha256
import io
import subprocess
import pandas as pd
import numpy as np

D = Path(__file__).resolve().parent
L = D / 'local'
CUT = pd.Timestamp('2024-12-15')
END = pd.Timestamp('2026-12-15')
PAPER_END = pd.Timestamp('2008-01-01')
FRED = 'https://fred.stlouisfed.org/graph/fredgraph.csv'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def validate(s, lo, hi, name):
    assert len(s) and s.index.min() >= lo and s.index.max() < hi, name
    assert not s.index.tz and s.index.is_unique and s.index.is_monotonic_increasing
    assert (s.index.day_of_week < 5).all()
    assert np.isfinite(s).all() and (s.gt(0).all() or name == 'DTB3')
    return s.rename(name)


def get_input(folder, name, lo, hi):
    import yfinance as yf

    yf.set_tz_cache_location(str(L / 'yf_cache'))
    lo = pd.Timestamp(lo)
    assert lo < hi <= CUT
    path = folder / (name + '.csv')
    if not path.exists():
        if name == 'DTB3':
            url = f'{FRED}?id=DTB3&cosd={lo.date()}&coed={(hi-pd.Timedelta(days=1)).date()}'
            raw = subprocess.check_output(['curl', '-q', '-fsSL', '--max-time', '60', url])
            df = pd.read_csv(io.BytesIO(raw), index_col=0, parse_dates=True, na_values=['.'])
            s = df[name].dropna()
        else:
            symbol = '^' + name if name != 'SPY' else name
            data = yf.Ticker(symbol).history(
                start=str(lo.date()), end=str(hi.date()), auto_adjust=False, actions=False
            )
            data.index = data.index.tz_localize(None)
            s = data['Adj Close' if name == 'SPY' else 'Close']
        s = validate(s, lo, hi, name)
        s.index.name = 'date'
        s.to_csv(path)
    s = pd.read_csv(path, index_col=0, parse_dates=True)[name]
    return validate(s, lo, hi, name)


def acquire(stage):
    assert stage in ('paper', 'dev')
    folder = L / stage
    folder.mkdir(exist_ok=True, parents=True)
    fields = dict(GSPC='1989-12-01', VIX='1990-01-01', DTB3='1989-12-01')
    if stage == 'dev':
        fields = dict(
            SPY='1993-01-01',
            VIX='1993-01-01',
            DTB3='1992-12-01',
            VIX9D='2005-01-01',
            VIX3M='2005-01-01',
        )
    meta = []
    for name, lo in fields.items():
        hi = PAPER_END if stage == 'paper' else CUT
        s = get_input(folder, name, lo, hi)
        row = dict(
            name=name,
            source='FRED' if name == 'DTB3' else 'yfinance',
            field='discount percent' if name == 'DTB3' else ('Adj Close' if name == 'SPY' else 'Close'),
            start=lo,
            exclusive_end=str(hi.date()),
            first=str(s.index.min().date()),
            last=str(s.index.max().date()),
            n=len(s),
            sha256=digest(folder / (name + '.csv')),
        )
        meta.append(row)
        print(row, flush=True)
    pd.DataFrame(meta).to_csv(D / (stage + '_inputs.csv'), index=False)


def load(stage):
    result = {}
    for row in pd.read_csv(D / (stage + '_inputs.csv')).itertuples():
        p = L / stage / (row.name + '.csv')
        assert digest(p) == row.sha256
        s = pd.read_csv(p, index_col=0, parse_dates=True)[row.name]
        assert len(s) == row.n and pd.Timestamp(row.exclusive_end) <= CUT
        result[row.name] = validate(
            s, pd.Timestamp(row.start), pd.Timestamp(row.exclusive_end), row.name
        )
    return result


def cash_log(index, bills):
    # Use only quotes dated before the session at which accrual starts.
    lookup = pd.DataFrame({'stamp': bills.index, 'rate': bills.to_numpy()}, index=bills.index)
    aligned = lookup.reindex(index, method='ffill').shift(1)
    assert ((index.to_series() - aligned.stamp).dt.days.dropna() <= 7).all()
    assert (aligned.stamp.dropna() < index.to_series().loc[aligned.stamp.dropna().index]).all()
    discount = aligned.rate.shift(1) * 0.01
    return -np.log1p(-discount * 91 / 360) * index.to_series().diff().dt.days / 91


if __name__ == '__main__':
    acquire('paper')
