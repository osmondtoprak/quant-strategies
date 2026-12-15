"""Dividend sensitivity on the original period, then pre-lock SPY and curve coverage."""

from sources import acquire, get_input, load, cash_log, digest, np, pd, D, L, PAPER_END
from econometrics import paper_fit


def distribution_test():
    data = load('paper')
    tr = get_input(L / 'paper', 'SP500TR', '1989-12-01', PAPER_END)
    assert tr.index.equals(data['GSPC'].index)
    r = (np.log(tr).diff() - cash_log(tr.index, data['DTB3'])).loc['1990':]
    assert not r.isna().any()
    y = 1200 * r.resample('ME').sum()
    premium = pd.read_csv(D / 'paper_months.csv', index_col=0, parse_dates=True).premium
    assert premium.index.equals(y.index)
    a = pd.DataFrame(
        [
            dict(months=h, **paper_fit(premium, y, h))
            for h in pd.read_csv(D / 'paper_regressions.csv').months
        ]
    )
    a['avg_excess'] = y.mean()
    a['SP500TR_sha256'] = digest(L / 'paper/SP500TR.csv')
    a.to_csv(D / 'paper_total_return.csv', index=False)
    print(a.iloc[:2].to_string(index=False), flush=True)


if __name__ == '__main__':
    distribution_test()
    acquire('dev')
