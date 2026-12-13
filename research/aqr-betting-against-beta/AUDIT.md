# Source audit · Frazzini and Pedersen

[Betting against beta, Journal of Financial Economics 111 (2014), 1–25](https://pages.stern.nyu.edu/~afrazzin/pdf/Betting%20Against%20Beta%20-%20Frazzini%20and%20Pedersen.pdf). The authors write on [page 9](https://pages.stern.nyu.edu/~afrazzin/pdf/Betting%20Against%20Beta%20-%20Frazzini%20and%20Pedersen.pdf#page=9), “To construct the BAB factor, both portfolios are rescaled to have a beta of one at portfolio formation.” The timing matters. Price changes and estimation error can subsequently break neutrality.

Use [passages.py](passages.py) with the authors’ PDF to read the source sentences for each rule on pages 6, 8 and 9. See the PDF for mathematical symbols and line-break hyphenation. The desk limits, fees, data substitutions and robustness tests are additional research choices.

| Original lines | Paper and check | Change |
|---|---|---|
| 1–19 | §3, p. 6. Authors use CRSP common shares and the value-weighted US market. | Preserve the repository snapshot as original.py. Use the fixed repo list first, then the current index list. SPY proxies for the market. |
| 20–24 | §3.1, p. 8, Eq. 14 uses excess returns and separate volatility and correlation windows. Original standard deviations use raw log returns. | Change to log of one plus simple excess. Retain 252 sessions, at least 120 observations, sample standard deviations for stocks and market. |
| 25–28 | §3.1, p. 8. The overlapping three-session intervals, 1,260 sessions and 750-observation minimum agree. | Sum three trailing excess log returns. Pairwise correlation times stock volatility divided by market volatility. No forward returns. |
| 29 | §3.1, pp. 8–9, Eq. 15. Fixed weights 0.6 and 0.4 agree. | Keep time-series coefficient 0.6 and prior one. Stress the coefficient at 0.5 and 0.8. Realized slopes are unshrunk. |
| 30–40 | §3.2, p. 9, Eq. 16. Ascending rank, centered at mean rank. The original multiplier normalizes each side because the centered ranks sum to zero. | Normalize each half separately, algebraically identical. Average ranks on ties. Center stock has zero weight for odd counts. Original six-stock minimum is a local guard. Main universes always exceed it. Exclude singletons in within-sector stress. |
| 41–42 | §3.2, p. 9, Eq. 17. Original leg division by weighted beta agrees. | Require positive denominators, log both unscaled betas and scaled signed exposures, assert one per leg. Desk diagnostic normalizes gross to one at formation. |
| 43–58 | §3.2, p. 9, and the US equity portfolio description on p. 11, previous month information. The original requests through today and uses Ken French cash. | Keep 2013 first formation. Extend warmup to 2002 for doubled windows. FRED prior-session three-month yield approximates T-bills to avoid opening a full unbounded daily archive. Use only completed formation months. |
| 59–66 | Original uses formation close for execution and a shared 5 bp default. | Fill next close. Charge 5 bp fees plus 5 bp slippage on absolute trades, iterating to post-cost NAV. Accrue daily changes on drifted excess notionals through next fill, liquidate at the endpoint. This is an ETF-market-proxy simulation without actual financing spreads, locate costs, taxes or borrow constraints. |
| 67–85 | Original averages pre-scaling betas and prints positions for the latest observation. | Monthly signed low and high leg exposure, realized slopes, net contribution, drift, worst month and attack grids replace the position printout. Daily net series and tickers reconcile to monthly returns. |

## Data boundaries and limitations

The [current S&P directory](https://en.wikipedia.org/wiki/List_of_S%26P_500_companies) supplies only static ticker, company, sector and admission metadata. [Announced December 21 changes](https://www.spglobal.com/spdji/en/documents/indexnews/announcements/20261204-1485929/1485929_shuffle546-december2026.pdf) are excluded. Period prices come only from yfinance. Cash comes from [FRED DGS3MO](https://fred.stlouisfed.org/series/DGS3MO). The directory is a secondary source, with current identifiers and sector classifications, no permanent security identifiers and no reconstruction of earlier incarnations, mergers or multiple entry dates. This is intentional future selection for a static-universe experiment. No post-cutoff price, factor return or rate was requested.

[Coverage](coverage.csv) includes every attempted symbol. FDXF, HONA, Q, SNDK and VYLR returned no pre-lock bars even on retry. Seven more histories were too short for the standard correlation requirement. No cash or fabricated price was substituted for excluded names. Adjusted histories may change with provider revisions. A case-insensitive file collision between the symbol RF and the previous cash filename tripped input validation. Cash and Regions Financial now have separate filenames. The first validation stopped before returns were calculated. A large DHR move on July 5, 2016 was retained as supplied and tested separately by excluding DHR.

A true historical comparison requires a dated eligible pool for each strategy, a reproducible historical 65-stock selection process, permanent identifiers and returns including delisting payouts. Admission filtering cannot restore removed stocks. Even the direction of survivorship bias is unknown. See [timing estimates](README.md).

## Reading monthly.csv

- raw_low and raw_high are weighted average estimated leg betas before scaling. target_short and realized_short include the short sign. realized_net includes costs. Slopes use daily contributions relative to previous book NAV against SPY excess returns, with an intercept. The first trading day normally still earns the prior book’s P&L before rebalancing. No look-ahead hedge was applied.
- peak_est_abs is the largest absolute beta before or after daily trades using frozen formation betas and drifted weights. Monthly net equals long_contribution plus short_contribution less cost_contribution. December 2024 covers only through the 11th and is marked incomplete. Securities with zero targets have zero attribution except for carry into a new month.
- Sector stress matches beta by sector. Separate sectorDollar results in supplement_monthly.csv enforce zero dollars within each sector and overall zero target beta through linear projection. This changes rank exposures. Neither test assumes future beta is known.

## Reproduction

Use Python 3.13 with pandas 3.1.2, numpy 2.5.5, yfinance 1.8.0 and PyMuPDF. From the repo root, use the frozen directory.csv. The original.py snapshot is for review. Raw price files and the paper remain local.

```sh
d=research/aqr-betting-against-beta
mkdir -p "$d/local"
curl -fsSL 'https://pages.stern.nyu.edu/~afrazzin/pdf/Betting%20Against%20Beta%20-%20Frazzini%20and%20Pedersen.pdf' -o "$d/local/paper.pdf"
python -B "$d/passages.py"
python -B "$d/download.py"
python -B "$d/prepare.py"
python -B "$d/strategy.py"
python -B "$d/extra.py"
python -B "$d/check.py"
python -B "$d/report.py"
```

Source PDF SHA-256 037989a17e89d3977cc11b7de8d568a66482d92b3505b2644c53a3fb1f699968. Cash CSV SHA-256 01d47cc9ed6dc7baef26454654db9508bb9c4c5ab30038e0372f2b7c5edf37ae.
