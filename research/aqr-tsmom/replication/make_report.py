from pathlib import Path
import pandas as pd
D=Path(__file__).parent
a=pd.read_csv(D/'requested.csv')
year=pd.read_csv(D/'calendar_years.csv')
errs=pd.read_csv(D/'validation.csv')
counts=pd.read_csv(D/'interaction_counts.csv')
def case(sample='matched',sizing='desk'):
    return a[(a['sample']==sample)&(a.sizing==sizing)].set_index('original_test')
desk,raw,common,funded=case(),case(sizing='factor'),case('common'),case('funded')
r=desk.loc['12/40']
c=common.loc['12/40']
failed=desk[~desk.positive]
assert len(failed)==5 and set(failed.index)==set(raw.index[~raw.positive])
assert desk.loc[['9/40','12/20','12/60','9/20'],'sharpe'].min()>=.5*r.sharpe
verdict=(f'AQR-TSMOM | DIES | SHARPE ALL / LOCKED N/A / N/A (pre-lock {r.sharpe:.2f}) | '
         f'MAX DD {r.dd:.2%} | T-STAT {r.t:.2f} | {len(failed)} short-window losses | NEXT TEST independent ETF universe')
(D/'verdict.txt').write_text(verdict+'\n')
lines=['# Time series momentum · replication of Run 1','',verdict,'',
       f'The annual trend earned {r.cagr:.2%} annualized above cash after costs, but all one-month settings and two three-month settings lost money. '
       f'With all funds eligible from {c.start}, Sharpe fell from {r.sharpe:.2f} to {c.sharpe:.2f} and the monthly t-statistic fell to {c.t:.2f}. '
       'The failures kept the last two years sealed, so current profitability is unknown.','',
       f'**{r.start} through {r.end}.** The replay reconciled {errs["values"].sum():,} target weights, daily returns, daily costs and monthly attack returns to a maximum absolute discrepancy of {errs.max_error.max():.2e}. '
       'The prior results were known. No parameter was optimized. The archived run also reproduced without a tracked change.','',
       '[Protocol](protocol.md) · [Source audit](../AUDIT.md) · [Each upstream line](line_audit.csv) · [Monthly comparison checks](validation.csv) · [Results](requested.csv)','',
       '## Performance after 10 bp per side','',
       'Base rows use calendar CAGR. Year rows show compounded calendar returns and drawdowns with the peak reset at the start of the year. Volatility and Sharpe use 252 sessions. The t-statistic uses complete monthly observations only.','',
       '| Portfolio | Period | Net return | Volatility | Sharpe | Max DD | Monthly t |',
       '|---|---|---:|---:|---:|---:|---:|']
for kind,frame in [('desk',desk),('factor',raw)]:
    for label,q in [('Pre-lock',frame.loc['12/40']),*[(str(q.year),q) for q in year[(year['sample']=='matched')&(year.sizing==kind)].itertuples()]]:
        val=q.cagr if label=='Pre-lock' else q.net
        lines.append(f'| {kind} | {label} | {val:.2%} | {q.vol:.2%} | {q.sharpe:.3f} | {q.dd:.2%} | {q.t:.2f} |')
lines+=['','## Requested comparisons','',
        'Grid rows give months / per-asset risk in percent. The desk caps gross at one when setting targets. Factor estimates use uncapped mathematical sizing. The funded case independently marks the ETFs at their adjusted returns, accrues cash including financing, subtracts trading costs and reports excess returns. The common case starts flat when every asset has a 12-month history.','',
        '| Setting | Desk CAGR | Desk Sharpe | Factor CAGR | Funded CAGR | Common CAGR | Desk screen |',
        '|---|---:|---:|---:|---:|---:|---|']
for k,v in desk.iterrows():
    lines.append(f'| {k} | {v.cagr:.3%} | {v.sharpe:.3f} | {raw.loc[k,"cagr"]:.3%} | {funded.loc[k,"cagr"]:.3%} | {common.loc[k,"cagr"]:.3%} | {"Pass" if v.positive else "Fail"} |')
lines+=['',f'The four specified neighbors retained at least half of the base Sharpe. Annualized trading charges, measured as mean daily cost times 252, rose from {r.annual_charges:.2%} at 12/40 to {desk.loc["1/40","annual_charges"]:.2%} at 1/40. A slightly positive arithmetic Sharpe can accompany a compound loss.', '',
        f'Excluding equities reduced CAGR to {desk.loc["no equities","cagr"]:.2%} over the baseline calendar, including years without any eligible non-equity. Over the common period the comparable figures were {c.cagr:.2%} with equities and {common.loc["no equities","cagr"]:.2%} without. Moving the date also changes market conditions, so the difference cannot be assigned solely to breadth.','',
        '## Combined attacks','',
        'The [interaction grid](all_cases.csv) crosses every lookback, risk target, class omission, fee and delay. The original single-change gate alone determines the verdict. The additional cases overlap and are not independent evidence.','',
        '| Sample | Sizing | Positive | Nonpositive | Total |','|---|---|---:|---:|---:|']
for q in counts.itertuples():
    if q.sample!='same_close':lines.append(f'| {q.sample} | {q.sizing} | {q.positive} | {q.lost} | {q.cases} |')
lines+=['','## Reading the source','',
        'See the [published paper](https://fairmodel.econ.yale.edu/ec439/mosk.pdf) and [audit](../AUDIT.md). Run source_map.py on the local PDF to preserve the original typeset sentences and equations with these labeled bookmarks. The original PDF and annotated copy stay local. No paper sentence specifies the desk limits, ETF proxies, execution delay or fees.','',
        '| Bookmarks | Page | Decision |','|---|---|---|',
        '| A, B | 230–231 | Universe, daily excess returns, compounding |',
        '| C, D | 233 | Exponential variance, decay, annualization, observation timing |',
        '| E, F, G | 233–234 | Sign, inverse volatility, formation and return timing |',
        '| H, I | 236 | Published sample, lookback and holding period |',
        '| J, K, L | 236 | Annual risk target, single-instrument and diversified returns |','',
        'From repository root after setting up the [original inputs](../AUDIT.md), run the following. A changed input hash requires a separate data-vintage analysis.','',
        '```sh','r=research/aqr-tsmom/replication','python -B "$r/source_map.py"','python -B "$r/line_check.py"','python -B "$r/replay.py"','python -B "$r/make_report.py"','```','',
        'The script verifies the original hashes and never requests data. The ETF histories are fixed survivors and the US Treasury yield approximates cash. Tradable ETFs differ from the paper’s futures, including roll, currency and borrowing effects. No additional borrow charges or taxes are modeled.']
(D/'README.md').write_text('\n'.join(lines)+'\n')
