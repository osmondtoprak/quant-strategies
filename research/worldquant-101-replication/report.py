"""Render the Run 4 verification note solely from the recorded artifacts."""
from pathlib import Path
import json
import pandas as pd

D=Path(__file__).resolve().parent
def read(name):return pd.read_csv(D/(name+'.csv'))
def pct(x):return f'{x:.5%}' if -1<x<-.99995 else f'{x:.2%}'
def f(x):return f'{x:.5f}'
def tab(labels,rows):
    fmt=lambda x:'| '+' | '.join(map(str,x))+' |'
    return '\n'.join([fmt(labels),fmt(['---']+['---:']*(len(labels)-1)),*map(fmt,rows)])

def render():
    verdict=(D/'verdict.txt').read_text().strip()
    inp=json.loads((D/'inputs.json').read_text())
    checks=read('reconciliation')
    assert checks.identical.all()
    tests=read('gates')
    assert tests.verdict.eq('DIES').all()
    ledger=read('ledger_check').set_index(['universe','bps','period'])
    attacks=read('attacks').set_index(['universe','case'])
    saved=read('survivors')
    names={'repo65':'Repo 65','sp500':'S&P 500'}
    timing=read('timing').set_index(['universe','alpha'])
    scored=read('all_signals')
    m=read('translations')
    drop=read('direct_pairs').query('above_07').iloc[0]
    s=ledger.loc['sp500',10,'all']
    hold=ledger.loc['sp500',10,'locked']
    smaller=ledger.loc['repo65',10,'locked']
    table=tab(['Universe','Alpha','Years','IC 1d','IC 5d','IC 10d','IC > 0','Turnover/day','Weight'],
              [[names[r.universe],r.id,f'{r.years_pass}/12',f(r.ic),f(r.ic5),f(r.ic10),pct(r.positive),
                pct(r.turnover),f'{r.weight:.3%}'] for r in saved.itertuples()])
    delays=tab(['Universe','Dates','Next close IC','Next open to close IC','Second close IC'],
        [[names[u],int(t.observations),f(t.next_close),f(t.next_intraday),f(t.second_close)]
          for u,t in timing.xs('blend',level=1).iterrows()])
    cases=[('base','Next close'),('doubled','Double fees and slippage'),('next_open','Next open'),
           ('same_close','Same close, diagnostic'),('tail_8','8% tails'),('tail_9','9% tails'),
           ('tail_11','11% tails'),('tail_12','12% tails'),('proxy_OHLC4','Proxy book, OHLC4'),
           ('proxy_HLC3','Proxy book, typical price')]
    stress=tab(['Development test','Repo CAGR','Repo Sharpe','S&P CAGR','S&P Sharpe'],
               [[label,*[v for u in names for v in (pct(attacks.loc[(u,k),'cagr']),f"{attacks.loc[(u,k),'sharpe']:.2f}")]]
                for k,label in cases])
    comparisons=tab(['Book','Period','Net','Double costs','Sharpe','Max drawdown','Monthly t'],
       [[names[u],period,pct(r.net),pct(ledger.loc[(u,20,period),'net']),f'{r.sharpe:.2f}',pct(r.maxdd),f'{r.t:.2f}']
        for (u,rate,period),r in ledger.iterrows() if rate==10])
    return f"""# WorldQuant Run 4 · independent checks and development rebuild

**{verdict}**

Both daily long-short portfolios failed all four [research checks](gates.csv). The S&P book lost **{-hold.net:.2%}** in the single locked evaluation. The repo book lost **{-smaller.net:.2%}**. Neither qualifies for trading.

The December 14 rebuild reproduced [all {len(checks)} development artifacts](reconciliation.csv) byte for byte. The [original December 12 study](../worldquant-101-alphas/README.md) had already evaluated its frozen weights. This review verified those saved returns. It did not access the raw locked prices, move the cutoff, or generate a second out-of-sample observation.

## Signals that survived the screen

{table}

[Survivors](survivors.csv) · [Annual observations](survivor_years.csv) · [All formulas and years](all_signals.csv) · [Selection decisions](selection.csv)

Each year required a mean daily Spearman IC above 0.01 with at least 126 valid sessions. A formula needed at least nine of twelve qualifying years to clear 70%. Removing the observation minimum [changed no qualifying IDs](annual_minimum.csv). Rank correlation between S&P alpha {int(drop.id)} and higher-IC alpha {int(drop.better)} averaged [**{drop.correlation:.4f}**](direct_pairs.csv), exceeding 0.70. Weights use the remaining positive pre-lock mean ICs, normalized within each universe. Each book holds equal dollars per stock within each decile, long 50% of equity and short 50%. Daily turnover counts both buys and sells.

The IC columns use cumulative forward returns. IC > 0 is the fraction of defined one-day coefficients above zero. [Daily panels](../worldquant-101-alphas/README.md#data-for-review) also provide separate day-five and day-ten coefficients, turnover and net returns. Statistical correlations are unitless. All simulated performance includes charges.

## Why positive IC did not translate into returns

{delays}

[Timing comparison](timing.csv) · [By year](timing_years.csv) · [Independent signal definitions](alignment.py)

The screen compares today's signal with the move from today's close to tomorrow's close. By the time the baseline trades at tomorrow's close, that move has ended. The last column measures the following close-to-close move, the first full day the book could earn. All three columns use the same valid signal dates, so they omit the last otherwise usable next-day observation. We used this matched-date comparison only for diagnosis. The original fit used every available next-day IC.

Over the full history, the S&P portfolio traded **{s.turnover_day:.2%}** of equity per day on average. Daily fees and slippage averaged **{s.daily_cost_bp:.2f} basis points**, and mean net return was **{s.daily_net_bp:.2f} basis points**. Moving execution to the next open still lost money. The paper identifies alpha 54 as a same-day signal in [footnote 11](https://arxiv.org/pdf/1601.00991#page=4). The repo's same-close diagnostic assumes access to the closing print used to construct the signal and also fails after costs.

## Development attacks

{stress}

[Attack ledger summary](attacks.csv) · [Independent cash and position checks](validation.csv)

The standard charge is 5 bp in fees plus 5 bp in slippage on every dollar traded. Doubling raises the total to 20 bp per side. All four adjacent tail settings fail the frozen half-Sharpe criterion. A negative starting Sharpe also makes a retention ratio hard to interpret. Small books can produce identical integer decile sizes.

Daily OHLCV does not contain true traded VWAP. The {len(scored.query("universe=='repo65' and source=='OHLC4'"))} VWAP formulas were each evaluated twice, using OHLC4 and typical price (high, low and close averaged). The last two rows hold OHLC4-fitted proxy weights fixed. These proxy results cannot establish actual VWAP performance. The {len(scored.query("universe=='repo65' and source=='direct'"))} direct formulas alone were eligible for the final blends, so swapping VWAP inputs cannot affect them.

## Single-use locked results

{comparisons}

[Ledger verification](ledger_check.csv) · [Original freeze](../worldquant-101-alphas/frozen.json) · [Evaluation record](../worldquant-101-alphas/evaluation.json)

The daily screen covers 2013-01-02 through {inp['development_end']}, with 2011–2012 used for warmup. The locked period spans 2024-12-12 through 2026-12-11 ({int(hold.sessions)} sessions). Full-history Sharpe uses daily net returns annualized at 252 sessions. The monthly t-statistic uses {int(s.months)} complete calendar months for the full history and {int(hold.months)} for the locked slice. Locked drawdown restarts at the boundary while inherited positions carry over. Full history includes the fitted period.

## Source and limits

The [current S&P directory](https://en.wikipedia.org/wiki/List_of_S%26P_500_companies) matched all {inp['current_securities']} frozen tickers, sectors and subindustries. The repo's {inp['repo_count']} names were checked first. {inp['priced']} S&P securities had pre-lock price data. Missing price histories were {', '.join(inp['unpriced'])}. Share histories for alpha 56 were incomplete, including {', '.join(inp['no_share_history'])}. Static membership and industry labels introduce survivorship and look-ahead bias. Stock borrowing fees, financing and taxes are omitted. [Input record](inputs.json)

All 101 expression strings matched the downloaded [Appendix A](https://arxiv.org/pdf/1601.00991#page=8) after normalization. The upstream and research parsers compiled them identically. A fresh draw with seed 20261214 yielded {', '.join(map(str,sorted(m.id.unique())))}. Independent translations reproduced {m.valid.sum():,} paired values across the last 504 development sessions, including both proxies for 5 and 11. No missing masks or cross-sectional ranks differed. The largest absolute error was {m.max_error.max():.2e}. The test checks the documented operator conventions and cannot resolve unspecified choices in the paper. [Translations](manual.py) · [Checks](translations.csv)

## Verify from the repo root

Run `python -B research/worldquant-101-replication/offline.py` using only the standard library and tracked files. It compares manifests, annual ICs, selections, ledger hashes and Sharpes. The existing [Run 4 review](../worldquant-101-alphas/AUDIT.md#verification) contains the original validation steps.

The full development rebuild requires the original trusted yfinance cache under `research/worldquant-101-alphas/local/dev`, the [frozen package versions](../worldquant-101-alphas/frozen.json), PyMuPDF and lxml. Place the source PDF and constituent directory in this folder's ignored `local/` as `paper.pdf` and `today.html`. If the directory changes, keep the original snapshot for replication. Start with an empty `local/rebuild` folder. From the repository root run each script with `python -B` in order, using the path `research/worldquant-101-replication/` before each filename.

1. [rebuild.py](rebuild.py) checks inputs and rebuilds the pre-lock screens and stress tests.
2. [manual.py](manual.py) checks the independent sample against the research parser.
3. [alignment.py](alignment.py) checks all direct candidates, pairwise pruning and signal timing.
4. [reconcile.py](reconcile.py) checks development files and reads the existing portfolio ledgers.
5. [offline.py](offline.py) validates the evidence, then [report.py](report.py) renders this note.

[Predeclared verification plan](plan.md) · [Original portfolio protocol](../worldquant-101-alphas/protocol.md)
"""

if __name__=='__main__':
    (D/'README.md').write_text(render())
