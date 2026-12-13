# Track B • Practical TSP pilot v1

Exploratory E, nominal development replay. [Frozen design](DESIGN.md) deacb4b and controller bd21233 preceded extraction. [Rules](../phase5r/B.md) · [dated assumptions](../phase3/EVIDENCE.md) · [admission](../phase6d/PILOT.md) · [monthly diagnostics](results.json) · [inference](inference.json). C04 previously exposed this crisis. No selection, independent historical confirmation, proxy splicing, later scoring or investment recommendation.

## Run privately

Python 3.12, inherited NumPy, SciPy and Node environment. Use the authorized Phase 2 source and original illustrative scenario JSON outside Git. Required keys initial_usd, basic_pay_annual_usd (decimal strings) and base_employee_pct (integer). Use the hypothetical amounts in the private pilot report. Do not run with assertions disabled. From repo root in Bash:

```bash
set -eu
umask 077
sha256sum --quiet -c research/tsp/phase{1,4,5,5r,6a,6b,6c,6d}/SHA256SUMS research/tsp/pilot/SHA256SUMS
cd research/tsp
export OPENBLAS_NUM_THREADS=1 PYTHONPATH=src
for suite in tests phase5 phase5r phase6b phase6d; do python -m unittest discover -s "$suite"; done
PYTHONPATH=src:phase5r:phase6a python -m unittest discover -s phase6a
(cd phase6c && PYTHONPATH=../src python -m unittest discover)
tmp=$(mktemp -d)
(cd phase6d && PYTHONPATH=../src python clip.py "${TSP_CSV:?}") > "$tmp/nav"
(cd phase6d && PYTHONPATH=../src python ../phase6b/clip.py) > "$tmp/spx"
cd pilot
export PYTHONPATH=../src:../phase6d
python -m unittest discover
python pilot.py "$tmp" "${SCENARIO:?}" "$tmp/out"
python extras.py "$tmp" "$SCENARIO" "$tmp/out"
cmp results.json "$tmp/out/audit.json"
cmp inference.json "$tmp/out/stats.json"
```

## Trial log and audit

136 prior checksum entries, 183 inherited and six isolated tests passed. A test helper import collided with the market frame builder in the first two fixture errors, resolved before extraction. After initial main paths, a missed-request stress submitted an order to only one ledger and stopped on 2006-02-01. Corrected the skipped ticket in ec4b4d9 and made the signed-sale log independent of loop variable. No parameter changed. Main metrics, orders, monthly paths, payroll and joint statistics matched byte for byte. Six additional independent share-sum checks (C/G/L2040, both flows), paired flow checks, election receipts, omission replay and independent Holm arithmetic passed. Use transactions.csv for final statuses, orders.csv is intermediate scheduling telemetry. No missed match or closing receivable on base paths.

26 full paths. 130 modeled payroll checks or none. 88 matched stresses (22 per active arm), 75 monthly starts across 13 arms including original path, 18 individual interventions. Six joint runs (two flow modes times three lengths). All ordinary fills on request date. Legacy election model applies before same-day payroll. No base rejection. April mail restriction did not bind. Holiday evidence and original publication clocks remain incomplete. The pricing-only date is guarded by assertion. Annual controls matched, alternative March 2006 mark changed no requests or balances. No verified pre-pilot training exposure, real CPI coverage, BR1/2, L2065 or P2 result. S1, BP1 and staircase separate.

## Findings and field guide

B10-E gained 10.14% annualized versus 3.09% annual B80. P1-E reduced max depth from 45.50% to 29.46%, with 4.74% annual growth. Both lose their terminal leads when their dominant defense is suppressed. P3-E beat unrouted B80-flow by 0.1195 annual log percentage points with payroll, exactly tied without. BR3 lagged B80 by 0.7219 annual log points, with three positive buys, one intended sale and no adverse buy fills. Signed sales remain possible. BR3 had seven observations within 5 bp of a rung. Upward peak perturbation can join cycles by suppressing recovery. No robust evidence. B10 descriptive. P1 raw .0254 becomes .127 after Holm. The other available adjusted p-values are 1. Only five expected 12-month blocks.

Results use fractional units. Rolling arrays give starts, disjoint count, positive terminal differences and min/max differences divided by opening capital. Group arrays give count and mean monthly score. R is squared month-end depth reduction for P1, W is 12 times log return spread elsewhere. Inference order P1, BR3, P3, BR1, BR2. Last two are p=1 placeholders. Monthly intervals concern mean scores only. Raw metrics use daily peak loss, longest episode in pricing intervals, mean monthly squared depth, log capture versus C, nominal dollar XIRR, average end-mark allocation and any-G fraction. BL has no look-through. Cost overlays charge one-way turnover, do not change orders.

Attribution conventions refined after main paths, descriptive only. Episodes run from defense/deployment through first restoring fill, right censored at cutoff. Merge shared score months. Cluster shares use absolute sums within active months. Removing months leaves inherited state. Separately suppress each intervention including same-regime resets, keep subsequent restoring orders, use unchanged flows and replay through cutoff. Terminal differences are nonadditive. Shadow log differences split by sign of C in calendar months clipped to spell edges. Late restoration shifts restoring instructions one pricing session. Prior 21-session log volatility (annualized 20% descriptive split), prior 12-month price sign and 10/20% prior peak depth provide context only. No claim of independence or test selection. Local endpoint stresses are separate decision perturbations, not reconstructed vintages. Missing January 2006 permanently breaks complete peak history. Missing-case zero routing orders reflect abstention. No revisions inferred from delays.

Keep C05 historical analogs, C06 multiscale changes and C07 candle interactions independent. Investigate whether confirmed analogs distinguish brief reversals from lasting recoveries in a future authorization. Do not train a crisis-specific reentry rule here.
