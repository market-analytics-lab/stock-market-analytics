# Phase 2 checkpoint • 2026-12-12

**Implementation commit** 3cf253faf44e428154aa69e28c0576a174c3fd07 on research/tsp-strategic-allocation. This checkpoint follows it. [Phase 1 checkpoint](https://github.com/market-analytics-lab/stock-market-analytics/blob/57986cf9e8bca29daff6ed7de23abadb91906b7e/CHECKPOINT.md) · [Frozen plan](RESEARCH_PLAN.md) · [Phase 2 guide and commands](research/tsp/phase2/README.md) · [Report](research/tsp/phase2/quality.json)

Verified all ten Phase 1 checksums. No dashboard, workflow, research specification or historical archive edits. Previous candle UI mock issue remains separate. No strategy or discovery runs.

## Completed

- Offline Python package, versioned NAV reader and pinned SPX session reader, manifest schema, content-addressed private snapshots, revision comparison, rules and exceptions, synthetic fixtures, source registry and quality report.
- Identical uploads give one supplied TSP vintage. 5,876 dates from 2003-05-31 to 2026-12-11, 58,326 positive four-place values across 16 funds. No duplicated dates or unexpected blanks. Exclude initialization records. 5,875 post-seed rows per individual fund, 5,333 L 2040, 1,606 L 2065.
- 47 SPX-only dates, comprising 45 apparent holiday differences and two transition dates. No unexplained difference against this archive. Settlement unverified.
- 16/16 offline unittest cases passed. Both uploads produced identical CLI reports. Manifest passed Draft 2020-12 validation. 28/28 December and full-year 2024 and 2025 net-return spot checks passed. No claim of full historical reconciliation.

## Remaining gates

Read the Phase 2 guide. Verify the actual publication and revision history, historical exchange and TSP calendars, transaction access and posting, rule amendments, eligibility, statutory limits, payroll and remittance timing, retired products where relevant and early-era official return controls. Keep raw data private. No strategy eligibility yet. Do not infer historical executions from NAVs alone.

## Resume

From repository root run the following after setting absolute private CSV and output paths outside Git.

```sh
git status -sb
sha256sum -c research/tsp/phase1/SHA256SUMS
cd research/tsp
export PYTHONPATH=src
umask 077
mkdir -p "${TSP_PRIVATE:?}"
python3 -m unittest discover -s tests
python3 -m tsp_research.cli "${TSP_CSV:?}" "$TSP_PRIVATE" > "$TSP_PRIVATE/result.json"
cmp phase2/quality.json "$TSP_PRIVATE/result.json"
```

## Deferred exploratory work

Keep the original labels and candle methodology intact. Separate future tracks for sequence and spacing probabilities, hazard and survival models, objective pivots, analogs, dynamic time warping, multiscale features, unsupervised regimes, change points, nonlinear interactions and independently calibrated major lows. See the Phase 2 guide for controls. None changes the preregistration.

## Exact Phase 3 prompt

> Continue Phase 3 only in market-analytics-lab/stock-market-analytics on research/tsp-strategic-allocation. Read CHECKPOINT.md, RESEARCH_PLAN.md and the Phase 2 guide. Verify the frozen manifest and rerun the intake and tests with the private CSV if available. Implement the dated TSP rules, payroll, share ledger, matched cash flows and passive benchmarks under ENGINE.md and VERIFICATION.md. Validate synthetic golden cases, conservation, limits, calendars, blackout, delays and employer match. Reconcile independent historical evidence before admitting any real interval. If inputs or rules remain unresolved, finish synthetic and independent work, quarantine affected runs and document gaps. No signals, optimization, proxy substitution, paid resources, raw or personal data in Git, dashboard changes, production workflows or main edits. Commit only to the research branch, update CHECKPOINT.md with executed tests and stop before Phase 4.
