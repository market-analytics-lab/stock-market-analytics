# C03 • Major-low prediction and probability calibration

[Protocol](DESIGN.md) frozen at 10ec5f7, code 7c6c213 before outcomes. [Machine results](results.json) include six trial slots, fold gates, coefficients, era panels and uncertainty. [Research rules](../phase5r/C.md) • [Author engine](../../../spx-pattern-engine.js) • [Historical source inventory](../phase1/DATA.md). Repository preregistration. This is previously exposed Track C development history, not a prospective trial. No model advanced.

## Reproduction

From a full checkout on research/tsp-strategic-allocation, Bash, Python 3.12.16 with NumPy 2.3.5 and SciPy 1.17.0, Node 24.24.0. Leave both price clips and monthly ledger outside Git. All intervals and tests come from the frozen run. Post-run check.py independently audits labels, chronology, grouped alerts, Brier, ROC and recalibration score equations without fitting another forecast.

```bash
set -eu
sha256sum --quiet -c research/tsp/phase{1,4,5,5r,6a,6b,6c}/SHA256SUMS
cd research/tsp
export PYTHONPATH=src OPENBLAS_NUM_THREADS=1
for suite in tests phase5 phase5r phase6b; do python -m unittest discover -s "$suite"; done
PYTHONPATH=src:phase5r:phase6a python -m unittest discover -s phase6a
cd phase6c
export PYTHONPATH=../src
python -m unittest discover
tmp=$(mktemp -d)
python clip.py > "$tmp/m"
python ../phase6b/clip.py > "$tmp/d"
python run.py "$tmp/m" "$tmp/d" "$tmp/out"
cmp results.json "$tmp/out/results.json"
python check.py "$tmp/m" "$tmp/out/ledger.csv"
sha256sum "$tmp/out/ledger.csv"
```

Reproduced twice with identical ledger SHA-256 9d1d4c26096f9e7a20ab9a8c09ff89a045c2130859c14a706fad3ca42631b8f1 and identical JSON. Native math libraries can affect last digits. 147 inherited and 19 new tests passed. Initially one synthetic expectation treated 130 to 110 as a major decline. That is 15.38%. Fixed the test and added 132 to 110 as major. No model change.

## What was replicated

1,680 reconstructed monthly averages from January 1871, plus 13,553 daily closes from March 1957 for controls only. Final cutoff December 2010. Price series from the pinned Shiller mirror and Yahoo-derived repository files, no dividend, vintage or complete early calendar claim. Both streams physically clipped before use. No post-2010 evaluation, TSP performance, manual labels or C02 forecasts. Monthly indices in JSON start at zero in January 1871. Fold last = last permitted monthly training origin. Target endpoints in ledger use month keys. Publication timestamps are modeled final-day 20:00 Eastern only. Historical release lags unavailable. All claims conditional on finalized inputs. The last 15 origins lack mature labels.

PIVOT JL uses a centered ±5 month minimum, previous six-month max divided by pivot at least 1.05, subsequent 12-month max divided by pivot at least 1.16 (source subtraction and float comparisons preserved). Forecast any JL in the next three months. This target includes a future rebound by construction. HUMAN and ONLINE remain distinct. The 16 original columns are four log returns, three-month acceleration, relative position to 12-month mean/max/min, two volatility measures, a 14-change RSI transform and five calendar terms. Preserve all cycles and collinearity. The longer volatility uses 13 log changes. Original training uses population scaling, SD floor 1e-7, ±5 clipping, 260 passes with declining step size and ridge .08.

R matches the original JS training row through i−15. The oracle changes only the start to the registered 1930 earlier replay and exposes internal arrays before UI calculations. All 1,654 eligible feature vectors, 1,642 pivot rows and 1,665 target rows agreed within tolerance. Maximum forecast discrepancy 3.33e−16 across 957 origins and four classes. R class order moderate high, moderate low, major high, major low. Major-low skill vs refit base −0.026% in 1930–89 and +5.629% in 1990–September 2009. Reproducing the formula does not confer contemporaneous availability.

The source filters complete separately but computes labels from raw length, so a partial final month could prematurely mature a label. Both replays clip first. The source chart combines classes and uses all scores retrospectively. We never use its threshold. U is the original uncalibrated model with the stricter last training origin i−16. Maximum absolute probability differences from R were .010105 and .000478 respectively. All analysis below uses U. B0 updates every month. Other models refit every 60 months. No post-outcome tuning.

## Results and limits

|Matched monthly sample|Positive windows / origins|Distinct pivots|U Brier|U skill vs B0|ROC / AP|
|---|---:|---:|---:|---:|---:|
|1930–89|72/720|24|.09045|−0.11%|.724 / .195|
|1990–Sep 2009|12/237|4|.04672|5.56%|.751 / .176|
|Entire period|84/957|28|.07962|0.76%|.729 / .184|
|1980–Sep 2009|21/357|7|.05384|4.31%|.733 / .159|

Counts merge adjacent positives and match unique target months. Independence between economic cycles remains unverified. Long-sample B0 Brier .08023, M monthly drawdown .07892. M had weaker ROC .611 despite better squared error. Depth and U logit correlation −.320. U gain over B0 .000609, 95% block intervals [−.005719,.005805] and [−.006160,.005277], raw p=.4357, Holm=1. Delete-one-positive gains −.001254 to .000812. Only this test supported. Other five p=1 entries are placeholders. Six slots, no positive conclusion.

K and joint model first admitted January 1980 (21 mature prior OOF episodes). All 357 common dates have only seven test pivots. K slopes .248–.273 compressed probabilities. K Brier .05563 vs U .05384, daily depth D .05519 and full conventional B1 .05374. K ROC .761 vs U .733 and B1 .785. Pooled ROC can change because the map varies by fold. K mean 9.76% vs actual 5.88%. Diagnostic reliability slopes are unstable. Empty strata and sparse episodes prohibit calibration claims. Primary conditional model MU .05512 vs M refitted on identical prior OOF rows .05617, improvement .001045, insufficient for inference. Standalone M uses a longer training history. No unique information established.

U passed the past-only decile threshold 37 times in 837 months from 1940. Seven hits, precision 18.92% vs 7.89% prevalence, detection 10.61%, false-alarm ratio 81.08%, false-positive rate 3.89%, 0.43 false calls per year. Median lead among hits two monthly indices. First alerts in 14 overlapping-call groups caught only two of 22 distinct targets. Thirty required groups absent. Only two ≥80% U scores over all 957 months, both during rank warm-up and both misses. No rare-signal claim. Empirical resampling cannot discover successes absent from a bin. Zero-width bands in sparse bins give no assurance.

## Future only

Preserve C02's nonlinear age-control question and defer combinations until each component earns independent support. Reentry requires a prior defensive posting, tradable matching dates, relative C/G performance, missed upside and remaining downside. Reserve deployment needs feasible purchase direction and matched exposure. Deposit routing needs identical receipts. Savings comparisons must match annual principal and preserve agency matching. The JL target measures a retrospective low by construction, not remaining return or profit. Keep Track A held and the evaluation sealed. No C04 execution.
