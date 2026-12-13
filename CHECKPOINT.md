# X01 • Long-history market-cycle validation checkpoint

Branch research/tsp-strategic-allocation. [Prior C05 checkpoint](https://github.com/market-analytics-lab/stock-market-analytics/blob/b7bb05d/CHECKPOINT.md). Design edf05c4005a67b500e62a3c62056cbb3b99af45b, implementation 2604f7821b0b8546e16568e26a627477e5300afa, verification 3927c10b4fca24e97e2b820becf4c60c4d737adf, findings 471ecc0e5ffcfd87a84e5f98f1e1b5bce6a1af96. The immediate child updating this file is the checkpoint.

[Report and reproduction](research/tsp/x01/README.md) · [Design](research/tsp/x01/DESIGN.md) · [Results](research/tsp/x01/results.csv) · [Statistical gates](research/tsp/x01/summary.json)

226 tests passed. Proxy wealth exceeded annual 80/20 even after individual cluster omissions but trailed equity. Both depth comparisons failed Holm (.1334), growth lower bound and omission robustness. Historical 1947–2010 only. No TSP evaluation, deployment or later price use. A held, B unchanged. Keep C06 and BP1 separate. Preserve C07, author annotations and original timing windows.

## C06

Continue only C06 on market-analytics-lab/stock-market-analytics, branch research/tsp-strategic-allocation. Read CHECKPOINT.md and phase5r/C.md, verify frozen manifests and 226 tests. Freeze the endpoint, support, comparisons, variance detector, surrogates and Holm family before outcomes. Use synthetic fixtures then physically clipped development inputs through 2010 only. Test causal trailing Haar energy at 4, 16 and 64 sessions, trailing 252-session variogram slope at those lags, volatility-preserving block surrogates, two-state training-only filtered regimes with stable fold mappings and a one-sided variance change detector. Compare against conventional and equal-complexity controls. No future padding, smoothing, sealed access, trading, tuning, paid resources, deployment or C07. Commit only to this branch, update the checkpoint, provide empirical results, tests, CSV and detailed PDF, then stop.

## BP1

Continue only BP1 feasibility on market-analytics-lab/stock-market-analytics, branch research/tsp-strategic-allocation. Read CHECKPOINT.md and phase5r/OPERATIONS.md, verify releases and 226 tests, freeze civilian FERS payroll, caps, lead times, finite reserves and equal annual budgets before outcomes. Implement the registered backwards feasibility planner and steady comparator on synthetic fixtures first. Preserve full matching, report all infeasible schedules, separate principal from timing and keep S1 and staircase unchanged. No historical scoring, sealed data, optimization for returns, paid resources, deployment or other studies. Commit tests and findings on this branch, update the checkpoint, provide a detailed PDF and stop.

