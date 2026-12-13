# AQR TSMOM · source audit and change log

Moskowitz, Ooi and Pedersen, [Time series momentum](https://fairmodel.econ.yale.edu/ec439/mosk.pdf), Journal of Financial Economics 104 (2012), 228–250. The authors state on [p. 236](https://fairmodel.econ.yale.edu/ec439/mosk.pdf#page=9), “We size each position (long or short) so that it has an ex ante annualized volatility of 40%.” This describes a single instrument before averaging. It does not set the portfolio’s risk.

The table covers every line in [original.py](original.py), copied from commit 0338f66. [passages.py](passages.py) retrieves the corresponding sentences from the local PDF in page order. See the linked original for typeset equations. The ETF choices, trading assumptions, cutoffs, metrics and attacks are implementation or desk decisions with no corresponding paper sentence.

| Lines | Paper reference and original behavior | Decision in strategy.py |
|---|---|---|
| 1–5 | Summary omits the excess-return distinction. | Explicit excess-return output, after costs. |
| 6–19 | Imports, path, slug and 16 stand-ins. [§2.1 pp. 230–231](https://fairmodel.econ.yale.edu/ec439/mosk.pdf#page=3) covers 58 liquid contracts, including 24 commodities, 12 currency pairs, nine developed equity indices and 13 government bond futures. | Keep the US-listed universe in GROUPS. It includes EEM and commodity and currency trusts. ETF expenses, embedded rolls, USD crosses, country coverage and USD duration differ. No futures maturity selection or far-contract test is possible here. Removed dependency on shared defaults and their caches. |
| 20–21 | [§2.4 p. 233, Eq. 1](https://fairmodel.econ.yale.edu/ec439/mosk.pdf#page=6). bt.py 106–108 already uses population EW variance, center of mass 60 and annualization 261. | Retain normalized finite weights with 60 observations minimum, a startup convention. Estimate on daily excess returns through formation close, before any exposure to subsequent returns. |
| 22 | §3.2 p. 233 and §4 p. 236. bt.py 111–117 pads a calendar anniversary, which can fall before the prior month’s final session. Original uses total returns. | Compound daily excess returns, compare actual trading month ends separated by k months. Long positive, short negative, flat exact zero. Use 12 for baseline. |
| 23–26 | [§4.1 p. 236, Eq. 5 and following portfolio formula](https://fairmodel.econ.yale.edu/ec439/mosk.pdf#page=9). The original 10× truncation is extra. Direction, inverse volatility and equal averaging of eligible instruments agree. | Remove the instrument ceiling. Divide by count with valid signal and positive volatility. Report the raw factor as a diagnostic and separately rescale the entire desk target only when gross exceeds one. Drift between resets can alter gross. Neither series is an order book. |
| 27–36 | §4 uses 12 months and a one-month holding period, with the principal evaluation in 1985–2009. Code starts in 2009. | Remove arbitrary start, flags and cap. First available ETF through cutoff, rolling eligibility and one monthly cohort. All comparisons use the baseline calendar, with zero excess when no eligible asset remains. |
| 37–38 | §2.1 p. 231 compounds daily contract excess returns. The loader silently drops failed symbols and requests through today. | Explicit exclusive boundary. Reject missing symbols, nonpositive closes, gaps or stale endpoints. From adjusted ETF returns subtract prior session’s available FRED DGS3MO yield times elapsed calendar days / 365 in decimal units. This is a yield proxy with no vintage guarantee, not a realized bill return. |
| 39–41 | §3.2 and Eq. 5 use future holding returns. Shared month_ends includes an unfinished month. bt.py 32–66 assumes formation-close execution, zero-fills missing returns and drifts without deducting costs from sizing capital. | Exclude unfinished formation month. Fill one session later and stress two. Mark the old book through fill close, solve post-cost sizing, let excess notionals drift and liquidate on the final day. Charge both sides of a reversal. Replace cli.py default 5 bp with 5 bp fee plus 5 bp slippage on each side. No separate stock loan charge, spread beyond slippage, taxes or margin model. |
| 42–45 | Original long-only comparator uses equal dollars, even assigning weights before listing. Paper compares volatility-scaled long positions and studies factor alpha. | Omit the unrelated comparator and alpha regressions. This test evaluates net ETF excess returns. Monthly mean t assumes independent months and differs from the paper’s regression statistics. Include initial equity in drawdown and elapsed calendar time for CAGR. |
| 46–58 | Latest-day display can suggest a mid-month trade. File goes under strategies/out. | Save all formation targets, net returns, stress tests and checks under research. No current position request, no live execution. |

## Reproduce from repository root

Python 3.13, pandas 3.1.2, numpy 2.5.5 and yfinance 1.8.0. Use a clean checkout for a fresh download. Provider revisions may change the hashes in inputs.csv. Raw market data and the publisher PDF stay local. The archived original depends on the upstream directory layout and is for comparison only.

```sh
d=research/aqr-tsmom
mkdir -p "$d/local"
curl -fsSL https://fairmodel.econ.yale.edu/ec439/mosk.pdf -o "$d/local/paper.pdf"
python -m pip install --target "$d/local" pymupdf
PYTHONPATH="$d/local" python -B "$d/passages.py"
python -B "$d/download.py"
python -B "$d/strategy.py"
python -B "$d/check.py"
python -B "$d/report.py"
```

PDF SHA-256 7682f8e97eb4b77591dc85e36731ff51ed031970cdde81678108734db9478379. PDF extraction can distort mathematical glyphs. Use the original equation images for those symbols.
