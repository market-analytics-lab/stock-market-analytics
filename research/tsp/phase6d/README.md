# C04 • Defensive exits and reentry

Track C development only. [Design](DESIGN.md) 340ebc9 and [pre-run implementation](https://github.com/market-analytics-lab/stock-market-analytics/tree/4565074/research/tsp/phase6d) 4565074 preceded extraction. [Inventory and findings](results.json) • [Pilot readiness](PILOT.md). Fractions in JSON, percentages or percentage points (pp) below. No Track B run, sealed tactical access, C05 or live investment recommendation.

## Audit and reproduction

Use Bash and Python 3.12 with the inherited NumPy/SciPy and Node environment. Set TSP_CSV to the private original in the [Phase 2 manifest](../phase2/manifest.json). The receipt hash is pinned. Release time unknown, private review only, no blanket approval. Keep all extracts outside Git. These commands create a fresh private working directory.

```bash
set -eu
sha256sum --quiet -c research/tsp/phase{1,4,5,5r,6a,6b,6c,6d}/SHA256SUMS
cd research/tsp
export OPENBLAS_NUM_THREADS=1 PYTHONPATH=src
for suite in tests phase5 phase5r phase6b; do python -m unittest discover -s "$suite"; done
PYTHONPATH=src:phase5r:phase6a python -m unittest discover -s phase6a
(cd phase6c && PYTHONPATH=../src python -m unittest discover)
cd phase6d
export PYTHONPATH=../src
python -m unittest discover
tmp=$(mktemp -d)
python clip.py "${TSP_CSV:?}" > "$tmp/nav"
python ../phase6b/clip.py > "$tmp/spx"
python run.py "$tmp/spx" "$tmp/nav" > "$tmp/out"
cmp results.json "$tmp/out"
python verify.py "$tmp/spx" "$tmp/nav"
```

The original bytes were hashed, then date-filtered before pricing or forecasting. The private clip has 1,898 rows including the May 31, 2003 seed. C/G first weekday June 2, 2003. Use only the registered 2006–10 development window, opening 2005-12-30. No imputed values. All ten annual checks matched [Phase 3 publications](../phase3/references.csv) within the frozen rounding tolerance. Daily publication, access and SPX revisions remain unverified.

2004–10 SPX exchange calendar warm-up checked against the [existing calendar](../src/tsp_research/development.py). A successor date only closes the final week, with no later price. In development 1,259 exchange dates produced 261 weekly decisions and 1,250 paired post-opening TSP prices. Nine exchange-only days are listed in JSON. 2006-11-10 is retained for valuation only. No request or fill then. [Execution evidence](../phase3/EVIDENCE.md) supports legacy order mechanics. Assume unaffected participant before May 2008. Two unrestricted postings per month from May 2008, then only toward G. Next eligible 10:00 ET requests are earlier than either noon cutoff. Modeled ordinary fills, never verified individual transactions. Example 2007-11-09 close, 20:00 signal, 2007-11-13 request and pricing, first return next pricing day. No same-close execution.

No-flow ledger and independent dollar controller agreed. There were 25 posted allocations including initialization and two same-regime January resets, zero rejected or pending. Eleven 100% to 40% C shifts, each paired to the first restoration. Position drift allowed. 503 of 1,250 return intervals under defense, 733 calendar days total, median 18 sessions or 27 days. No all-G strategy. Discrete unit shadows start at the same fill. Hold endpoints fixed through later switches. Full C/G comparisons are distinct from actual P1 spell results.

## Results

|63-session test|Count|All eligible state weeks|No switch|C minus G min / median / max pp|Whipsaws|
|---|---:|---:|---:|---|---:|
|C loses ≥10% at some point after exit|3/11|15/141|12/130|−10.60 / +1.79 / +9.19|7/11|
|C beats G at end after reentry|7/11|49/103|42/92|−14.15 / +3.18 / +9.79|7/11|

All 22 outcomes complete. Eight false exits by downside definition. Two premature restorations by the same loss threshold. Four C/G reentry misses. The exit condition differs from terminal loss and from economic protection through restoration. Weekly references exclude 13 right-censored growth opportunities, one without a fill and two restricted returns. Same-state weeks overlap and are not independent controls. Whipsaw means opposite posting within 21 common price steps, independent of profit.

Three of 11 spells beat the unchanged growth allocation. Median matched effect −1.32 pp, equal-spell mean +0.63 pp. Across equal opening units gross positive effects totaled 21.49 pp and gross shortfalls 14.60 pp, an arithmetic sum, not cumulative wealth. The 2008-05-27 through 2009-06-01 spell contributed 55.94% of absolute differences. Excluding it turns the sum from +6.89 to −13.30 pp. No compounding, trading at the trough or post hoc exclusions.

That 253-session spell saw C fall 50.08% from the defensive fill to its low. The defensive position cushioned 29.46 pp at that mark. C then gained 40.20% to restoration versus 13.60% for defense (33.82% participation). Net to restoration C −30.01%, G +3.38%, actual defensive position −9.83%, advantage +20.18 pp. C then beat G by 9.02 pp over the next 63 sessions. Median rebound participation across spells 41.09%. All 11 restorations occurred before C regained its prior running peak. Five prior peaks were regained later and six recovery observations were censored at cutoff. A trough, restoration, full recovery and profitable subsequent trade are different labels.

Four exit and five return overlap clusters, five jointly. Connecting both legs to each parent spell leaves three groups. Economic independence unknown. No inference, fitted C02/C03 comparison, calibrated signal, rare-call claim or advancement. Holm placeholders are missing-test bookkeeping. No 126-session reserve or payroll-cohort substitute. An earlier return could increase exposure to further losses, as seen after 2007-12-10 and 2008-05-19. Nothing here selects a new timing rule.

## Verification record

166 inherited and 17 C04 tests passed. C03 initially ran from the parent directory and failed to locate its JS oracle. Running from its documented directory resolved this. An initial synthetic fixture mistakenly expected a third unrestricted January allocation. Kept the rejected case and moved the successful case across month-end. A sparse frame test revealed missing off-signal posting updates in the reference counter. Fixed before the empirical run by iterating both pricing and observation dates. Independent weekly grouping and a separate floating-point unit path matched 22 switches, endpoints and 11 spells. Repeated results were byte-identical.
