# Appendix A and data audit

The [desk report](README.md) covers the final portfolios. The [protocol](protocol.md) records the choices made before screening. The [original skill](SKILL.md) describes the upstream tool and its limitations.

## Paper and implementation

Kakushadze, [101 Formulaic Alphas, Appendix A](https://arxiv.org/pdf/1601.00991#page=8), is the formula source. The [copied formula file](_formulas.py) remains unchanged. Its attribution and rights notice apply. The [original runner](original.py), skill and original parser were copied in [8901e9d](https://github.com/osmondtoprak/quant-strategies/commit/8901e9d291fa801331860c25796376407dccce60). The research parser is [alphas.py](alphas.py).

| Component | Research implementation | Consequence |
|---|---|---|
| Parsing | Preserve the upstream tokenizer, precedence, grouping, negative powers and conditionals. Compile all formulas and hash each expression. | Every normalized formula can be traced to its PDF page and fields in [formula_audit.csv](formula_audit.csv). |
| Rolling operations | Floor fractional windows. Require complete windows. Use sample standard deviations and linearly increasing decay weights. Use oldest-to-newest one-based extrema indices, first occurrence on ties. | Percentile ranks use average ties. A numeric second operand for min or max means a rolling window. |
| Correlation | Center complete windows explicitly and use a normalized dot product. Assign zero to complete constant windows, preserving missing windows. Process long rolling arrays in blocks. | Avoid cancellation in near-constant inputs. This is one convention for the undefined constant case. |
| Volume | Compute average daily dollar volume from split-adjusted close times reported share volume as in the [variable definitions](https://arxiv.org/pdf/1601.00991#page=15). Keep the separate volume field in shares. | The upstream default uses share ADV. Literal comparisons can be nearly constant, especially alpha 7. Flat cross sections have no IC or trade. |
| VWAP | Dependency detection prevents all VWAP references in the final portfolios. The research copy requires explicit input for those formulas. | Use OHLC4 and typical price for separate proxy screens. [Cboe Equity EOD Summary](https://datashop.cboe.com/equity-eod-summary) has paid historical per-symbol data. [Free market volume](https://www.cboe.com/markets/us/equities/market-statistics/historical-market-volume) aggregates venues. Daily OHLCV cannot identify the true within-day VWAP. |
| Industry neutralization | Use the sector, industry or subindustry field named by each expression and subtract each daily group mean. | Current group labels are static. Single-member groups have a zero residual when observed. |
| Capitalization | For alpha 56 alone, use a previous-session as-of share estimate times price. Collapse multiple observations per date by median. Align share counts to development splits and carry for up to 180 calendar days before lagging. | Incomplete histories and later revisions are possible. Missing shares stay missing. Vendor back-adjustments, including splits beyond the sample, can affect historical estimates. No locked cap lookup was required. |
| Evaluation | Replace the one-year snapshot with a daily panel, annual filters, deterministic pruning and a costed portfolio. | Statistical IC measures association with subsequent stock return ranks. Only simulated trades and portfolio returns have transaction costs. |

## Ten independent translations

The [audit code](audit_parser.py) verifies the PDF hash, extracts all expressions and compares them with the repository strings. It then draws ten IDs without replacement with Python Random seed 20261212. Each was translated by hand with basic pandas and NumPy operations without invoking parser functions. We compared every stock and date including missing masks over the last 504 development sessions of the smaller universe. For formulas requiring VWAP, both paths received identical OHLC4 inputs. This tests syntax and operator agreement, with no claim of recovering intraday VWAP or a proprietary execution model.

| ID | Independent construction checked |
|---|---|
| 13 | Rolling covariance of cross-sectional price and volume ranks with the outer rank reversed |
| 21 | Nested moving-average bounds, the in-band volume branch and inequality directions |
| 35 | Product of the volume rank and complemented price-range and return time ranks |
| 37 | Long rolling correlation of a lagged opening spread with price and the contemporaneous spread rank |
| 39 | Interaction of price change, linearly decayed volume ratio and a trailing return sum |
| 63 | Difference between two decayed ranks, with industry demeaning in the price branch |
| 70 | Sign outside a power of a rank, using an industry-neutral input to the exponent |
| 82 | Negative elementwise minimum with sector-neutral volume |
| 83 | Lagged relative range, repeated volume rank and the intraday price denominator |
| 89 | Difference of two time ranks with lagged changes of an industry residual |

See [value counts and maximum errors](manual_checks.csv). All direct definitions, windows and comparison tolerances are in the audit code. Checking ten independent interpretations does not prove every interpretation in the wider set.

## Sample and bias

- Prices, daily share volume, outstanding-share observations and split history came from free yfinance endpoints. The [membership file](members.csv) uses the repo list and the static [S&P directory](https://en.wikipedia.org/wiki/List_of_S%26P_500_companies) with [GICS grouping metadata](https://en.wikipedia.org/wiki/Global_Industry_Classification_Standard). These supply reference labels only. The directory is the same December 12, 2026 snapshot as [Run 2](../aqr-betting-against-beta/AUDIT.md). Separate listed share classes remain separate.
- [Development coverage](dev_coverage.csv) includes all repo securities and prices for 498 of 503 S&P securities. FDXF, HONA, Q, SNDK and VYLR have no development bars. Among priced names, MRSH, SKYD, VMRK and XYZ lack usable share histories. [Locked coverage](locked_coverage.csv) includes all 503 as histories become available. No price gaps after listing were observed in the respective sample calendars. Data hashes are local pickle digests, which can vary with software versions.
- Use adjusted daily closes and apply their adjustment ratio to open, high and low. This is a current-vintage, static-membership backtest. Historical bankruptcies, ticker identity, historical sector composition and delisting payoffs cannot be recovered from current labels. The holdout was chronologically sealed for prices, while the requested current roster itself embeds later selection.
- Warmup starts in 2011. Development starts in 2013 so long windows can form. Short histories enter as inputs become available. Eligibility is applied to the final daily formula values. Input-level cross-sectional operations use the data available to each expression. The first trading signal can come from the end of warmup. The last usable IC date moves earlier as its forward horizon grows.
- Positive-day shares exclude undefined IC days. The fixed annual denominator includes missing years as misses. The pooled daily IC sets the priority for correlation pruning. Correlation means the average of daily cross-sectional Spearman correlations over pairwise-valid stocks. The test uses positive correlation strictly greater than 0.70. Signal values for the blend are standardized daily ranks. Available coefficients are renormalized by security.
- Tail size rounds down. A static symbol hash breaks final ties. Missing trading volume prevents turnover in a held name and the liquid positions on that side are resized. Closing fills mark the existing book through the close before rebalancing. Next-open fills mark old holdings through the opening gap, then apply the intraday move to new holdings. The same-close case is a timing diagnostic. The ledger solves for target size after costs. Annualized turnover and charges multiply their respective daily means by 252.
- Development tests flatten at their own end. In the final continuous ledger the last development close rebalances normally, so its return can differ from the earlier standalone liquidation. Lock membership begins on the next session. Both portfolios and cost schedules were evaluated in one pass. The final session liquidates. See [the frozen settings](frozen.json), [boundary targets for repo stocks](repo65_boundary.csv), [S&P boundary targets](sp500_boundary.csv) and [timestamps](evaluation.json). No strategy is promoted and no trading system is connected.

## Verification

The following commands use only the published research files. They check source hashes, annual aggregation, every filter, correlation exclusions, transaction-cost identities, daily statistics, complete-month t-statistics and verdict logic. The second and third commands regenerate the report and chart.

```sh
d=research/worldquant-101-alphas
python -B "$d/review.py"
python -B "$d/report.py"
python -B "$d/plot.py"
```

Use the [recorded package versions](frozen.json) and Matplotlib for the figure. The verification uses the stored correlations and does not independently reconstruct raw stock ranks from market prices. The pre-lock [cash and share audit](verify_dev.py) performs those spot checks, truncates inputs to verify causality and independently prices every development rebalance using a bisection solver.

### Development reconstruction

For a separate data vintage, start from a clean research copy with the original membership file. Download the paper into the ignored local directory and install PyMuPDF in the working environment. From the repository root, the development pipeline is as follows.

```sh
d=research/worldquant-101-alphas
mkdir -p "$d/local"
curl -fsSL https://arxiv.org/pdf/1601.00991 -o "$d/local/source.pdf"
for step in fetch shares actions coverage audit_parser screen blend verify_dev
do
    python -B "$d/$step.py" || exit 1
done
```

Raw inputs and the paper stay local. A new vintage can differ from the original. The historical sequence was [protocol](protocol.md), the development pipeline, then [terminal.py](terminal.py) in freeze mode, publication of the freeze and exactly one evaluation. Existing results and exclusive markers prevent a second terminal run in this study. A future strategy needs its own untouched test sample.
