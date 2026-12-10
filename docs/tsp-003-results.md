# TSP-003 earlier Fabian reentry

**Decision — reject daily reentry as a replacement for original Fabian.** Under TSP limits, the daily rule posted 34 accelerated entries and slightly reduced peak drawdown. It ended **$15,607 (2.74%) behind** original Fabian, improved only **2 of 17** annual starts, and increased whipsaws and monthly-cap rejections. The frozen experiment used $100,000 and 4,640 common valuation closes from 2008-05-01 through 2026-12-03. The protocol was committed at `3a5c0e5b9b8aeb24da5803833e836bcc7f517d48` before evaluation. [Protocol](tsp-003-protocol.md)

| Strategy | Terminal wealth | CAGR | Maximum drawdown | Longest drawdown | Sharpe / Sortino vs G | Average C exposure |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original Fabian, constrained | $568,924 | 9.80% | −18.92% | 690 days | 0.633 / 0.868 | 76.97% |
| Original Fabian, uncapped | $563,549 | 9.75% | −18.92% | 690 days | 0.628 / 0.861 | 77.19% |
| Daily reentry, constrained | $553,317 | 9.64% | −17.10% | 765 days | 0.604 / 0.821 | 79.48% |
| Daily reentry, uncapped | $546,474 | 9.57% | −18.59% | 760 days | 0.598 / 0.811 | 79.91% |
| TSP-002 two-week exit, constrained | $509,330 | 9.15% | −24.47% | 1,106 days | 0.549 / 0.743 | 80.71% |
| TSP-002 two-week exit, uncapped | $509,330 | 9.15% | −24.47% | 1,106 days | 0.549 / 0.743 | 80.71% |
| 100% C | $748,315 | 11.43% | −51.50% | 1,004 days | 0.514 / 0.716 | 100.00% |
| 100% G | $164,595 | 2.72% | 0.00% | 0 days | — | 0.00% |
| Static initial 80/20 | $631,571 | 10.42% | −40.73% | 994 days | 0.527 / 0.732 | 86.05% |
| Static initial 60/40 | $514,827 | 9.21% | −29.92% | 959 days | 0.535 / 0.742 | 70.84% |
| Quarterly exposure-matched C/G | $573,554 | 9.85% | −42.36% | 970 days | 0.517 / 0.719 | 79.20% |

The passive comparator targeted 79% C quarterly, selected retrospectively by rounding constrained daily reentry's realized full-period exposure. It made 74 reallocations and realized 79.20% C exposure, 0.29 percentage points below the experimental strategy. Daily reentry had a shallower drawdown and compounded less wealth than this control. Both Fabian rules began in G after warm-up. Sharpe and Sortino measure returns in excess of the matched G return. [Machine-readable performance and risk metrics](research/tsp-003/performance.json)

![Equity and drawdown curves for original and daily Fabian, the rejected two-week exit, C buy-and-hold, and quarterly exposure-matched C/G](research/tsp-003/equity_and_drawdown.png)

## Reentry outcomes and execution

In the constrained run, **34 of 37 daily entry signals posted while original Fabian was still defensive**. Of those, 33 had an observed subsequent original C fill. The median uncensored lead was **six calendar days, three XNYS sessions, and three TSP valuation intervals**. Across the 34 intervals of additional C exposure immediately after those entries, 22 beat the original portfolio. The paired relative return across the intervals compounded to **−0.40%**. The comparison stops at the earlier of the original C fill, the experimental G fill, and the end of the sample. This leaves later cap and reentry effects to the full-path attribution.

Seven accelerated entries were unsuccessful under the frozen definition, each leading to an additional posted weekly exit before original Fabian's next weekly buy signal. The full ledger includes failed, blocked, unchanged and delayed executions. Among the 34 original weekly reentry signals, 26 were already covered by a daily entry, five posted on the same date in both runs, one posted on a different date, and two had no matched experimental fill or prior C position on the original posting date. [Per-signal reentry attribution](research/tsp-003/reentry_attribution.csv)

| Constrained execution and defensive diagnostics | Original | Daily reentry |
| --- | ---: | ---: |
| Exits / reentries posted | 34 / 34 | 40 / 41 |
| Attempts / fills | 69 / 68 | 86 / 81 |
| Monthly-cap rejections / reset retries | 1 / 1 | 3 / 1 |
| G-only exits after both unrestricted slots | 2 | 7 |
| Blackout blocks / supersessions | 0 / 0 | 0 / 0 |
| Short defensive round trips, at most 35 calendar days | 21 | 29 |
| Adverse whipsaws | 19 | 23 |
| Summed opportunity cost of adverse whipsaws | $118,336 | $132,442 |
| Gross defensive losses avoided | $1,467,235 | $1,376,713 |
| Gross gains missed while defensive | $1,623,555 | $1,550,980 |
| Median / maximum signal-to-post lag | 1 / 12 TSP intervals | 1 / 10 TSP intervals |

