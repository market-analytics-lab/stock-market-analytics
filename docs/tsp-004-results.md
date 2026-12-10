# TSP-004 graduated Fabian allocation

**Decision — inconclusive.** Keeping 25% in C during original Fabian defensive periods raised constrained terminal wealth by **$51,347 (9.03%)** and reduced full-sample maximum drawdown by **2.27 percentage points**. It beat the exposure-matched passive control by **$23,470** and improved all 17 annual starts. The paired bootstrap interval crossed zero, the only failed retention criterion. This is a provisional retrospective study over 4,640 TSP valuations from May 1, 2008 through December 3, 2026. Both strategies started with $100,000. The original warm-up state was defensive, so the initial C allocations were 0% and 25% respectively. [Frozen protocol, committed before evaluation](tsp-004-protocol.md)

| Strategy | Terminal wealth | CAGR | Maximum drawdown | Longest drawdown | Sharpe / Sortino vs G | Average C exposure |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original Fabian, constrained | $568,924 | 9.80% | −18.92% | 690 days | 0.633 / 0.868 | 76.97% |
| Graduated 100/25, constrained | $620,271 | 10.31% | −16.65% | 571 days | 0.651 / 0.893 | 82.29% |
| Original Fabian, uncapped | $563,549 | 9.75% | −18.92% | 690 days | 0.628 / 0.861 | 77.19% |
| Graduated 100/25, uncapped | $615,892 | 10.27% | −16.65% | 571 days | 0.647 / 0.888 | 82.45% |
| Quarterly exposure-matched C/G | $596,800 | 10.09% | −43.73% | 982 days | 0.517 / 0.718 | 82.17% |
| 100% C | $748,315 | 11.43% | −51.50% | 1,004 days | 0.514 / 0.716 | 100.00% |
| 100% G | $164,595 | 2.72% | 0.00% | 0 days | — | 0.00% |
| Static initial 80/20 | $631,571 | 10.42% | −40.73% | 994 days | 0.527 / 0.732 | 86.05% |
| Static initial 60/40 | $514,827 | 9.21% | −29.92% | 959 days | 0.535 / 0.742 | 70.84% |
| TSP-002 two-week exit, both cap settings | $509,330 | 9.15% | −24.47% | 1,106 days | 0.549 / 0.743 | 80.71% |
| TSP-003 daily reentry, constrained | $553,317 | 9.64% | −17.10% | 765 days | 0.604 / 0.821 | 79.48% |
| TSP-003 daily reentry, uncapped | $546,474 | 9.57% | −18.59% | 760 days | 0.598 / 0.811 | 79.91% |

Sharpe and Sortino use matched G returns and are undefined for G. The quarterly control targeted 82% C, rounded from the experimental strategy's realized exposure, with a realized mismatch of −0.11 percentage points. The comparison is retrospectively exposure-matched. The finished result beat this control but trailed the static 80/20 and all-C strategies in terminal wealth. The 5-point drawdown tolerance was a provisional research threshold. [Machine-readable performance](research/tsp-004/performance.json) · [Calendar-year returns](research/tsp-004/calendar_year_returns.csv)

![Equity and drawdown curves for original and graduated Fabian, C buy-and-hold and the quarterly exposure control](research/tsp-004/equity_and_drawdown.png)

## What generated the wealth difference

The primary graduated and original constrained strategies had identical request timestamps, posting dates and dispositions, including 34 exits, 34 reentries, two G-only exits and one rejected April 2018 reentry that posted after the May reset. The same identity held in the uncapped pair. The ledger marks holdings at the scheduled close, before and after portfolio processing, so partial-transfer eligibility can be audited against actual drifted exposure. At the actual 2018 rejection, the graduated strategy held approximately 25.46% C just before processing. The order sought 100% C after the unrestricted slots were exhausted. [Transactions and posting weights](research/tsp-004/transactions.csv) · [Daily allocation ledger](research/tsp-004/allocation_ledger.csv) · [Frozen signal dates and mapped allocations](research/tsp-004/signals.csv)

The graduated constrained portfolio averaged **23.11% C while posted defensive**, reflecting drift from 25%, and 82.29% C overall versus original's 76.97%. The entire **+0.0864 paired log wealth gain** accrued while both strategies were in their posted defensive states. Thus the historical increment came directly from retaining equity exposure on the same dates. The passive-control result shows how that exposure was distributed across the sample mattered. It provides no additional timing signal or evidence of new predictive skill.

