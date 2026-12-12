# Phase 2 • Historical intake and release gate

[Project checkpoint](../../../CHECKPOINT.md) · [Measured output](quality.json) · [Manifest](manifest.json) · [Data contract](manifest.schema.json)

**12 December 2026.** The delivered daily share-price series passes the offline checks and sampled official reconciliation. Use for ledger development in isolation. Historical execution and prospective signal eligibility remain unapproved. No strategy was scored. All Phase 1 specifications stay frozen.

## Reproduce from the branch root

Use Python 3.12 with the standard library. Supply the original file privately. Run with an external working directory for every private output. The example assumes TSP_CSV is an absolute path and TSP_PRIVATE is a new absolute directory outside the repository.

```sh
sha256sum -c research/tsp/phase1/SHA256SUMS
cd research/tsp
export PYTHONPATH=src
umask 077
mkdir -p "${TSP_PRIVATE:?}"
python3 -m unittest discover -s tests -v
python3 -m tsp_research.cli "${TSP_CSV:?}" "$TSP_PRIVATE" > "$TSP_PRIVATE/result.json"
cmp phase2/quality.json "$TSP_PRIVATE/result.json"
```

The CLI stores read-only, SHA-256-addressed raw bytes, normalized date/fund maps and a source manifest outside Git. The manifest in the report is the hash of compact storage bytes, distinct from the indented public metadata. Keep the original attachment for recovery. Local read-only permissions protect against accidental writes, not privileged modification. On replay, changed content under an existing key aborts. The parser enforces schema and date bounds. The generated metadata was separately checked with jsonschema Draft 2020-12. The optional --prior PATH compares a same-schema older vintage by date and field, flagging removed dates and changed values. A changed current source exits nonzero even when parseable. Review differences before a versioned admission. Never update a pin simply to pass a check.

## What was measured

The two attachments had identical SHA-256. One dated vintage cannot establish revision history, time of original publication, or independent file authenticity. [Data.gov](https://catalog.data.gov/dataset/share-price-data) identifies FRTIB and a public daily CSV, with no explicit rights text in the reviewed listing. The attributed [daily export](https://www.tsp.gov/data/fund-price-history.csv) was supplied directly. Raw redistribution and automated access remain unapproved. No secondary prices or proxies were used. If an archive becomes necessary, [TSP Folio](https://www.tspfolio.com/tsp-share-price-history) describes a core-fund series. Require written terms or a documented grant, full vintage history, fund/date overlap and official cross-checks before use. It cannot supply missing L history by inference.

5,876 distinct descending dates span 2003-05-31 to 2026-12-11. A single delimiter-only footer was ignored. All 58,326 populated cells were strictly positive and printed to four decimals. All 35,690 empty cells precede inception. No duplicates, malformed rows or unexplained within-fund blanks. Four printed places do not prove four effective places historically. No interpolation. [Rules](rules.json) distinguish seed valuations and launch dates.

| Fund | Launch | First post-launch row | Rows excluding seeds | Complete month/year ratios |
|---|---|---|---:|---:|
| G | 1987-04-01 | 2003-06-02 | 5,875 | 281 / 22 |
| F and C each | 1988-01-29 | 2003-06-02 | 5,875 | 281 / 22 |
| S and I each | 2001-05-01 | 2003-06-02 | 5,875 | 281 / 22 |
| L 2040 | 2005-08-01 | 2005-08-01 | 5,333 | 255 / 20 |
| L 2065 | 2020-07-01 | 2020-07-01 | 1,606 | 76 / 5 |

[Government TSP booklet](https://www.navsea.navy.mil/Portals/103/Documents/NSWC_Carderock/Onboarding%20Handbook%20booklet%20update.pdf#page=104) gives individual inception dates. [FRTIB January 2026](https://www.frtib.gov/pdf/minutes/2026/Jan/Att2-FRTIB-Investment-Program-Review-January-2026.pdf) gives L dates. The five core values on Saturday 2003-05-31 and three L values on 2005-07-29 are retained only for audit. No target fund ends before the last row. No projected retirement date has been assumed. [FRTIB closeout](https://www.frtib.gov/pdf/reading-room/StratPlan/FRTIB%20FY2022-2026%20Strategic%20Plan%20Closeout%20Report.pdf) confirms L 2025 retired in June 2025. It is absent here. Historical retired columns cannot be reconstructed from this file.

## Prices, sessions and evidence

The pinned SPX archive supplies 5,922 overlapping session dates. Of 47 without TSP prices, 24 align with the second Monday of October and 21 with November holiday patterns. May 27 and May 31, 2022 fall in the [announced suspension](https://www.frtib.gov/pdf/reading-room/PressRel/PR_2022-05-02_PlannedDownTime.pdf). No other unmatched session surfaced. These are candidates, not certified closure causes. A shared omission in both files is undetectable by intersection. No weekend seed can execute. Calendar review must independently cover exchange dates, TSP prices, channel cutoffs, payroll receipts and settlement. The transition review interval is a conservative flag, not an official reopening date. Apply [Phase 1 rule sources](../phase1/ENGINE.md) by effective date before any historical execution.

[December 2024](https://www.frtib.gov/pdf/minutes/2025/Jan/att2-FRTIB%20December%202024%20Investment%20Program%20Review.pdf) and [December 2025](https://www.frtib.gov/pdf/minutes/2026/Jan/Att2-FRTIB-Investment-Program-Review-January-2026.pdf) net fund charts provide a distinct official publication of the same underlying fund results. Manual percentage transcriptions are in checks.csv. For each period compare 100 times the end/start NAV ratio less 100 against the displayed rate. Allow one last-place unit on each NAV and half a displayed return unit. All 28 checks pass and each point discrepancy is below 0.005 percentage point. This verifies selected endpoints only. Month and year ratios require consecutive prior endpoints in this reviewed snapshot and omit partial December and full-year 2026. Earlier periods, cumulative revision drift and actual posting times remain unresolved. Do not score across a missing boundary.

## Future research only

[sources.json](sources.json) records source classes and admission gates. Only the TSP CSV and pinned SPX calendar have executable adapters. Keep total return, reconstructed averages, prices and synthetic fixtures separate. Require observed and available timestamps, revision and source hash for future features. Reject revised macro series without vintages and breadth without dated membership. Treat a corrected price as a new version. Validate SPX close coverage independently before P1–P3.

Freeze author code, label order and original annotations at 57986cf. Preserve dH/dL/JH/JL/RH/RL, elapsed calendar and trading days, vendor era, candle definitions, pivot date, confirmation date, known-at time and label version. Missing knowledge time excludes live use. Keep objective alternatives in separate tables and treat unannotated tails as censored. Proposed exploratory tracks include transition probabilities and spacing, censored survival and hazard estimates, causal multiscale features, prefix-only analogs and constrained dynamic time warping, training-only unsupervised regimes, online change points, limited nonlinear interactions and independent JL refinement with fold-local recalibration. Require separate preregistration, purged folds, multiplicity control, baseline comparisons and fresh verification before promotion. No modification of P1–P3 or S1.