All 34 accelerated fills used an unrestricted slot. The accelerated entries posted December 17, 2015, February 1, 2022, and March 17, 2023 preceded later same-month rejections on December 24, February 17, and March 21, respectively. With other posted moves held fixed, omitting one of those prior counted slots would make a slot available for its later request. The first two rejected targets were invalidated by subsequent weekly exits before a new request could be made. The March 2023 signal was retried after the reset and posted April 3, after original Fabian's March 27 entry. The uncapped daily strategy also trailed its corresponding original baseline by **$17,075**. [Transaction ledger](research/tsp-003/transactions.csv) · [Whipsaw ledger](research/tsp-003/whipsaw_round_trips.csv)

## Timing gains and losses

- On **June 28, 2011**, a daily signal posted before original Fabian's July 5 fill. The extra C exposure added **3.16%** relative wealth over that interval.
- On **March 3, 2020**, the experiment bought early and then returned to G on March 9. It lost **8.53%** relative to original Fabian over that false recovery. The original weekly reentry posted June 1.
- On **August 17, 2022**, another early recovery failed. The experiment returned to G on August 22 and lost **3.19%** relative wealth during that stint.

Across all disjoint exposure runs, the experiment's full paired log wealth difference of **−0.0278** comprised **−0.0135** while only the daily strategy held C and **−0.0143** while only original Fabian held C. Identical exposure contributed effectively zero. Removing the strongest of the six event contributions, 2015–2016, left **−0.0620** in paired log wealth. Removing the strongest individual exposure run, June 28 through July 5, 2011, left **−0.0589**. The two largest losses came from the 2022–2023 and 2020 windows, with log contributions of **−0.0641** and **−0.0551**. Intervals outside the six windows contributed **+0.0609**. These are arithmetic concentration diagnostics on the frozen path. [Exposure attribution](research/tsp-003/exposure_attribution.csv) · [Event wealth contributions](research/tsp-003/event_wealth_attribution.csv)

## Frozen event windows and annual starts

| Historical window | Original constrained return / drawdown | Daily constrained return / drawdown |
| --- | ---: | ---: |
| 2008 crisis and early recovery | +20.66% / −6.92% | +20.66% / −6.92% |
| 2011 | −1.37% / −11.35% | +1.05% / −10.83% |
| 2015–2016 | −1.45% / −15.42% | +1.97% / −14.23% |
| Late 2018 to June 2019 | −10.02% / −12.33% | −12.50% / −16.98% |
| 2020 | +13.61% / −12.71% | +7.52% / −17.00% |
| 2022 bear market and 2023 recovery | +1.94% / −13.31% | −4.39% / −16.99% |

Daily reentry won the 2024 and 2025 annual starts and trailed on the other 15. With each window rebased to $100,000, the best annual start was 2024 at **+$3,258** and the worst was 2016 at **−$42,283** relative to the original strategy. Each window carried the actual simulated holdings, pending requests and posting-month state, and all shared the December 2026 endpoint. [Event metrics](research/tsp-003/event_metrics.csv) · [Event actions](research/tsp-003/event_actions.csv) · [Start-date sensitivity](research/tsp-003/start_date_sensitivity.csv) · [Calendar-year returns](research/tsp-003/calendar_year_returns.csv)

The annualized paired log-return difference was **−0.15 percentage points**, with a **95% circular block-bootstrap interval of −1.73 to +1.25 points**. Of 10,000 resamples of paired 63-valuation blocks, 44.42% favored the experiment. The interval describes uncertainty conditional on the historical return paths and block design. It does not simulate new indicator, order, or execution paths, and the reused historical sample does not establish a future effect. The frozen rejection follows from lower wealth, weaker results across starts, and drawdown improvement of only 1.82 points.

## Reproduction and forward freeze

The signal engine retains each observation's available SMA and resolves completed-week rules before the daily crossing. Below-SMA weekly closes can reverse earlier daily entries even when the original weekly portfolio stayed defensive. All 11 terminal values were checked by independently compounding public C/G share-price ratios between fills. TSP-001 and TSP-002 each reproduced byte for byte. No website signal code changed. The inherited cross-checked price snapshots, modeled 30-minute SPX publication lag, ordinary posting rules and 2022 blackout assumptions remain provisional. [Data and calendar limitations](tsp-001-results.md#data-and-foundation-verification) · [Daily observations](research/tsp-003/signals.csv) · [Full equity data](research/tsp-003/daily_equity.csv.gz)

Install the existing `tsp_backtest/tsp-001-requirements.txt` dependencies and use a new output directory.

```sh
python3 -m tsp_backtest.tsp003 --output downloads/tsp-003
```

For offline reproduction, pass the exact pinned raw C/G CSV with `--cg-source`. The runner checks the historical input hashes and comparator results. The TSP-003 forward comparison is frozen for **2027–2030**, using timestamped observations and scoring only returns earned inside that forward window. The TSP-002 comparison retains its 2027–2029 schedule.

The next assignment is **TSP-004**, one preregistered graduated C/G allocation policy using original Fabian signal dates. Compare it with the original binary strategy and a passive exposure-matched control to assess whether allocation sizing offers a better wealth and drawdown tradeoff without another timing change.
