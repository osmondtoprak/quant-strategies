"""Build the public report and verdict from checked CSV files."""
from pathlib import Path
import pandas as pd
D=Path(__file__).parent
def read(name):
    return pd.read_csv(D/(name+'.csv'),index_col=0)
a=read('desk')
b=read('factor')
r=a.loc['12/40']
failed=a.index[~a['pass']].tolist()
assert failed==['1/20','1/40','1/60','3/40','3/60']
verdict=(f"AQR-TSMOM | DIES | SHARPE ALL / LOCKED N/A / N/A (pre-lock {r.sharpe:.2f}) | "
         f"MAX DD {r.dd:.2%} | T-STAT {r.t:.2f} | 5 short-lookback losses | NEXT TEST common ETF history")
(D/'verdict.txt').write_text(verdict+'\n')
lines=['# AQR time series momentum · Run 1','',verdict,'',
       'The annual signal earned positive net excess returns, but all one-month variants and two three-month variants lost money. '
       'The weaker result without equities also reflects the years when only equity ETFs were available. '
       'The failed robustness test leaves current performance unknown because the final two years stayed sealed.','',
       f'**Development only** · {r.start} through {r.end}, {r.months} complete months for t. The last partial month counts toward daily metrics and liquidation. '
       'No holdout, full-history inference, deployment or orders. All performance is net of trading costs and measured above the cash proxy.','',
       '[Source audit and reproduction](AUDIT.md) · [Frozen protocol](protocol.md) · [Input manifest](inputs.csv)','',
       '## Baselines and calendar years','',
       'Year lines show compounded return and within-year drawdown. Baselines show CAGR. Volatility and Sharpe are annualized.','',
       '| Series | Period | Return | Vol | Sharpe | Max DD | Monthly t |','|---|---|---:|---:|---:|---:|---:|']
for label,table in [('desk',a),('factor',b)]:
    for period,row in [('Pre-lock',table.loc['12/40']),*read(label+'_years').iterrows()]:
        val=row.cagr if period=='Pre-lock' else row.net
        lines.append(f'| {label} | {period} | {val:.2%} | {row.vol:.2%} | {row.sharpe:.2f} | {row.dd:.2%} | {row.t:.2f} |')
lines+=['','## Attack results','',
        'Rows give lookback months / annual instrument target in percent, then single changes to 12/40. '
        'The desk caps gross exposure at allocation, which makes many 40% and 60% results coincide. '
        'The factor column uses the original paper sizing on the same proxies without the desk cap.','',
        '| Test | Desk CAGR | Desk Sharpe | Desk t | Factor CAGR | Factor Sharpe | Desk screen |',
        '|---|---:|---:|---:|---:|---:|---|']
for name,row in a.iterrows():
    f=b.loc[name]
    lines.append(f"| {name} | {row.cagr:.3%} | {row.sharpe:.3f} | {row.t:.2f} | {f.cagr:.3%} | {f.sharpe:.3f} | {'Pass' if row['pass'] else 'Fail'} |")
near=a.loc[['9/40','12/20','12/60','9/20'],'sharpe']
lines+=['',f'All four neighbors cleared the half-Sharpe threshold of {r.sharpe/2:.3f}. The lowest was {near.min():.3f}. '
        'A positive arithmetic Sharpe can coexist with a compound loss because volatility reduces compounded growth. '
        'The screen uses compounded net growth. No threshold was relaxed after seeing these results.','',
        'The no-equities test holds cash until a non-equity instrument qualifies. A common-start test would separate that calendar effect from the effect of removing a class. '
        'The fixed surviving ETF list also introduces selection risk. No conclusion about current profitability follows from these tests.','',
        'Files prefixed desk or factor contain summary statistics, calendar years, formation targets, daily net returns and costs, and monthly net returns for every variant. Decimal returns use 1.0 for 100%.']
(D/'README.md').write_text('\n'.join(lines)+'\n')
