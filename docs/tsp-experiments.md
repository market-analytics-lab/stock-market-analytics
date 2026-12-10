# TSP research roadmap and experiment registry

The primary objective is net compounded C/G portfolio value on a common out-of-sample window. Report terminal wealth, CAGR, maximum drawdown, time in C, turnover, posting delays, rejected orders, and outcome counts. Use the same valuation calendar, starting capital, and no-flow assumptions across comparisons.

| ID | Status | Hypothesis or verification | Comparison and required evidence |
| --- | --- | --- | --- |
| TSP-000 | Verified locally | Share valuation, posting lag, month resets, cutoff and restricted moves follow the specified rules in hand-calculated replays. | Run the offline tests and verify the pinned mirror hash and data coverage. |
| TSP-001 | Complete, provisional retrospective | Frozen 39-week Fabian with and without posting-month limits, compared with four static benchmarks. | [Protocol](tsp-001-protocol.md) and [results](tsp-001-results.md). Study period 2008-05-01 through 2026-12-03. |
| TSP-002 | Complete, rejected retrospectively | Two consecutive below-SMA weekly closes for exit. Original one-close reentry retained. | [Protocol](tsp-002-protocol.md) and [results](tsp-002-results.md). 2027–2029 forward comparison frozen. |
| TSP-003 | Complete, rejected retrospectively | Fresh daily close crossing above its available 39-week SMA permits early reentry. Weekly exit and fallback rules retained. | [Protocol](tsp-003-protocol.md) and [results](tsp-003-results.md). Separate 2027–2030 forward comparison frozen. |
| TSP-004 | Proposed | Prespecified graduated targets improve the wealth/drawdown tradeoff compared with binary targets. | Freeze target levels and thresholds in advance. Compare on identical inputs and report exposure, number of G-only moves, and number of blocked orders. |
| TSP-005 | Deferred | A small frozen indicator family adds information beyond the baseline. | Preregister candidates, success definitions, minimum support, cost of false signals, and multiplicity correction. Reserve a prospective or otherwise untouched test window. |

## Before running a strategy comparison

1. Verify direct TSP input and build a versioned TSP business-session calendar with published holidays and blackout exceptions. Capture source hashes, coverage, and an as-of clock for daily, weekly and monthly features. Preserve dates for which an input was missing or stale.
2. Extract the tested Fabian arithmetic from the chart interface or call it through a thin adapter. Replace period-completion inference with an independent market-session calendar. Check that withholding or perturbing future data preserves previously available signals, requests and portfolio state. Repeat around holiday weeks, month boundaries and early closes.
3. Sign off the evaluation windows and research protocol before examining results. Use expanding or rolling estimates when fitting, purge overlapping labels through their latest maturity date, and keep parameter selection within earlier windows. Account for serial dependence with episode-level or block resampling and report sensitivity to additional posting lag.
4. Register exit and reentry definitions separately. For a candidate with observed precision above 80%, report what constituted success, hit count, independent episode count, denominator, uncertainty interval, and the selection universe. Validate attainable portfolio returns, including losses and forgone gains. Treat the 80% preference as a descriptive research threshold whose evidence depends on sample size, independence, and the real execution process.
5. Record the results with commit SHA, complete parameters, the data and calendar hashes, first/last timestamps, benchmark definition, evaluation windows, retention or rejection reason, and reproduction command.

The next assignment is TSP-004, one prespecified graduated allocation using the original Fabian signals. TSP-004 and TSP-005 remain unrun.
