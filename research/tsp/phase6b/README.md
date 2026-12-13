# C02 | Market sequence and hazard findings

Track C historical development only. [Frozen protocol](DESIGN.md) cb409cb and [pre-run code](https://github.com/market-analytics-lab/stock-market-analytics/tree/6a4aaf6/research/tsp/phase6b) 6a4aaf6 preceded empirical extraction. [C program](../phase5r/C.md) and [C01](../phase6a/README.md) govern. [Results including fold ledger](results.json) and [life table](life.csv). One fixed run, followed by verification of the same predictions. No new model after inspection.

## Answer

Inconclusive. Session sequence features reduced mean spell-weighted three-class Brier error 3.84% relative to B1. Uncertainty includes harm. Results cannot identify an incremental timing mechanism or support a trade. Calendar and session results are highly dependent. No change to Track A, B, the author’s files or the sealed evaluation.

## Inventory

13,553 pinned finalized SPX closes from 1957-03-04 through 2010-12-31. Clip hash in results. The Yahoo-derived repository archive provides closing levels, no intraday recognition, point-in-time vintage or dividend claim. Observed session counts before 2004 lack independent full-calendar verification. Maximum calendar gap seven days. Dates and closes only. No future price read by analysis. Model time is 20:00 Eastern, no execution.

135 confirmations (68 lows, 67 highs). Initial low lacks an incoming swing. 134 complete legs and waiting intervals, 67 nonoverlapping paired cycles plus a final open wait censored after 158 days. Independent count unknown. Lag from extreme to confirmation median 27 days including initial event. Median wait between confirmations 69 days or 47.5 session steps. Different extrema can become observable at very different lags. No translation to dH/dL/JH/JL/RH/RL or matching against the six watches. The 204-day exception remains intact.

|Incoming leg|n|Move %, Q1 / median / Q3|Duration days Q1 / median / Q3|Median recognition lag|Median next wait|
|---|---:|---|---|---:|---:|
|Advance to high|67|11.28 / 15.27 / 34.34|30 / 78 / 288|34|51|
|Decline to low|67|−18.79 / −13.55 / −9.60|30.5 / 61 / 103.5|19|94.5|

|Prior leg|Next S|Next L|Censored|Median completed wait, days|
|---|---:|---:|---:|---:|
|Advance S|20|15|0|45|
|Advance L|25|7|0|55|
|Decline S|23|21|1|111|
|Decline L|11|11|0|74.5|
|Advance ≤91 days|22|12|0|37.5|
|Advance >91 days|23|10|0|75|
|Decline ≤91 days|23|22|1|92|
|Decline >91 days|11|10|0|97|

S below 16%, L at least 16% absolute extreme-to-extreme change. Size and duration panels reuse the same spells. These are descriptive counts, with terminal censor omitted from wait quantiles. Prior small and large declines preceded large advances in 21/44 and 11/22 completed cases. Shorter observed waits after large declines need not imply a stronger recovery. A high becomes confirmed only after a reversal down. A large next leg can already be partly realized at the origin. No price target, future profit or recovery probability estimated.

## Hazards and forecast verification

Across all 135 spells, first 13 weeks produced 66 small and 18 large next confirmations, 51 still waiting. At week 13, 7 events among 58 at risk. Survival 37.78%, cumulative incidence 48.89% S and 13.33% L. See life.csv for complete weekly risk sets. Sparse tail descriptive only. These are inception-clock distributions. Forecasts below start at weekly landmarks including waits already underway, so long intervals supply more origins.

1980 had only 18 L training spells, excluding 53 origins. 1981–2010 supplied 1,581 forecasts, 79 spells in 40 paired clusters including boundary fragments. Among scored spells 46 ended S, 32 L, one censored. Full horizon required even for early events. No random splits. Training uses weekly rows with dependence, no independent-week inference. Comparison M failed every January. In 2010 LL had 17 and LLL five versus 20 required per transition. No fitted Markov probabilities. The p=1 slot is bookkeeping.

|Forecast|Spell-weighted Brier|Origin-weighted mean probabilities none / S / L|
|---|---:|---|
|Observed|—|.610 / .184 / .206|
|B0 mature prevalence|.891686|.591 / .218 / .191|
|B1 age and market controls|.702593|.565 / .188 / .247|
|S session augmentation|.675615|.567 / .185 / .248|
|D calendar augmentation|.675660|.567 / .185 / .248|

|Test|B1 less model|95% interval|Raw one-sided p|Holm p|Deleting one cycle|
|---|---:|---|---:|---:|---|
|S|.026978|−.006307 to .062068|.0617|.1851|.019178 to .031811|
|D|.026933|−.006517 to .062203|.0627|.1851|.019122 to .031791|

No advancement. Block intervals condition on fitted forecasts. Adjacent pairs can share market regimes, and 40 clusters limit inference. Deletion stability cannot eliminate joint cycle uncertainty. Session and calendar inter-confirmation gaps correlate .99997. Log age correlates .855 with raw elapsed sessions. Alternation forces the earlier direction. Added raw age can change the functional form of the baseline. This joint test cannot attribute improvement to sequence memory, amplitude or spacing alone. Model S overpredicts L by about 4.2 percentage points across origins. No parameter changes or preference between clocks.

## Verification and reproduction

From repository root, Bash, Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0. Use one BLAS thread. Keep derived per-event inventory outside Git. Its SHA-256 was 2d084a099cc63e0ad1082589b3f8a0b07670bdfc0a60af2785b02e7e4d84bf8a.

```bash
set -eu
sha256sum --quiet -c research/tsp/phase{1,4,5,5r,6a,6b}/SHA256SUMS
cd research/tsp
export OPENBLAS_NUM_THREADS=1 PYTHONPATH=src
for suite in tests phase5 phase5r; do python -m unittest discover -s "$suite"; done
PYTHONPATH=src:phase5r:phase6a python -m unittest discover -s phase6a
cd phase6b
export PYTHONPATH=../src
python -m unittest discover
tmp=$(mktemp -d)
python clip.py > "$tmp/eligible.csv"
python run.py "$tmp/out" < "$tmp/eligible.csv"
cmp results.json "$tmp/out/results.json"
cmp life.csv "$tmp/out/life.csv"
sha256sum "$tmp/out/events.csv"
python verify.py < "$tmp/eligible.csv"
```

133 inherited plus 14 C02 tests passed. Post-run verify.py matched 135 dates and sides via independent interval scans, replayed each confirmation prefix and checked horizon labels and probability sums. It reuses the frozen model fit and independently recomputes Brier arithmetic, not an independent model replication. Cross-platform floating point may vary.

## New leads only

- C02-F1. Separate a nonlinear elapsed-time control from genuine information in the prior spacing or amplitude. Require fresh protocol, multiplicity control and independent replication.
- C02-F2. Distinguish time until high confirmation from time to regain the previous peak after a large decline. Measure remaining downside after recognition rather than counting the reversal already experienced.
- C03 should first check whether loss depth alone explains major-low ranking and evaluate calibration. Different event definitions preclude transferring fitted probabilities. C04 should require an actual prior defensive posting and measure missed upside and premature reentry separately. No later study ran.
