from prepare import D,pd
a=pd.read_csv(D/'summary.csv')
m=pd.read_csv(D/'monthly.csv')
e=pd.read_csv(D/'supplement.csv')
b=a[a.test=='base'].set_index('universe')
ad=a[a.test=='admission'].set_index('universe')
s=m[(m.test=='base')&m.complete].nsmallest(1,'net').iloc[0]
u=s.universe
p=pd.read_csv(D/f'{u}_attribution.csv',index_col=0).loc[s.month].nsmallest(3)
w=pd.read_csv(D/f'{u}_targets.csv',index_col=0).loc[s.month]
assert (w[p.index]<0).all()
r=b.loc['repo65']
v=f"AQR-BAB | DIES | SHARPE ALL / LOCKED N/A / N/A (65 pre-lock {r.sharpe:.2f}) | MAX DD {r.dd:.2%} | T-STAT {r.t:.2f} | losses and beta breaches | NEXT TEST daily beta hedge"
(D/'verdict.txt').write_text(v+'\n')
lines=['# Betting against beta · Run 2','',v,'',
       '**Holdout closed.** Both base factors lost money and broke the beta band. The verdict fields refer to the repo 65 pre-lock sample. Full and locked statistics are unavailable. No orders.','',
       '[Audit and source reader](AUDIT.md) · [Frozen protocol](protocol.md) · [Monthly leg betas and returns](monthly.csv) · [Inputs](coverage.csv)','',
       '## Worst full month across both factors','',
       f'**{s.month} · {u} · {s.net:.2%} net.** The long contribution was {100*s.long_contribution:+.3f} percentage points, the short contribution {100*s.short_contribution:+.3f} and costs {-100*s.cost_contribution:+.3f}. '
       f'Realized signed betas were {s.realized_long:+.3f} long and {s.realized_short:+.3f} short, with {s.realized_net:+.3f} net after costs. The book lost on both sides. The three largest losses were shorts in rising stocks. '
       +', '.join(f'{k} {100*value:+.2f} pp' for k,value in p.items())+'. See the security attribution CSV for contributions before the separately charged trading costs.','',
       '## Net results and beta control','',
       'Daily excess returns, February 1, 2013 through December 11, 2024. The incomplete last month is included in daily statistics and excluded from monthly inference. The first column of breach counts includes any month with a drift breach, including the partial month. The second counts full months with absolute realized beta above 0.1.','',
       '| Universe | Test | CAGR | Vol | Sharpe | Max DD | t | Drift breaches | Realized breaches |',
       '|---|---|---:|---:|---:|---:|---:|---:|---:|']
for row in pd.concat([a,e]).itertuples():
    lines.append(f'| {row.universe} | {row.test} | {row.cagr:.2%} | {row.vol:.2%} | {row.sharpe:.3f} | {row.dd:.2%} | {row.t:.2f} | {row.driftFails} | {row.realizedFails}/{row.months} |')
lines+=['','Every base formation achieved +1 and −1 within numerical precision. Realized betas use an intercept and are noisy at monthly frequency. The direct drift test also failed, independently of estimation noise. The desk row caps gross at allocation. The remaining rows are mathematical factors.','',
        '## Survivorship and membership timing','',
        'Exact survivorship bias is unidentified in both universes. Current members omit former constituents, including failed companies. A fixed 65-name selection also lacks a historical selection rule. The following timing diagnostic excludes observations before each survivor’s recorded index entry. The differences are static minus entry-filtered, with no claim that either is bias-free.','',
        '| Universe | Eligible range | Static CAGR | Admission CAGR | Difference (pp/year) | Sharpe difference |',
        '|---|---:|---:|---:|---:|---:|']
for name,row in b.iterrows():
    y=ad.loc[name]
    lines.append(f'| {name} | {row.min_names}–{row.max_names} | {row.cagr:.3%} | {y.cagr:.3%} | {(row.cagr-y.cagr)*100:+.3f} | {row.sharpe-y.sharpe:+.3f} |')
lines+=['','Current sectors and recorded dates can reflect later reclassifications and reentries. Selection effects can have either sign in a long-short portfolio. The paper’s CRSP sample cannot be reconstructed from these inputs.','',
        '## Additional diagnostics','',
        'After the gate failed, I tested two sensitivity checks separately. The sectorDollar variant removes sector dollar imbalances and projects out aggregate beta before scaling. It can change the original rank signs. It earned positive returns but failed both t and beta limits. Removing DHR after flagging a large adjusted-price jump did not change the S&P conclusion. [Extra monthly results](supplement_monthly.csv).']
(D/'README.md').write_text('\n'.join(lines)+'\n')
m[m.test=='base'].to_csv(D/'base_months.csv',index=False)
