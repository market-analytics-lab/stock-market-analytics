# BP1 • Synthetic contribution pacing checkpoint

Research branch research/tsp-strategic-allocation. [C06 checkpoint](https://github.com/market-analytics-lab/stock-market-analytics/blob/79e45ce/CHECKPOINT.md). BP1 design 762ad1798206b44e0dfb0710e77adc71bb72508e, implementation c73434ee2fa3438ea51c8706f5072454250aebcc, findings 1b2fa1d1b3f8b9ac8f6efe5f20eda27046eec4ae. Direct child updating this file is the checkpoint.

[Findings, sources, replay and future BP2 proposal](research/tsp/bp1/README.md) • [Design](research/tsp/bp1/DESIGN.md) • [Results](research/tsp/bp1/results.csv)

259 tests passed, 188 manifest entries checked. 938 synthetic checks. 12/16 matched cases feasible, 4 failed. Staircase lost $420 versus full match in both paced limit arms. Late catch-up can require a 40% deduction. No return test, live election, sealed evaluation or strategy promotion. All prior tracks preserved. Stop.

## C07

Continue only C07 on market-analytics-lab/stock-market-analytics, branch research/tsp-strategic-allocation. Read CHECKPOINT.md and research/tsp/phase5r/C.md, verify manifests and 259 tests. Use only physically clipped development data through 2010. Audit genuine daily OHLC and exclude placeholder wicks before scoring. Freeze one original three-bar sequence, signed spacings, causal phase, three-session target, support, baselines, ablation and multiplicity before outcomes. Respect pivot confirmation delays. Test shape, phase and their single interaction chronologically where supported. Preserve negative results. No mining, sealed evaluation, portfolio tests, other studies or deployment. Commit design, implementation, findings and checkpoint on this branch. Deliver tests, PDF and aggregate CSV, then stop.
