# What changes when membership changes?
[Research note](README.md) · [Paired differences and intervals](selection.csv) · [Coverage at each date](membership_coverage.csv)

A positive difference would support inflation. **Both fixed lists performed worse than the corresponding reconstructed book.** These estimates are conditional on the available names and the explicit comparison rules. Exact survivorship bias remains unidentified.

## Matched development period

| Fixed list compared with… | Fixed CAGR | Control CAGR | Gap in pp | Δ Sharpe | Complete-month gap in pp | 95% interval in pp |
|---|---:|---:|---:|---:|---:|---:|
| Repo 65 · after latest admission | -4.37% | -2.75% | -1.62 | -0.102 | -1.63 | [-3.28, -0.16] |
| Repo 65 · prior spells restored | -4.37% | -2.83% | -1.53 | -0.096 | -1.54 | [-3.21, -0.08] |
| Repo 65 · known replacements | -4.37% | -2.73% | -1.63 | -0.104 | -1.64 | [-3.26, -0.12] |
| S&P · after latest admission | -3.05% | -2.15% | -0.91 | -0.074 | -0.90 | [-2.18, +0.32] |
| S&P · prior spells restored | -3.05% | -2.08% | -0.97 | -0.079 | -0.96 | [-2.24, +0.24] |
| S&P · reversed change log | -3.05% | -0.25% | -2.80 | -0.206 | -2.79 | [-4.69, -1.01] |
| S&P · dated current names only | -3.05% | -2.06% | -0.99 | -0.082 | -0.98 | [-2.21, +0.18] |
| S&P · dated with former quotes | -3.05% | -0.20% | -2.85 | -0.209 | -2.84 | [-4.67, -1.12] |
| S&P · dated with archives | -3.05% | +0.22% | -3.28 | -0.238 | -3.27 | [-5.16, -1.41] |
| S&P · archives, direct symbols only | -3.05% | +0.11% | -3.17 | -0.232 | -3.16 | [-5.13, -1.26] |

Each gap subtracts the control's net CAGR from the corresponding fixed-list CAGR. Calendar-day CAGRs and daily Sharpes use all dates including the final partial month. The final columns use only the 142 complete months, annualizing the mean log growth of each leg of the comparison. [Selection code](selection.py) uses 10,000 paired circular moving-block draws with 12-month blocks and seed 20261213. The intervals are the 2.5th and 97.5th percentiles. They quantify variation over these months. They cannot account for unobserved failures, future list construction, uncertain company identities or archive selection.

## Repo 65

The [original universe file](https://github.com/Carm1ne6/quant-strategies/blob/8290b840d761504c8601e574ca612b58b8197ede/strategies/_lib/universes.py#L1-L16) enumerates stocks by sector. It supplies no historical inclusion rule. A later S&P entrant is replaced until its admission by the company it displaced, where that company can be identified and priced. This is an explicit counterfactual and does not reconstruct an undocumented historical repo portfolio. For AVGO the old LSI Corporation series was unavailable. A later unrelated issuer using LSI would give a false match, so that membership slot stays vacant.

| Current name | Admission | Earlier name | Priced | Contribution to fixed − control in pp |
|---|---|---|---|---:|
| AMD | 2017-03-20 | URBN | Yes | -0.558 |
| AVGO | 2014-05-08 | LSI | No | -0.141 |
| META | 2013-12-23 | TER | Yes | -0.078 |
| TSLA | 2020-12-21 | AIV | Yes | -0.855 |

Each contribution is a Shapley value, averaging how the net CAGR gap changes across all 24 orders in which the replacements can be applied. This allocates the effect of reranking the other stocks too. Keeping AVGO in place and changing only the resolved predecessors gives **-1.48 pp**. See [switches](slot_combinations.csv), [contributions](slot_effects.csv) and [omissions](omissions.csv).

## S&P membership and missing exits

The [current directory](roster.csv) and [event log](events.csv) are independent of the daily market inputs. Of 277 former symbols outside the current directory, 168 had no pre-lock bars under their former tickers. An old ticker returning quotes can still refer to another issuer. See [raw coverage](removed_coverage.csv), [identity references](identity.csv), [accepted and rejected spells](former_spells.csv) and [the associated rules](universes.py).

A second reconstruction starts each year from [dated lists](https://github.com/shardul0701/SP500-Survivorship-bias-data-2004-2026) and applies recorded changes through each formation. These community snapshots can share upstream material with the event log. They are incomplete and can contain backfilled symbols. [Source IDs](reference.csv), [membership counts](reference_counts.csv) and [proxy assignments](reference_aliases.csv) preserve the evidence. The direct-symbol version skips alternate ticker assignments, retaining class punctuation normalization and identity exclusions. No price observations come from the membership lists.

Free [2020](https://www.kaggle.com/datasets/jacksoncrow/stock-market-dataset/versions/2) and [2021](https://www.kaggle.com/datasets/sheepb/stock-market-dataset-20002021/versions/1) daily archives explicitly document yfinance. The study uses a single vintage per added name. It requires uninterrupted daily price coverage from the first observation through the potential exit, plus a tradable terminal observation. This strict filter introduces its own selection effect. Files stop too early to cover the 2023 failures of SIVB and SBNY. No zero return or guessed recovery replaces an absent delisting. The [rejected file](archive_rejected.csv) had one observation per company-month. An additional [GitHub ZIP](https://github.com/DreamSoul-AI/Data-Collection/tree/f4abc70e400e1c6d8279fae1b6181f0cbe53dae5) contained no former-symbol match.

| Matched end | Added names with weights | Member-months priced | Fixed CAGR | Dated CAGR | Gap in pp | Alternate vintage Δ in bp |
|---|---:|---:|---:|---:|---:|---:|
| 2020-03-31 | 63 | 90.1% | +3.69% | +6.99% | -3.30 | +0.59 |
| 2021-07-30 | 55 | 90.0% | -0.32% | +2.17% | -2.49 | -0.55 |
| 2024-12-11 | 20 | 87.3% | -3.05% | +0.22% | -3.28 | -0.42 |

At the full development endpoint an average 439.2 of 503.1 reference members had prices at formation. An average 432.0 passed the full eligibility screen. The reconstructed book still had a t-statistic of 0.38 and 116/142 realized beta breaches. Matching dates and charging final liquidation on every book keeps shorter windows comparable. [Details](archive_comparison.csv) · [monthly returns](archive_monthly.csv) · [eligible names](archive_used.csv) · [exclusions](archive_decisions.csv).

The 20 overlap checks all had daily-return correlation at least 0.9957. A few individual dates differed materially, so an additional check replaces each interchangeable vintage with the other one on the same names. The largest absolute change in net CAGR across endpoints was 0.59 bp. [Revisions](revisions.csv) · [vintage checks](vintage_effects.csv).

First Republic is an example where missing a failed firm can hurt a long-short factor. In the dated book the FRCB proxy was short when it fell. Including that history changed annualized performance by +0.115 pp relative to dropping it entirely. The simulation delayed the trade pending positive volume. Actual stock borrow and the ability to add shorts after a suspension are unknown. This is a sensitivity check, with no inference for other failed banks. [Bank ledger](bank_exit.csv) · [omissions](omissions.csv).
