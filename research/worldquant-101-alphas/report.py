"""Create the desk report from saved evidence only."""
from pathlib import Path
import json
import pandas as pd
import numpy as np
D=Path(__file__).resolve().parent
def csv(name):return pd.read_csv(D/(name+'.csv'))
def table(cols,rows):
    return '\n'.join(['| '+' | '.join(cols)+' |','|---|'+'---:|'*(len(cols)-1)]+
                     ['| '+' | '.join(str(i) for i in row)+' |' for row in rows])
names={'repo65':'Repo 65','sp500':'S&P 500'}
def make():
    plan=json.loads((D/'frozen.json').read_text())
    verdict=(D/'verdict.txt').read_text().strip()
    f=csv('terminal_metrics').set_index(['universe','bps','period'])
    a=csv('attacks').set_index(['universe','case'])
    c=csv('trading_costs').set_index(['universe','period'])
    z=csv('criteria')
    survivors=csv('survivors')
    p=plan['primary']
    lock=f.loc[(p,10,'locked')]
    full=f.loc[(p,10,'all')]
    first=c.loc[(p,'all')]
    small=f.loc[('repo65',10,'locked')]
    qualified=csv('selection')
    black=csv('correlations')
    dropped=black[(black.source=='direct')&black.above_07].iloc[0]
    formulas=csv('formula_audit')
    checks=csv('manual_checks')
    years=csv('repo65_annual').year.nunique()
    valves=csv('validation')
    terminal=csv('terminal_validation')
    assert not z.passed.any()
    main=[]
    def add(s):main.append(s)
    add('# WorldQuant 101 alphas · Run 4')
    add('**'+verdict+'**')
    add(f"""The frozen S&P 500 blend lost **{abs(lock.net):.2%}** during the locked period. The single surviving signal for the smaller universe lost **{abs(small.net):.2%}**. Both portfolios failed every [pass criterion](criteria.csv). The S&P 500 was the primary test specified before selection.""")
    add(f"""Over the full history the S&P book traded **{first.daily_turnover:.2%}** of pre-trade equity a day, including both buys and sells. Its mean daily charge was **{first.mean_charge_bps:.2f} bp** and its mean daily return after charges was **{first.mean_net_bps:.2f} bp**. The filter rewarded positive next-day rank correlation. A position established at the following close misses that first return, and even next-open fills produced losses. [Cost reconciliation](trading_costs.csv)""")
    add('![Locked returns and development rank IC each year](results.png)')
    add('## Final portfolios')
    add(f"""Screened from {full.start} through {a.loc[(p,'base'),'end']}, then evaluated once from {lock.start} through {lock.end} over {int(lock.sessions)} sessions. Both books use only signals whose formulas omit VWAP. Selections and weights were frozen in [6246f92](https://github.com/osmondtoprak/quant-strategies/commit/6246f92b4fe4e5d6512a529b79ef724f120168a2) before market data for the lock were requested. Each has equal dollars in the top and bottom deciles, half of equity per side.""")
    rows=[]
    for u in names:
        for period in ['all','locked']:
            r=f.loc[(u,10,period)]
            rows.append([names[u],period,f'{r.net:.2%}',f'{r.cagr:.2%}',f'{r.vol:.2%}',f'{r.sharpe:.2f}',f'{r.maxdd:.2%}',f'{r.t:.2f}',f'{r.turnover_day:.2%}'])
    add(table(['Book','Period','Compound net','CAGR','Volatility','Sharpe','Max DD','Monthly t','Turnover/day'],rows))
    add(f"""All returns include 5 bp in fees and 5 bp in slippage on every dollar traded, including entry and liquidation. Each locked series carries prior positions into its opening session and resets the wealth index for its drawdown. The t-statistic uses {int(full.months)} complete months for the full book and {int(lock.months)} for the locked slice. Partial months still contribute to all daily measures. [All cost cases](terminal_metrics.csv) · [Monthly ledger](monthly.csv) · [Pass criteria](criteria.csv)""")
    add('## Non-VWAP survivors')
    add(f"""A year counted if the mean next-day Spearman information coefficient (IC) exceeded 0.01 and the year contained at least 126 valid daily observations. The minimum was {int(np.ceil(.70*years))} of {years} years. Weights are proportional to the retained signals’ mean daily IC within each universe. The table shows development data only. IC at five and ten days uses cumulative returns. Positive days count only defined next-day ICs.""")
    add(table(['Book','Alpha','Years','IC 1d','IC 5d','IC 10d','Positive days','Turnover/day','Weight'],
             [[names[r.universe],r.id,f'{r.years_pass}/{years}',f'{r.ic:.5f}',f'{r.ic5:.5f}',f'{r.ic10:.5f}',f'{r.positive:.2%}',f'{r.turnover:.2%}',f'{r.weight:.3%}'] for r in survivors.itertuples()]))
    add(f"""The S&P screen dropped alpha {int(dropped.id)}. Its mean daily rank correlation with higher-IC alpha {int(dropped.better)} was {dropped.correlation:.4f}, exceeding the 0.70 ceiling. [All decisions](selection.csv) · [Pair comparisons](correlations.csv) · [Final coefficients](weights.json) · [Survivors](survivors.csv)""")
    add('## Development tests after costs')
    attacknames={'base':'Next close','doubled':'Double costs','next_open':'Next open','same_close':'Same close, diagnostic',
        'tail_8':'8% tails','tail_9':'9% tails','tail_11':'11% tails','tail_12':'12% tails',
        'proxy_OHLC4':'Proxy only, OHLC4','proxy_HLC3':'Proxy only, typical price'}
    data=[]
    for case,label in attacknames.items():
        row=[label]
        for u in names:
            r=a.loc[(u,case)]
            row.extend([f'{r.cagr:.2%}',f'{r.sharpe:.2f}'])
        data.append(row)
    add(table(['Test','Repo CAGR','Repo Sharpe','S&P CAGR','S&P Sharpe'],data))
    add(f"""At 20 bp per side, locked returns were {f.loc[('repo65',20,'locked'),'net']:.2%} for the repo and {f.loc[('sp500',20,'locked'),'net']:.2%} for the S&P 500. Both fee schedules used one target stream in the same evaluation. All four neighboring Sharpe ratios were below half of the baseline value in each universe. A negative baseline makes the ratio uninformative. Integer rounding makes some small-universe neighbors identical. The same-close diagnostic lets a trade depend on its own closing print. [All attacks](attacks.csv)""")
    proxy=qualified[(qualified.source=='OHLC4')&(qualified.weight>0)]
    groups=['%s uses %s'%(names[u],', '.join(f'alpha {r.id} ({r.weight:.2%})' for r in proxy[proxy.universe==u].itertuples())) for u in names]
    add(f"""**Proxy comparison.** The {int(formulas.uses_vwap.sum())} formulas requiring true VWAP were screened separately using the average of open, high, low and close (OHLC4) and the typical price (the average of high, low and close). For the controlled replacement test both rows use the same OHLC4-fitted coefficients. {'. '.join(groups)}. No proxy formula entered either final book. The difference between these proxies cannot establish the result with real traded VWAP.""")
    add('## Evidence and limitations')
    add(f"""The comparison with [Appendix A](https://arxiv.org/pdf/1601.00991#page=8) matched all {len(formulas)} formula strings after normalizing whitespace, case and dashes. The {len(checks)} independent hand translations covered {checks.paired.sum():,} overlapping values with {checks.mask_mismatches.sum()} mask mismatches and {checks['errors_over_1e-9'].sum()} errors over the tolerance. The manual test measures parser consistency under stated conventions. [Source and data audit](AUDIT.md) · [Parser checks](manual_checks.csv) · [Formula dependencies](formula_audit.csv)""")
    add(f"""The [current constituent list](members.csv) and its industry labels select survivors using later information. The test cannot establish a historical point-in-time index return. Share counts for alpha 56 were incomplete. It failed the annual screen in both universes. The study omits tax, stock-loan expense, additional financing and market impact beyond fixed slippage. In-sample selection across many formulas can overstate the edge. The two universes overlap, so the smaller book is a sensitivity check.""")
    add(f"""The independent cash-and-shares replay checked {valves.ledger_days.sum():,} development observations across timing and fee choices. The largest daily net discrepancy was {valves.net_max_error.max():.2e}. Recomputing the terminal metrics from published ledgers produced an absolute discrepancy of at most {terminal.max_error.max():.2e}. [Initial checks](validation.csv) · [Terminal checks](terminal_validation.csv) · [Frozen plan](frozen.json) · [Evaluation record](evaluation.json)""")
    add('## Data for review')
    rows=[]
    for u,uname in names.items():
        rel=lambda key,desc,ext='csv':f'[{desc}]({u}_{key}.{ext})'
        refs=lambda links:' · '.join(rel(k,v,'csv.gz') for k,v in links)
        rows.append([uname,rel('summary','All signals')+' · '+rel('annual','Years'),
            refs([('ic1','1d'),('ic5','5d'),('ic10','10d')]),refs([('day5','Day 5'),('day10','Day 10')]),
            refs([('turnover','Turnover'),('net','Net returns')]),rel('continuous_10','10 bp')+' · '+rel('continuous_20','20 bp')])
    add(table(['Book','Screen','Forward IC','Isolated IC','Daily by signal','Final ledgers'],rows))
    add('The daily signal files are gzip-compressed CSVs. Read them with pandas.read_csv. A column such as A035_direct is a non-VWAP signal. Suffixes OHLC4 and HLC3 mark proxy calculations. Undefined ICs are blank. Review the saved tables with the [offline verification steps](AUDIT.md#verification) without reopening any market data.')
    (D/'README.md').write_text('\n\n'.join(main)+'\n')
if __name__=='__main__':make()
