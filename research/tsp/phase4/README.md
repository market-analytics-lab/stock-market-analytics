# Phase 4 • Development freeze

[Audit and trials](AUDIT.md) · [Summary](verification.json) · [Operational diagnostics](diagnostics.json) · [Future registry](FUTURE.md) · [Rules](../phase1/HYPOTHESES.md) · [Verification protocol](../phase1/VERIFICATION.md)

Conditional engineering verification only. Python 3.12.16, NumPy 2.3.5 and Node 24.24.0. From the repository root with TSP_CSV pointing to the original private export, TSP_PRIVATE a fresh external directory and TSP_CONFIG the private config.json from the Phase 3 ledger archive, run offline.

```sh
set -eu
umask 077
sha256sum -c research/tsp/phase1/SHA256SUMS
sha256sum -c research/tsp/phase4/SHA256SUMS
cd research/tsp
export PYTHONPATH=src OPENBLAS_NUM_THREADS=1
mkdir -p "${TSP_PRIVATE:?}"
python3 -m unittest discover -s tests -v
python3 -m tsp_research.passive "$TSP_CSV" phase3/example.json "$TSP_PRIVATE/passive"
python3 -m tsp_research.verify "$TSP_CSV" "$TSP_PRIVATE/passive"
python3 -m tsp_research.development "$TSP_CSV" "$TSP_CONFIG" > "$TSP_PRIVATE/development.json"
cmp phase4/diagnostics.json "$TSP_PRIVATE/development.json"
```

The Phase 3 private config file supplies only initial, salary and rate. Check its SHA-256 privately against fafebe9548e27e42e271edd862fc5aed17ef5e499e3ca90ca11e03bed0f9974b. Verify full inputs before using the CLI. No new downloads. Manifest covers all research source, dependencies in the repository, test fixtures and four approved inputs including the original timing script and raw SPX archive via digest. Config is a human-readable mirror. Constants in the hashed Python are operative. Full-file hashes and Phase 2 intake read passive source bytes. The SPX numerical decoder is cut before 2011 and the tactical simulator receives only clipped TSP NAVs. Nothing in this runner accepts a later endpoint.

## Policies

All accounts begin at 80/20, except separately named passive benchmarks. Frame timestamps use modeled 20:00 Eastern releases after eligible exchange closes. The next available TSP session receives requests at 10:00. Route changes never alter payroll rates. Use Phase 3 clocks, monthly counts and default balance-before-deposit ordering. Synthetic modern cases use next-business-day election effectiveness.

| Arm | Rule | Alternative and comparator |
|---|---|---|
| B10 | Strictly above mean of ten completed monthly SPX closes including current goes 100% C, otherwise G. Both existing and new, separately effective. | First eligible month and regime changes, retries on later monthly clocks. |
| P1 | Below trailing 39 completed weekly closes goes 40% C, else 100%. First week, changes and first January week only. | 35 or 43 separately. B80, unchanged deposits. |
| P2 | Daily peak since March 4, 1957. At 10% loss target 90% C and at 20% target 100%. One highest eligible target, no refill on bounce. Reset on equal or higher high, December only outside episodes. | 8/18 and 12/22. B80 and annual June/September/December 90/100/80 calendar control. Deposits unchanged. |
| P3 | Future deposits only to 100% C at month-end drawdown at least 10%, otherwise 80%. | 8 or 12. B80-flow and all C deposits from 80/20. |

## Measurement contract

evaluation.py takes complete aligned pairs only. Realized flows include pay IDs and posting dates. Daily unit performance, XIRR and drawdown come from the frozen ledger. Monthly underwater depth uses month-end peaks. R is benchmark squared depth less policy squared depth. W is 12 times the monthly log difference. Explicit complete month ends and independent C and G monthly **log** controls are required. Use monthly simple excess over G for annualized Sharpe and Sortino (sample standard deviation and zero-target RMS shortfall). Calmar uses time-weighted CAGR over daily maximum loss. These ratios and rebound capture on positive C months starting underwater are descriptive conventions. Recovery durations count valuation intervals, unfinished spells are censored. G time counts positive G at daily marks. Costs use a proportional post-close overlay per switched dollar with unchanged decisions. No actual incremental fee assumed. Supply admitted CPI at each needed date or leave real figures unavailable.

Use paired scores jointly, with P1 growth fourth. Mask unavailable family slots before Holm by assigning p=1, never delete a test. Pass disjoint activation IDs mapped to month indices to concentration. Plan fresh monthly rolling starts using rolling and an independent restart callback, never slice a funded terminal series. Report ranges and counts only with fewer than five nonoverlapping windows. That condition prevents a reportable ten-year median on actual forward TSP history. Keep W inconclusive when the required median is unavailable. No silent waiver. gate is a component, not a promotion API. Require all protocol screens including funded deployments or affected paychecks, contamination review, evidence and economic validity. See the frozen protocol for remaining requirements.

Before any admission build and freeze a separate evaluator on fixtures, with unavailable-arm handling, complete time stamps, predeclared exclusions, past-only exposure control, episode assignment, calendar stresses, rolling restarts, late carry, inflation handling and independent report validation. Validate all scenario hashes and explicitly review the evidence gates. No assessment of historical superiority here.
