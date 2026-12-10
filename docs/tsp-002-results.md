# TSP-002 Fabian exit confirmation results

**Decision — reject the two-week exit rule as a replacement for original Fabian.** With TSP restrictions, confirmation reduced adverse whipsaws from 19 to 11 and eliminated one cap rejection. It also reduced terminal wealth by **$59,594 (10.47%)**, deepened maximum drawdown by **5.55 percentage points**, and won only **7 of 17** annual starts and **2 of 6** historical event windows. This provisional, retrospective study used $100,000 of starting capital on 4,640 common closing valuations from May 1, 2008 through December 3, 2026. Both Fabian rules began in G using their respective pre-start weekly states. The protocol was committed at `a0bb612a3a2d392d01c2bb59f6036be2d360ff91` before calculating the comparison. [Frozen protocol](tsp-002-protocol.md)

| Strategy | Terminal wealth | CAGR | Max drawdown | Longest drawdown | Sharpe / Sortino vs G | Avg. C exposure |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original Fabian, constrained | $568,924 | 9.80% | −18.92% | 690 days | 0.633 / 0.868 | 76.97% |
| Original Fabian, uncapped | $563,549 | 9.75% | −18.92% | 690 days | 0.628 / 0.861 | 77.19% |
| Two-week exit, constrained | $509,330 | 9.15% | −24.47% | 1,106 days | 0.549 / 0.743 | 80.71% |
| Two-week exit, uncapped | $509,330 | 9.15% | −24.47% | 1,106 days | 0.549 / 0.743 | 80.71% |
| 100% C | $748,315 | 11.43% | −51.50% | 1,004 days | 0.514 / 0.716 | 100.00% |
| 100% G | $164,595 | 2.72% | 0.00% | 0 days | — | 0.00% |
| Static initial 80/20 | $631,571 | 10.42% | −40.73% | 994 days | 0.527 / 0.732 | 86.05% |
| Static initial 60/40 | $514,827 | 9.21% | −29.92% | 959 days | 0.535 / 0.742 | 70.84% |
| Quarterly exposure-matched C/G | $588,986 | 10.01% | −43.28% | 974 days | 0.517 / 0.718 | 81.18% |

The quarterly comparator targeted 81% C, the nearest whole percentage to the experimental constrained strategy's full-sample realized exposure of 80.71%. Its actual exposure was 81.18%, 0.48 percentage points higher than the experimental case. It made 74 calendar-driven reallocations. This is a **retrospectively matched control** whose target was estimated from the evaluation period. The two-week rule had a shallower drawdown than this comparator and compounded less wealth. Sharpe and Sortino use matched G excess returns and are undefined for 100% G. [Machine-readable results](research/tsp-002/performance.json)

![Equity and drawdown for the original and two-week Fabian rules, C buy-and-hold and quarterly C/G](research/tsp-002/equity_and_drawdown.png)

## Whipsaws, eligibility, and execution

| Constrained strategies | Original | Two-week exit |
| --- | ---: | ---: |
| Exits / reentries posted | 34 / 34 | 23 / 23 |
| Attempts / fills | 69 / 68 | 46 / 46 |
| Monthly-cap rejections / reset retries | 1 / 1 | 0 / 0 |
| G-only exits posted after both unrestricted slots | 2 | 1 |
| Blackout blocks / supersessions | 0 / 0 | 0 / 0 |
| Short defensive round trips, at most 35 days | 21 | 13 |
| Adverse whipsaws, C outperformed G | 19 | 11 |
| Summed opportunity cost of adverse whipsaws | $118,336 | $102,548 |
| Gross defensive losses avoided | $1,467,235 | $1,153,157 |
| Gross gains missed while defensive | $1,623,555 | $1,301,338 |
| Median / maximum signal-to-post lag | 1 / 12 valuation sessions | 1 / 1 valuation sessions |

Opportunity cost is calculated from actual exit wealth and the subsequent C-minus-G return over the posted defensive stint. The sum over adverse whipsaws dropped by **$15,788**. Gross losses avoided and gains missed sum interval-level differences on defensive capital, so all three dollar measures describe different forms of exposure attribution. Terminal wealth is calculated from the independently compounded portfolio path.

Both experimental executions produced identical portfolios. With the cap active, one confirmed exit used the G-only allowance and no reentry had to wait for a reset. The original capped strategy's one rejected reentry was retried after the monthly reset. The experimental counter only changes the signal on a confirmed crossing. A single below-SMA reading while C is the confirmed target leaves an outstanding reentry or its retry eligible. [Transactions](research/tsp-002/transactions.csv) · [Posted defensive stints](research/tsp-002/whipsaw_round_trips.csv)

## Original exits prevented or delayed

