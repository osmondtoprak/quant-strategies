"""BTZ publication audit, then January 1990 to December 2007 reproduction."""

import re, json
from sources import D, L, load, cash_log, digest, pd, np
from econometrics import paper_fit


def publication():
    import pymupdf

    path = L / 'btz.pdf'
    assert digest(path) == '5cffb9673d343cf720551e3906e0df137a67bf33f8db40633898ac132dc27298'
    with pymupdf.open(path) as doc:
        pages = [page.get_text().replace('−', '-') for page in doc]
    assert len(pages) == 30 and '(17)' in pages[8] and '(22)' in pages[12]
    assert 'January 1990 to December 2007' in pages[17]
    v = pages[17].splitlines()

    def numbers(k):
        return [float(s.strip('()')) for s in v[k : k + 8]]

    assert v[12] == 'Constant' and 'IVt' in v[29] and v[46] == 'Adj. R2 (%)'
    tab = pd.DataFrame(
        dict(
            months=list(map(int, numbers(4))),
            paper_intercept=numbers(13),
            paper_slope=numbers(30),
            paper_hodrick_t=numbers(38),
            paper_adj_r2_pct=numbers(47),
        )
    )
    sample = pages[15].split('Mean\n')[1].splitlines()
    check = re.search(
        r'of ([\d.]+) and increases the R2 to ([\d.]+)%', pages[24].split('Similarly, replacing')[-1]
    )
    ref = dict(
        pdf_sha256=digest(path),
        paper_url='https://public.econ.duke.edu/~get/wpapers/btz.pdf',
        doi='10.1093/rfs/hhp008',
        daily_variant_t=float(check[1]),
        daily_variant_r2_pct=float(check[2]),
        table1=dict(zip(['excess', 'premium', 'iv', 'rv'], map(float, sample[:4]))),
    )
    (D / 'publication.json').write_text(json.dumps(ref, indent=2) + '\n')
    return tab, ref


def monthly():
    data = load('paper')
    idx = data['GSPC']
    vix = data['VIX']
    assert idx.loc['1990':].index.equals(vix.index)
    cash = cash_log(idx.index, data['DTB3']).loc['1990':]
    r = np.log(idx).diff().loc['1990':]
    assert r.notna().all() and cash.notna().all()
    iv = vix.resample('ME').last() ** 2 / 12
    rv = (100 * r).pow(2).resample('ME').sum()
    y = 1200 * (r - cash).resample('ME').sum()
    frame = pd.DataFrame(dict(excess=y, premium=iv - rv, iv=iv, rv=rv))
    assert len(frame) == 216 and frame.notna().all().all()
    assert frame.index[0] == pd.Timestamp('1990-01-31') and frame.index[-1] == pd.Timestamp(
        '2007-12-31'
    )
    return frame


def main():
    tab, ref = publication()
    x = monthly()
    x.to_csv(D / 'paper_months.csv', index_label='month_end')
    means = pd.DataFrame({'published': ref['table1'], 'daily_proxy': x.mean()})
    means.to_csv(D / 'paper_means.csv', index_label='measure')
    results = pd.concat(
        [tab, pd.DataFrame([paper_fit(x.premium, x.excess, h) for h in tab.months])], axis=1
    )
    results.to_csv(D / 'paper_regressions.csv', index=False)
    print(ref)
    print(means)
    print(results.round(5).to_string(index=False))


if __name__ == '__main__':
    main()
