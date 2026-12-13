# Avellaneda–Lee implementation audit

Marco Avellaneda and Jeong-Hyun Lee, [Statistical arbitrage in the US equities market](https://traders.berkeley.edu/papers/Statistical%20arbitrage%20in%20the%20US%20equities%20market.pdf), Quantitative Finance 10(7), 2010, pp. 761–782. [Publisher record](https://doi.org/10.1080/14697680903124632).

The PCA backtest has a separate execution hedge. On [p. 773, §5.3](https://traders.berkeley.edu/papers/Statistical%20arbitrage%20in%20the%20US%20equities%20market.pdf#page=14), the authors write “To ensure market neutrality, we hedge daily with the S&P 500 tracker as in the case of synthetic ETFs.” The stock model uses eigenportfolio returns while the traded hedge uses SPY. Neutrality here is a target based on estimated sensitivities, with no guarantee of future neutrality.

[passages.py](passages.py) reads the original rule sentences directly from the published PDF by page and subject. The journal uses formulas for some rules. Refer to the typeset equations where text extraction changes mathematical glyphs. Execution delays, gross limits, attacks and cost overrides come from the desk specification or the stated assumptions in [protocol.md](protocol.md).

## Original copy and changes

| Source lines in original.py | Check against paper | Implementation |
|---|---|---|
| 1–19 | ETF-only description omits §5.3. The skill linked an earlier manuscript. | Preserve original in this directory. Use the final journal publication. |
| 20–25 | Window and speed match p. 763 and Appendix A, p. 781. Cutoffs match Eq. 16 and p. 770. | Keep 60 sessions and κ strictly above 8.4 per year. Add 120 sessions for stress without changing the reversion horizon. |
| 26–33 | §2.3 p. 767 and Appendix A. One sector regression per stock, intercept included. The cumulative residual ends at zero because the residuals sum to zero. | Retain OLS using demeaned returns. Add multivariate regression on the fixed top 15 eigenportfolio returns. |
| 34–45 | Appendix A, Eqs. A1–A2, and Eq. 18 p. 772. The AR intercept, lag and centering agree. | Fit X₂ through Xₙ on X₁ through Xₙ₋₁. Require 0 < b < exp(−8.4/252). κ = −252 log(b), m = a/(1−b), equilibrium SD = √(mean innovation square / (1−b²)). Subtract the accepted cross-sectional mean from m. Use negative centered m divided by equilibrium SD. Reject degeneracy. Ignore optional drift and volume adjustments. |
| 48–76 | Original default 2012 start excludes August 2007. Its loader can drop symbols and request unbounded dates. Paper uses a contemporaneous capitalization screen on a wider universe. | Use all 65 repository names and nine repo ETFs plus SPY. Validate every input. Eligibility requires a full common trailing 252 sessions, so both models use identical stock sets each day. The fixed survivor list and current sector mapping limit historical inference. |
| 77–81 | Original closes at equality, although Eq. 16 uses strict inequalities. Section 5 also calls for invalid fits to be closed. | Long entry below −1.25, short entry above +1.25. Close long above −0.50, short below +0.75. At equality retain the previous state. Close rejected fits and require flat state before new entry. |
| 82–86 | Section 5, pp. 771–773. Equal stock allocations in active signals and beta hedges. | Retain 1/65 daily active stock targets. Sum hedge notionals by traded symbol. For PCA, estimate individual SPY slopes over the same regression window, a choice where §5.3 does not give a separate lookback. Apply a common gross ceiling of one at allocation in place of the paper’s leveraged sizing. |
| 87–92 | Original shared daily test trades at the close used for estimation and charges on target differences. Article assumes 10 bp round trip. | Baseline trades next close. Also evaluate same-close fills separately. Deduct 10 bp each side or 20 bp under stress on actual changes from drifted positions, including hedge rebalancing and liquidation. Solve iteratively for post-cost target dollars. Include cash carry with prior-session FRED DGS3MO yield converted by actual days / 365. Report excess returns, removing that cash benchmark daily. Adjusted closes include distributions. |
| 93–103 | Current position printout is outside this historical test. | Export history, trade durations, hedge targets, charges, stresses, performance and validation artifacts under research only. |

## PCA extension

Section 2.1, p. 764, Eqs. 8–9 and §5.3 p. 773. Daily, compute sample standard deviations and standardize trailing 252-session adjusted arithmetic returns. Diagonalize the sample correlation matrix and take the 15 largest eigenvalues’ eigenvectors. Divide each component by the corresponding stock standard deviation. Multiply the trailing raw return matrix by these columns to obtain eigenportfolio returns. Regress each stock with an intercept using the latest 60 or 120 rows of those same factors. QR projection avoids explicit inversion. Recompute each day with only information through that close. The PCA portfolio trades SPY, so returns and charges for fictitious eigenportfolio trades are never added.

## Reproduction and controls

From the repository root, Python 3.13 with numpy, pandas, yfinance, matplotlib and PyMuPDF. The CSV manifest identifies the actual price and rate files. Providers may revise adjusted prices. The loader uses the same bounded cash file as Run 1 when available and otherwise retrieves it from FRED. Data sources are [yfinance](https://github.com/ranaroussi/yfinance) and [DGS3MO](https://fred.stlouisfed.org/series/DGS3MO). No post-cutoff price observations enter the model.

```sh
d=research/avellaneda-lee-stat-arb
mkdir -p "$d/local"
curl -fsSL 'https://traders.berkeley.edu/papers/Statistical%20arbitrage%20in%20the%20US%20equities%20market.pdf' -o "$d/local/paper.pdf"
python -B "$d/passages.py"
python -B "$d/download.py"
python -B "$d/inputs.py"
OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 python -B "$d/signals.py"
python -B "$d/strategy.py"
python -B "$d/check.py"
MPLCONFIGDIR="$PWD/$d/local/mpl" python -B "$d/report.py"
```

The checker compares saved results with independently fitted sample dates, reconstructs baseline holdings from stock trades and hedge targets, checks daily cash and transaction costs, and recomputes monthly t, drawdown and Sharpe across all series. Price gaps and endpoint violations stop the run. The partial December enters daily returns and liquidation but is excluded from monthly t.