Of the 34 original exit signals, the new rule prevented 11 and delayed 23. Across the constrained original-exit intervals, the 11 prevented exits contributed **+0.1951** in paired log wealth difference, with 9 positive intervals. The 23 delayed exits contributed **−0.3058**, with 15 negative intervals. These disjoint attributions reconcile to the full-period paired log wealth difference of **−0.1107**, including the flat pre-first-exit contribution. The direct window ends at the earliest of the experimental exit, the original reentry or the next interval boundary. The full interval also reflects later fills and cap effects.

- The July 29, 2011 signal posted August 1 under original Fabian and August 8 with confirmation. During that delay, the two-week portfolio lost **12.96%**, while original Fabian in G gained **0.04%**.
- In March 2020, the original exit posted March 2 and the confirmed exit posted March 9. The two-week portfolio lost **11.08%** during that interval, while original Fabian gained **0.02%** in G.
- Delayed August 2015 and October 2018 exits kept the experimental account in C through rebounds. Over the respective extra-exposure intervals it gained **4.23%** and **3.70%**. The May 2019 exit was prevented and the experimental account gained **5.24%** over the original defensive stint.

The 2011 and 2020 delays were the two largest adverse intervals. The rule saved costs across several whipsaws, especially in 2015–2016 and late 2018, but frequently surrendered protection while the second close was pending. [One row per original exit, for both cap settings](research/tsp-002/exit_attribution.csv)

## Frozen event windows and annual starts

| Event window | Original return / drawdown | Two-week return / drawdown | Original / two-week adverse whipsaws |
| --- | ---: | ---: | ---: |
| 2008 crisis and early recovery | +20.66% / −6.92% | +20.64% / −6.92% | 0 / 0 |
| 2011 | −1.37% / −11.35% | −10.93% / −19.40% | 1 / 0 |
| 2015–2016 | −1.45% / −15.42% | +1.24% / −14.50% | 3 / 1 |
| Late 2018 to June 2019 | −10.02% / −12.33% | −0.67% / −9.63% | 4 / 0 |
| 2020 | +13.61% / −12.71% | +5.20% / −20.02% | 1 / 0 |
| 2022 bear market and 2023 recovery | +1.94% / −13.31% | −1.71% / −17.39% | 3 / 4 |

The 2008 outcome was similar because both entered the window in G. With continuation accounting, the two-week strategy won 7 annual starts and lost 10. Its best difference in terminal dollars was **+$23,927** for the 2012 start and its worst was **−$59,744** for the 2009 start, each rebased to $100,000. The 2016 start carried G in the original account and C in the experimental account. Each start retained its real simulated holdings, elapsed signal state, pending instructions and slot history. These overlapping windows share the same end date. [Event actions](research/tsp-002/event_actions.csv) · [Event metrics](research/tsp-002/event_metrics.csv) · [Starting-date sensitivity](research/tsp-002/start_date_sensitivity.csv)

The annualized paired log-return difference was **−0.60 percentage points**, with a **95% block-bootstrap interval of −2.95 to +1.43 percentage points**. The 10,000 replicates used jointly observed daily strategy returns, circular 63-valuation blocks and seed 22002. About 30.66% of replicates were positive. This quantifies path variation under resampling of realized strategy returns. It neither simulates new signal paths nor accounts for structural breaks, reused historical data, or hypothesis selection after observing TSP-001. The preregistered rejection rests on lower wealth, fewer wins across starts, and weaker drawdown protection.

## Verification and reproduction

The one-week setting reproduces TSP-001 exactly, including dated signals, transactions, equity marks, metrics and the original artifacts. The two-week runner reused the pinned SPX and C/G bytes, ordinary noon Eastern posting rules, 30-minute modeled publication lag, XNYS calendar and 2022 blackout assumptions. TSP-001's official-endpoint and historical data availability limitations carry through unchanged. All nine terminal values matched a separate compounding calculation between fills. The experimental signal and transaction ledgers expose streak, target, publication time, request and actual posting independently. [TSP-001 data verification](tsp-001-results.md#data-and-foundation-verification) · [Weekly signal ledger](research/tsp-002/signals.csv) · [Daily equity and drawdown](research/tsp-002/daily_equity.csv.gz)

With the dependencies in `tsp_backtest/tsp-001-requirements.txt` installed, regenerate the results in a new directory.

```sh
python3 -m tsp_backtest.tsp002 --output downloads/tsp-002
```

For offline use, add `--cg-source` with the exact pinned raw TSP CSV. The run verifies the source hashes and the committed baseline. Run tests with `python3 -m unittest discover -s tests -v`.

Keep the original and two-week rules frozen for the January 2027–December 2029 prospective comparison. Score only the forward period with timestamped observations and the registered TSP execution policies. The next research assignment is **TSP-003**, one preregistered reentry modification with original Fabian exits fixed, using a separate forward evaluation for any adoption decision.
