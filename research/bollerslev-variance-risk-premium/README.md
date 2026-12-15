# Can the variance premium time SPY?

**Run 5 · DIES · Holdout closed** &nbsp; | &nbsp; December 14, 2026 · Toronto

The premium looks more like a gauge of fear than a dependable SPY timing signal. The 63-day model cut the worst drawdown from 51.91% to 42.47%, yet grew at 10.60% a year against SPY’s 10.84%. It lost money in all three required stress years. The curve increased mean squared forecast error by 3.39% on matched dates.

The [frozen plan](protocol.md) required positive stress-year returns after costs before testing the final 24 months. **December 15, 2024 through December 14, 2026 stayed sealed.** The last portfolio observation is 2024-12-13. This is a research result only. No orders were placed.

![The premium avoided part of the late 2008 selloff, then missed the spring 2020 rebound. Adding the curve hurt matched wealth in March 2020.](timing.png)

## What the paper tested

Bollerslev, Tauchen and Zhou, [*Expected Stock Returns and Variance Risk Premia* (2009)](https://public.econ.duke.edu/~get/wpapers/btz.pdf#page=17), describe “simple linear regressions of the S&P 500 excess returns on different sets of lagged predictor variables.” Their [equation 17](https://public.econ.duke.edu/~get/wpapers/btz.pdf#page=9) is

$$
\frac{1}{h}\sum_{j=1}^h r_{t+j}
= b_0(h)+b_1(h)\left(E_t^Q\left(\sigma_{r,t+1}^2\right)-\sigma_{r,t-1}^2\right)+u_{t+h,t}.
$$

[Equation 22](https://public.econ.duke.edu/~get/wpapers/btz.pdf#page=13) replaces the parenthesis with $VRP_t=IV_t-RV_t$. [Table 2](https://public.econ.duke.edu/~get/wpapers/btz.pdf#page=18) regresses the annualized average of the next $h$ monthly S&P 500 log excess returns on a constant and that month-end difference. The positive coefficient at three months means a larger premium predicted a higher subsequent excess return in their sample. The SPY allocation rule is a separate experiment.

### January 1990 through December 2007

| Months | N | Paper β | Daily β | Paper t | Daily t | Paper adj. R² | Daily adj. R² |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 215 | 0.39 | 0.388 | 1.76 | 1.44 | 1.07% | 0.90% |
| 3 | 213 | 0.47 | 0.421 | 2.86 | 2.22 | 6.82% | 4.56% |
| 6 | 210 | 0.30 | 0.289 | 2.15 | 1.86 | 5.42% | 4.51% |
| 9 | 207 | 0.17 | 0.166 | 1.36 | 1.25 | 2.30% | 1.89% |
| 12 | 204 | 0.12 | 0.134 | 1.00 | 1.19 | 1.23% | 1.40% |
| 15 | 201 | 0.11 | 0.111 | 0.94 | 1.11 | 1.00% | 0.97% |
| 18 | 198 | 0.06 | 0.093 | 0.56 | 0.98 | 0.05% | 0.69% |
| 24 | 192 | 0.01 | 0.056 | 0.11 | 0.65 | -0.50% | -0.02% |

[Published and daily estimates](paper_regressions.csv) · [Monthly observations](paper_months.csv) · [Source extraction](publication.json) · [Paper-period plan](paper_plan.md)

The quarterly sign and approximate size replicate. The [research rules](../RESEARCH.md) allow daily data. The paper’s main realized variance uses five-minute returns plus overnight moves. I squared daily S&P 500 price-index log changes in percentage points and summed within each month. Implied variance is the final VIX close squared divided by 12. Monthly targets use the log index return less the bill accrual, multiplied by 1,200. The reconstruction uses a Hodrick-style null estimate for overlapping targets. The data file also gives Newey–West t values.

The closest comparison is the authors’ [daily realized variance exercise in §3.2.1](https://public.econ.duke.edu/~get/wpapers/btz.pdf#page=25). They report quarterly t of 2.34 and R² of 4.45%. Our t is 2.22 and adjusted R² is 4.56%. [Table 1 checks](paper_means.csv) show where the samples differ. Mean implied variance was 33.24 versus their 33.23, while realized variance was 20.84 versus 14.93. Mean annualized excess return was 3.72% versus 6.44%. Switching the return series to the [S&P total return index](paper_total_return.csv) raised that mean to 5.83% and left the quarterly slope near 0.419. This is an approximation with daily data.

## Could the rule earn its keep?

| Model | From | Total | CAGR | Sharpe | Excess Sharpe | Worst drawdown | Monthly t | Sides |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Premium | 2008 | +451.75% | 10.60% | 0.668 | 0.601 | -42.47% | 3.10 | 18 |
| Hold SPY | 2008 | +472.48% | 10.84% | 0.616 | 0.557 | -51.91% | 3.00 | 2 |
| VIX level | 2008 | +331.59% | 9.01% | 0.541 | 0.481 | -52.58% | 2.60 | 4 |
| Matched premium | 2018 | +164.86% | 15.05% | 0.944 | 0.797 | -24.50% | 2.47 | 10 |
| Matched premium + curve | 2018 | +121.04% | 12.10% | 0.700 | 0.574 | -33.72% | 2.04 | 10 |
| Matched SPY | 2018 | +150.45% | 14.13% | 0.777 | 0.655 | -33.72% | 2.27 | 2 |

The primary forecast uses 63 trading sessions and 21 days of realized variance. The rule held SPY for 94.54% of sessions and went to cash 8 times. From the October 1, 2008 close through January 2, 2009 it earned -0.12% in cash against -19.25% in SPY. From April 1 through June 1, 2020 it earned -0.18% against +24.13%. It ended with 3.62% less wealth than holding SPY. [Every departure and re-entry](episodes.csv)

The monthly t of 3.10 tests the strategy’s own mean, including its equity exposure. The difference in mean monthly return versus SPY was -0.032 percentage points. A descriptive [paired bootstrap](paired_months.csv) places the 95% interval at -0.353 to +0.279 points. This uses 20,000 resamples of six-month circular blocks of complete months. It did not influence model selection or the lock decision.

Across all six long-history cases the premium forecast had **higher error than the expanding historical mean**. At 63/21 the expanding mean, VIX level and premium had mean squared errors of 1124.4, 1152.7 and 1217.1 in squared annual percentage points. Directional accuracy went from 73.6% for the mean to 72.1% for the premium. [Forecast benchmarks](benchmarks.csv) · [Forecast errors and tests](predictive_tests.csv)

### Three stress years

| Year | Premium | 2× premium costs | Hold SPY | Matched premium | With curve | 2× curve costs |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2008 | -21.41% | -21.72% | -36.29% | N/A | N/A | N/A |
| 2018 | -1.22% | -1.42% | -4.57% | -5.33% | -5.33% | -5.42% |
| 2020 | -4.84% | -5.03% | +18.33% | +29.84% | +8.35% | +7.71% |

Each row compounds the actual net returns of the continuing account in that year. Positions carry over. The shorter comparison starts in cash and first trades on January 2, 2018. The long-history model entered 2018 already invested. The nine-day index was unavailable in 2008, so no matched curve result exists for that year. [All annual cases and costs](crisis.csv)

### Horizon, variance and cost attacks

| Horizon | RV days | CAGR 10 bp | CAGR 20 bp | Sharpe 10 bp | Sharpe 20 bp | 2008 | 2018 | 2020 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 21 | 10 | 8.97% | 8.83% | 0.557 | 0.549 | -32.05% | -7.33% | +2.81% |
| 21 | 21 | 9.48% | 9.31% | 0.612 | 0.603 | -18.74% | -1.22% | -4.84% |
| 21 | 42 | 8.38% | 8.26% | 0.527 | 0.521 | -32.05% | -4.57% | -14.32% |
| 63 | 10 | 9.16% | 9.03% | 0.565 | 0.559 | -32.05% | -4.57% | +2.81% |
| 63 | 21 | 10.60% | 10.49% | 0.668 | 0.662 | -21.41% | -1.22% | -4.84% |
| 63 | 42 | 10.37% | 10.25% | 0.638 | 0.632 | -24.42% | -4.57% | -6.76% |

Both fee schedules produced positive growth across all six primary cases. The four neighboring windows of 19, 20, 22 and 23 sessions had Sharpes of 0.657, 0.657, 0.725, 0.725, all above half the selected Sharpe (0.334). The failures came from the stress years. The year columns use 10 bp per side. Of 89 [preregistered checks](checks.csv), 32 failed for the primary family and 16 for the extension. Several checks use the same returns. [All portfolios](development.csv) · [Holdout gate](gate.json)

## Does the curve help?

I used VIX3M minus VIX9D in volatility points. Both models used the **same** training dates, decision dates, target returns and costs. Training starts in October 2013, after [Cboe introduced its nine-day index](https://ir.cboe.com/news/news-details/2013/CBOE-Introduces-Short-Term-Volatility-Index-10-01-2013/default.aspx). Earlier backfilled observations are excluded. The first out-of-sample fill is in January 2018.

| Horizon | RV days | N | OOS R² | CW t | Holm p | Δ Sharpe | CAGR 10 bp | CAGR 20 bp |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 21 | 10 | 83 | -27.73% | -1.35 | 1.000 | -0.041 | 7.55% | 7.30% |
| 21 | 21 | 83 | +13.40% | +0.76 | 0.920 | +0.046 | 8.69% | 8.44% |
| 21 | 42 | 83 | -4.03% | +0.01 | 1.000 | -0.030 | 7.75% | 7.41% |
| 63 | 10 | 81 | -0.35% | +0.90 | 0.920 | -0.274 | 9.78% | 9.66% |
| 63 | 21 | 81 | -3.39% | -0.18 | 1.000 | -0.243 | 12.10% | 11.94% |
| 63 | 42 | 81 | +3.74% | +1.34 | 0.538 | +0.002 | 12.44% | 12.34% |

OOS R² is one minus augmented mean squared error divided by premium-only error. Positive values favor the curve. Only 2 of 6 cases improved on that measure. None met all three requirements of positive OOS R², a Holm-adjusted one-sided p below 0.05 and higher Sharpe. [Clark–West adjusted errors](https://www.kansascityfed.org/documents/5368/pdf-RWP05-05.pdf) use Bartlett standard errors with one or three monthly lags. The correction groups six tests per comparison. [In-sample regression](regressions.csv) gives a 63/21 spread slope of -0.666 and HAC t of -1.16.

For the 63/21 pair, 81 outcomes had matured by the cutoff. The curve changed 2 of 84 decisions. It lowered net Sharpe from 0.944 to 0.700 and annual growth from 15.05% to 12.10%. This short sample is especially sensitive to 2020.

| From close | To close | Premium asset | Premium net | Curve asset | Curve net | Curve minus premium |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2020-03-02 | 2020-04-01 | cash | -0.17% | SPY | -19.89% | -19.72 pp |
| 2020-09-01 | 2020-10-01 | SPY | -4.03% | cash | -0.19% | +3.84 pp |

Each interval starts just before the first differing trade and ends just after allocations agree again. It includes both sets of trading costs. The two gaps use different starting balances and cannot be added to get a cumulative return.

## What was known at each decision

1. Start the long training sample in April 1993. At month-end compute $VIX^2/12$ less 21 times the trailing mean of squared daily SPY simple returns in percentage points. This preserves the [copied rule](original.py) in monthly variance units. The earlier paper comparison uses calendar-month log returns.
2. Refit an expanding ordinary least squares regression with intercept on every month-end. A past signal at $s$ enters training once the model observes close $s+1+h$. The target is log adjusted SPY growth less log cash growth from the next close through the following $h$ sessions, times $25{,}200/h$. Require 36 completed observations. The first long test decision was in December 2007. A 63-day forecast is refreshed monthly, with a single position.
3. Buy SPY at the next close for a positive forecast. Otherwise earn cash. Mark the previous holding before changing position, and charge 5 bp fee plus 5 bp slippage per side. Stress doubles both components. Include entry and liquidation. Cash accrues using a prior-session [FRED DTB3](https://fred.stlouisfed.org/series/DTB3) quote, a 91-day bill, a 360-day discount basis and calendar gaps. The same starting cash and execution clock apply to holding SPY.
4. Sharpe uses daily net returns at 252 sessions. Excess Sharpe subtracts cash. Drawdown includes initial wealth. Monthly t uses 203 complete net months for the primary rule. The partial December 2024 contributes to daily returns only. Yahoo adjusted history and Treasury quotes are revised data. The later SPY study is a historical simulation with a rule developed after the publication sample.

[Source coverage for the paper](paper_inputs.csv) · [SPY, VIX, VIX9D, VIX3M and cash](dev_inputs.csv) · [Walk-forward fits](forecasts.csv) · [Closing allocations](decisions.csv) · [Net daily returns](daily_net.csv.gz) · [Trading costs](daily_cost.csv.gz) · [Monthly returns](monthly.csv)

## Reproduce and audit

Run from the repo root with Python, NumPy and pandas. The [offline check](verify.py) uses the [derived monthly inputs](design.csv.gz) and tracked ledgers. It needs no market-data connection.

```sh
python -B research/bollerslev-variance-risk-premium/verify.py
```

[Verification](validation.json) covers 8 published horizons, 4,200 independent monthly fits, 18 forecast comparisons, 68 accounts, 204 stress records including unavailable years and every lock condition. A [separate source replay](audit.py) rebuilt the training data from provider files and reconciled 199,576 [daily account entries](source_audit.csv) using shares and cash.

For a provider rebuild use a fresh checkout with the [recorded packages](requirements.txt) and curl. Daily provider snapshots and the paper stay in the ignored local directory. Provider revisions can change hashes and estimates. Compare the two input manifests to this review before interpreting any differences. All queries stop before the holdout.

```sh
set -e
d=research/bollerslev-variance-risk-premium
mkdir -p "$d/local"
curl -fsSL https://public.econ.duke.edu/~get/wpapers/btz.pdf -o "$d/local/btz.pdf"
for step in sources paper extension_data study attribution audit
do
    python -B "$d/$step.py"
done
python -B "$d/verify.py" > "$d/validation.json"
python -B "$d/chart.py"
python -B "$d/report.py"
```

## Decision

The stress rule required a positive return in each named year at both cost levels. This additional criterion was fixed before the walk-forward run. A milder loss than SPY still failed it. Full-history and locked statistics remain unavailable. The next experiment would compare timing with a passive SPY and cash mix whose weight is determined from past exposure only.

```text
BOLLERSLEV-VRP | DIES | SHARPE ALL / LOCKED N/A / N/A (pre-lock 0.67) | MAX DD -42.47% (pre-lock) | T-STAT 3.10 (pre-lock) | losses in 2008, 2018 and 2020 | NEXT TEST exposure-matched SPY
```
