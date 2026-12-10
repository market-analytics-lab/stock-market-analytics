# TSP-001 Fabian benchmark

**Provisional, retrospective.** From the May 1, 2008 close through the December 3, 2026 close, $100,000 grew to **$568,924** under constrained Fabian and **$748,315** under 100% C. Fabian reduced peak-to-trough drawdown from **51.50% to 18.92%**. The runner used 4,640 common valuation closes and started Fabian in G based on the completed warm-up weeks. Dates, parameters, retry rules, event windows, and metrics were frozen in commit `0c2d672751754a4db912b6fb6e6e5998529bef11` before the comparison. [Frozen protocol](tsp-001-protocol.md)

| Strategy | Terminal value | CAGR | Max drawdown | Longest drawdown, days | Annualized volatility | Sharpe vs G | Sortino vs G | Average C exposure |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 100% C | $748,315 | 11.43% | −51.50% | 1,004 | 19.85% | 0.514 | 0.716 | 100.00% |
| 100% G | $164,595 | 2.72% | 0.00% | 0 | 0.14% | — | — | 0.00% |
| Static 80/20 | $631,571 | 10.42% | −40.73% | 994 | 16.45% | 0.527 | 0.732 | 86.05% |
| Static 60/40 | $514,827 | 9.21% | −29.92% | 959 | 13.22% | 0.535 | 0.742 | 70.84% |
| Fabian, constrained | $568,924 | 9.80% | −18.92% | 690 | 11.74% | 0.633 | 0.868 | 76.97% |
| Fabian, uncapped | $563,549 | 9.75% | −18.92% | 690 | 11.75% | 0.628 | 0.861 | 77.19% |

The static mixes use initial weights and drift. Their time with positive C exposure is 100%. For binary Fabian, time in C equals its average C exposure. Risk ratios use matched G returns as the reference, so the 100% G ratios are undefined. CAGR uses elapsed years, drawdown duration includes any unfinished recovery, and volatility scales the observed valuation intervals by √252. The irregular May 2022 gap is a single valuation interval. Annual returns flag the partial first and last years.

![Equity curves on a log scale and drawdown curves for the six TSP-001 portfolios](research/tsp-001/equity_and_drawdown.png)

## What the transfer limit changed

The capped portfolio had 69 submissions and 68 fills, including 34 exits, 34 reentries, and two G-only exits after both unrestricted slots were used. The uncapped portfolio submitted and filled 68 requests. Neither history produced a blackout block, supersession, or out-of-window request. The runs used the same blackout rules.

One April 2018 reentry was rejected. The uncapped model posted the April 13 signal on April 16. The capped model retried the still-active signal on May 1 and posted that day. This was 18 calendar days and 12 TSP valuation sessions after the signal. The capped case stayed in G while C declined between the two fills. It ended **$5,374.90 higher**, approximately **0.95%** of uncapped terminal wealth, with identical maximum drawdown and one different fill date. The median signal-to-post lag was one valuation session and three calendar days in both runs. One binding reentry provides little evidence for the expected impact of the cap in other periods.

For constrained Fabian, gross defensive avoided losses were **$1.467 million** and gross missed gains were **$1.624 million** when measured against investing the same prior-close G capital in C over each marked interval. These sum opposing interval dollar differences at changing portfolio sizes. They are useful for attribution and should not be subtracted from terminal wealth. [Transaction ledger](research/tsp-001/transactions.csv) · [Machine-readable performance](research/tsp-001/performance.json)

## Drawdowns and recoveries

Returns and maximum drawdowns below are measured within each frozen window. Drawdown peaks reset to the first observed close in each window. The event ledger lists signal dates, execution lags, and subsequent C/G returns through the next fill or the evaluation end.

| Window | Fabian return / drawdown | 100% C return / drawdown | Constrained exits / reentries | What drove the result |
| --- | ---: | ---: | ---: | --- |
| 2008 crisis and early recovery | +20.66% / −6.92% | −17.39% / −51.50% | 1 / 2 | Fabian began in G. The May 27, 2008 exit avoided holding C through much of the crisis. C fell another ~30% from that fill to the June 1, 2009 reentry. |
| 2011 | −1.37% / −11.35% | +0.97% / −18.66% | 3 / 3 | The August 1 exit helped limit the drawdown. The late-October reentry and November exit interrupted exposure during the recovery. |
| 2015–2016 | −1.45% / −15.42% | +13.67% / −12.91% | 6 / 6 | C lost ~9.9% from the August 17 reentry to the August 24 exit, then gained ~9.8% before the October 26 reentry. Repeated crossings compounded the whipsaw. |
| Late 2018 to June 2019 | −10.02% / −12.33% | +2.50% / −19.25% | 5 / 5 | A November 19 exit lowered exposure during the late-2018 selloff. C still gained ~3.8% across the full defensive interval before February 19 reentry. |
| 2020 | +13.61% / −12.71% | +17.31% / −33.83% | 2 / 2 | The March 2 exit avoided much of the plunge. The June 1 reentry came after the first stretch of the rebound. |
| 2022 bear market and 2023 recovery | +1.94% / −13.31% | +2.71% / −24.49% | 6 / 6 | C fell ~8.4% from the April 11 exit to the December 5 reentry. A second December exit and several 2023 crossings reduced recovery participation. |

