"""Generate the report, chart and PR title from the committed records."""
from inputs import D,pd,np
a=pd.read_csv(D/'summary.csv')
e=pd.read_csv(D/'crisis.csv')
g=a[a.lag==1]
base=g[(g.window==60)&(g.entry==1.25)&(g.bps==10)].sort_values('sharpe',ascending=False)
winner=base.iloc[0]
assert len(g)==24 and (g.cagr<0).all() and (g.gate=='fail').all()
title=(f"AVELLANEDA-LEE | DIES | SHARPE ALL / LOCKED N/A / N/A ({winner.model} pre-lock {winner.sharpe:.2f}) | "
       f"MAX DD {winner.dd:.2%} | T-STAT {winner.t:.2f} | all {len(g)} lost | NEXT TEST lower turnover")
(D/'verdict.txt').write_text(title+'\n')
daily=pd.read_csv(D/'daily_grid.csv',index_col=0,parse_dates=True)
paths=(1+daily[['ETF_60_1.25_10_1','PCA_60_1.25_10_1']]).cumprod()
paths.columns=['Sector ETF','PCA']
def plot():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import matplotlib.ticker as ticker
    import matplotlib.dates as dates
    fig,axes=plt.subplots(2,1,figsize=(10,5.7),height_ratios=[1.6,1],sharex=True)
    for col,color in zip(paths.columns,['#b04a24','#006f70']):
        y=paths[col]
        axes[0].plot(y,color=color,lw=1.3,label=col)
        axes[1].plot(y/y.cummax().clip(lower=1)-1,color=color,lw=1)
    axes[0].legend(frameon=False,loc='upper right',ncol=2)
    axes[0].set_title('Net excess wealth from one dollar',loc='left',fontweight='bold')
    axes[0].yaxis.set_major_formatter(ticker.StrMethodFormatter('${x:.2f}'))
    axes[1].set_title('Drawdown',loc='left',fontweight='bold')
    axes[1].yaxis.set_major_formatter(ticker.PercentFormatter(1,0))
    axes[1].xaxis.set_major_locator(dates.YearLocator(3))
    axes[1].xaxis.set_major_formatter(dates.DateFormatter('%Y'))
    for ax in axes:
        ax.spines[:].set_visible(False)
        ax.grid(axis='y',color='#dae0e5')
        ax.set_axisbelow(True)
        ax.tick_params(length=0,pad=7)
        ax.margins(x=.01)
    fig.tight_layout(pad=1.4)
    fig.savefig(D/'comparison.png',dpi=160)
plot()
lines=['# Statistical arbitrage · Run 3','',title,'',
       f'**{winner.model} ranked first by next-close Sharpe. Both versions failed.** All {len(g)} grid runs lost money above cash after costs. No locked data were opened. The verdict reports the leading baseline only.','',
       '[Paper audit](AUDIT.md) · [Frozen protocol](protocol.md) · [Daily net series](daily_grid.csv) · [All metrics](summary.csv)','',
       f'## {daily.index.min().date()} through {daily.index.max().date()}','',
       '| Model | CAGR | Vol | Sharpe | Max DD | Monthly t | Hold (days) | Turnover / yr | Hedge / yr | Trades |',
       '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
for r in base.itertuples():
    lines.append(f'| {r.model} | {r.cagr:.2%} | {r.vol:.2%} | {r.sharpe:.3f} | {r.dd:.2%} | {r.t:.2f} | {r.hold:.2f} | {r.turnover:.2f}× | {r.hedge_turn:.2f}× | {r.trades:,} |')
lines+=['','![Net excess wealth and drawdowns](comparison.png)','',
        'Turnover sums every purchase and sale as a fraction of pre-trade NAV, including hedge changes. A round trip of the entire book counts twice. Holding time counts trading intervals per stock episode. Both models use the same 65-slot allocation and gross cap. Cash is removed before compounding each net return. This chart is an excess-return index.','']
for r in base.itertuples():
    lines.append(f'- {r.model} trading charges averaged {r.mean_cost_pa:.2%} of NAV per year, measured as mean daily cost times 252.')
lines+=['','## Stress months','',
        '| Month | Model | Net return | Within-month DD | Mean hold of exits | Monthly turnover |',
        '|---|---|---:|---:|---:|---:|']
for r in e.sort_values(['period','model']).itertuples():
    lines.append(f'| {r.period} | {r.model} | {r.net:+.3%} | {r.dd:.2%} | {r.hold:.2f} | {r.turnover:.2f}× |')
lines+=['','## Opening bands and costs','',
        'Each cell gives after-cost CAGR and Sharpe. Exit bands remain fixed.','',
        '| Window | Entry | ETF 10 bp | ETF 20 bp | PCA 10 bp | PCA 20 bp |',
        '|---:|---:|---:|---:|---:|---:|']
for (n,k),z in g.groupby(['window','entry']):
    vals=[f'{r.cagr:.2%} / {r.sharpe:.3f}' for r in z.sort_values(['model','bps']).itertuples()]
    lines.append(f'| {n} | ±{k:.2f} | '+' | '.join(vals)+' |')
lines+=['','The nearest-setting rule cannot rescue a negative baseline. The absolute profitability and t-statistic gates failed independently.','',
        '## Execution sensitivity','']
for r in a[a.lag==0].itertuples():
    lines.append(f'- Same-close {r.model} returned {r.cagr:.2%} annualized with Sharpe {r.sharpe:.3f}.')
lines+=['','The ranking reverses under the paper’s same-close assumption. It requires trading on closing prices used to compute the signal. Rely on next-close execution for the verdict.','',
        'Daily grid columns identify model, window, opening threshold, one-way cost in basis points and fill lag. Individual model files contain daily cost and turnover, hedge targets and stock entry/exit dates. See [coverage](inputs.csv), [daily eligibility](universe.csv) and [verification](check.py).']
(D/'README.md').write_text('\n'.join(lines)+'\n')