- At the stint level, the retained equity sleeve added **$52,249** on positive defensive stints and cost **$20,892** on negative stints, relative to holding that same capital in G. At the daily interval level, summing positive and negative contributions at actual drifted weights yields **$374,717** and **$342,877**, respectively. These are alternative dollar attributions at prevailing portfolio sizes. The full compounded strategy difference is measured separately.
- During the May 27, 2008 to June 1, 2009 defensive stint, C fell 30.01% and G gained 3.38%. Retained C cost **$8,154** relative to G. From April 11 to December 5, 2022, the corresponding cost was **$9,489**.
- Retained C added **$4,158** during the August 24 to October 26, 2015 defensive stint and **$7,039** during the March 10 to May 19, 2025 rebound. Both constrained policies had 19 adverse whipsaws under the same posted-date and C-versus-G criteria. Their estimated missed gains on the G sleeve fell from **$118,336** to **$90,586**. This measures the financial impact of short unproductive exits using the same definition and a smaller defensive G sleeve. [Defensive stints](research/tsp-004/defensive_stints.csv) · [Original binary whipsaws](research/tsp-004/binary_whipsaw_round_trips.csv)

## Event windows, annual starts, and posting lags

| Frozen event window | Original return / drawdown | Graduated return / drawdown |
| --- | ---: | ---: |
| 2008 crisis and early recovery | +20.66% / −6.92% | +11.23% / −13.65% |
| 2011 | −1.37% / −11.35% | −0.76% / −11.25% |
| 2015–2016 | −1.45% / −15.42% | +2.22% / −14.51% |
| Late 2018 to June 2019 | −10.02% / −12.33% | −7.00% / −12.52% |
| 2020 | +13.61% / −12.71% | +14.54% / −14.93% |
| 2022 bear market and 2023 recovery | +1.94% / −13.31% | +2.28% / −14.69% |

Drawdown improved over the full sample, yet worsened in four individual windows. The 2008 crisis window showed the largest deterioration at 6.73 points. The 17 annual continuation starts all favored graduated sizing, with differences of **+$3,053 to +$105,978** on rebased $100,000 accounts. These windows share the same December 2026 endpoint. After arithmetic removal of the strongest event contribution (2015–2016), the paired log wealth difference remained **+0.0499**. Removing the strongest individual posted-exposure run left **+0.0632**. [Event metrics](research/tsp-004/event_metrics.csv) · [Event transactions](research/tsp-004/event_actions.csv) · [Annual starts](research/tsp-004/start_date_sensitivity.csv) · [Exposure attribution](research/tsp-004/exposure_attribution.csv) · [Event wealth contributions](research/tsp-004/event_wealth_attribution.csv)

| Extra eligible posting sessions | Graduated advantage | Graduated / original maximum drawdown |
| ---: | ---: | ---: |
| 0 | +$51,347 | −16.65% / −18.92% |
| 1 | +$45,146 | −16.85% / −18.58% |
| 2 | +$30,537 | −16.49% / −17.31% |

Both policies keep their original signal clocks and recompute eligibility on the delayed posting date. Each sensitivity run had one rejection per variant. The graduated edge remained positive while decreasing at each extra delay. The lags are fixed stress cases. [Lag sensitivity](research/tsp-004/execution_lag_sensitivity.csv) · [Delayed posting ledgers](research/tsp-004/lag_transactions.csv)

The annualized paired log-return difference was **+0.46 percentage points** with a **95% interval of −0.83 to +1.59 points**. Of 10,000 paired circular block resamples with 63 valuation intervals per block, 78.74% favored graduated. The resampling describes uncertainty in the observed paired return paths. Its scope excludes unseen regimes, source and execution-model uncertainty, and full strategy replay on resampled markets.

## Reproduce and evaluate forward

Use the existing dependencies in `tsp_backtest/tsp-001-requirements.txt`.

```sh
python3 -m tsp_backtest.tsp004 --output downloads/tsp-004
```

For offline replay pass `--cg-source` with the exact pinned raw C/G CSV. All terminal values were cross-checked by compounding fund price ratios independently between fills. TSP-001 through TSP-003 reproduced byte for byte. The pinned TSP and SPX snapshots, modeled publication timestamp, ordinary processing calendar and 2022 blackout assumptions remain provisional. [Source and calendar limitations](tsp-001-results.md#data-and-foundation-verification) · [Daily equity data](research/tsp-004/daily_equity.csv.gz)

**Recommended next assignment.** Prepare timestamped data collection and execution-log verification for the independent **2027–2031** prospective comparison of frozen original, 100/25 and all-C. Evaluate the 100/25 rule on that forward window before considering a replacement. The existing prospective studies retain their registered windows.