The baseline was effective at reducing exposure during some extended declines. It was vulnerable to rapid reversals and repeated weekly crossings. The unusually favorable initial defensive state before the 2008 crisis matters when interpreting the full-period drawdown comparison. Its higher in-sample Sharpe and Sortino coexist with lower compounded wealth than both 100% C and the static 80/20 mix. The event windows provide descriptive evidence and are not independent tests of timing skill. [Event metrics](research/tsp-001/event_metrics.csv) · [Event actions](research/tsp-001/event_actions.csv)

## Data and foundation verification

- The direct official TSP price endpoint returned a Cloud policy denial. The original hash-pinned mirror still has 5,869 paired daily C/G dates, with all 5,829 overlapping values equal to a second archived TSP export. The benchmark uses published fund prices and no proxy fills. The two archives share the same underlying official origin, so this comparison validates consistency across copies. [TSP official CSV](https://www.tsp.gov/data/fund-price-history.csv) · [Pinned mirror](https://github.com/CAshad0w/tsp-share-price-history/blob/6d5215118ab0adadce4de31aea0cda4b7347bc81/data/tsp-share-price-history.csv) · [Backtest data provenance](tsp-backtest.md)
- The exact regulation text and April 2008 rule were checked via pinned GitHub transcriptions of the government text when direct eCFR, Federal Register and GovInfo access returned policy denials. The 2008 rule established the posting-month two-transfer cap effective May 1, 2008. The 2022 rule and CFR text support ordinary before-noon same-day posting, next-session posting at noon or later, and posting-date prices. The transaction system may also experience exceptions that are outside the benchmark. [Current § 1601.32 transcript](https://github.com/lexifina/united-states-cfr-law/blob/31dff609db30dbbb27f5b0931535f2f83774af30/title-05-part-1601/sec-0032.md) · [2008 Federal Register transcript](https://github.com/lexifina/united-states-federal-register-law/blob/849aa664b19815e3d7c23363cd3b3f8e39c3a93b/federal-register/2008/e8-8957.md) · [2022 Federal Register transcript](https://github.com/lexifina/united-states-federal-register-law/blob/849aa664b19815e3d7c23363cd3b3f8e39c3a93b/federal-register/2022/2022-10875.md)
- The FRTIB's May 2 announcement says the overall transition started May 16 and suspension of investment changes started May 26. The June minutes report a June 1 go-live and that May valuation ended May 26. They confirm that C and other market funds were unpriced on the last two market sessions in May while assets remained invested. The model records May 26 valuation and disables processing and submissions that full date through May 31. It assumes normal processing from June 1 at 09:00 Eastern for any retry. The cited documents do not establish the exact intraday access hours on those boundary days. The historical Fabian ledger had no signal or fill in this blackout. [FRTIB May 2 release](https://github.com/frtib/frtib.gov/blob/a6f9f84e50b220a99f4473dfb28d14a13c1e5b0b/_pdf/reading-room/PressRel/PR_2022-05-02_PlannedDownTime.pdf) · [FRTIB June minutes, pp. 2 and 4](https://github.com/frtib/frtib.gov/blob/a6f9f84e50b220a99f4473dfb28d14a13c1e5b0b/_meeting_minutes/2022/2022June.pdf) · [June board presentation](https://github.com/frtib/frtib.gov/blob/a6f9f84e50b220a99f4473dfb28d14a13c1e5b0b/pdf/minutes/2022/June/Att1-Converge-Update-June2022.pdf)
- In the main window, 4,678 XNYS sessions less 19 October federal holidays, 17 Veterans Day observances, and the two transition omissions yield the 4,640 observed TSP valuation dates. There are 4,639 modeled processing dates. Both archives price the Friday preceding a Saturday Veterans Day. Dates and the independent calendar hash are in the manifest. The calendar reconciliation is an ordinary-processing model, since historical TSP channel uptime and each market-data release timestamp are unavailable. The SPX publication +30-minute rule is explicit and the archive may contain revised observations. [Performance manifest](research/tsp-001/performance.json)
- The causal calculation matched all 71 dated and directional crossings of the repository's existing default Fabian implementation over the registered warm-up and evaluation input, including 68 evaluation signals. Regression tests cover early closes, holiday-shortened weeks, missing observations, supersession, next-month reconsideration, and delayed posting. Each historical terminal value was also checked independently by compounding fund price ratios between posting dates. [Weekly signal ledger](research/tsp-001/signals.csv) · [Daily equity and drawdown data](research/tsp-001/daily_equity.csv.gz)

## Reproduce

Install the two research dependencies in a Python 3.12 environment with an IANA time-zone database using `python3 -m pip install -r tsp_backtest/tsp-001-requirements.txt`. From the repository root, the following command regenerates the artifacts in a new directory.

```sh
python3 -m tsp_backtest.tsp001 --output downloads/tsp-001
```

Use `--cg-source` with the exact original pinned CSV bytes for an offline reproduction. The runner checks both fund and SPX input hashes, reconciles calendars, calculates the strategies, and writes [annual returns](research/tsp-001/calendar_year_returns.csv), ledgers, metrics, daily equity, and the chart. Causal and arithmetic regression tests run with `python3 -m unittest discover -s tests -v`.

The next assignment is **TSP-002**, one preregistered exit change with Fabian reentry held fixed. Use this frozen baseline to measure incremental terminal wealth, protection during sustained declines, and the cost of whipsaws under the same posting rules. Preserve an untouched forward window.
