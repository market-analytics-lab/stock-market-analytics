# C07 • What can we learn from separated green candles?

[Freeze](DESIGN.md) 4b6f2f7, implementation 69c79a1. Track C discovery. **No independently admitted candle history.** The archive count is possible, candle forecast performance is unavailable. Four separately frozen close controls were scored. Nothing advanced. [Future proposals only](NEXT.md).

## Original research and source chain

[Original generator](../../../generate_spx_candle_report.cjs) lines 31–72 and 75–160 builds masks one to three trading sessions before manually assigned dH/dL/JH/JL/RH/RL, signed bodies, absolute body/range, shadows from body endpoints, colors, formations, lags and sequences. At line 150 today's green, yesterday's red and the prior green are strict open-to-close tests. Line 151 is a different pattern and was not tested. No spacing adjustment. Its 31-session warm-up and the [expanded](../../../spx-candle-advanced.cjs) nine-valid-bar guard were combined for a mechanical audit. Expanded discovery itself uses 65 warm-up sessions and omits rare RH/RL fits. High-low range must exceed .011. The original scorer ranks support-filtered rules with a Wilson lower bound relative to baseline times square root of distinct target coverage. Expanded discovery also reranks validation finalists. [Prior audit](../phase1/AUDIT.md) reports 43,266 and 205,892 candidates, 1,020 expanded inputs, up to 300 finalists per class, and first-listed JL results 0/11 and 0/8 on previously summarized later labels. No rerun or access to those labels. Historical selection, dependent rules and sparse hits prevent naive inference. C07 Holm cannot repair the old search. The frozen three-session price outcome, phase and interaction are new. A HUMAN label has unknown recognition. No PIVOT or later annotation is used. ONLINE is the C02 causal 8% alternating confirmation, unrelated to identifying a human JL.

[Backfill](../../../backfill_spx_daily.py) reads Yahoo ^GSPC via vijinho/sp500 fallback, rounds to cents, checks envelopes, merges newer bars. The later bridge is outside scope. No proof of historical open construction, original field-level source versions, unrounded values, revisions or contemporaneous release. Uses Close not Adj Close, price index without reinvested dividends. Physical byte cutoff and C05 close digest. [Audit](audit.csv) includes all sessions within each era, comparing opens across era boundaries. Maximum gap seven calendar days. All 13,553 dates previously matched X01's calendar, no duplicate, invalid or missing field or finer-than-cent values. All 1,255 near-flat records are identical OHLC, including all 1,217 before 1962. No filled wicks. After warm-up and context, 1,373/12,165 mechanical matches (11.29%). These are daily candidate counts only, no match outcomes, cycle IDs or forecast joins. In 1997–2005 opens equal prior closes 2,188/2,265 vs 156/1,259 in 2006–10. Neither pattern proves fabrication or authenticity. Body signs can effectively duplicate close changes.

[Phase 1](../phase1/AUDIT.md) requires independent field checks by era. A Stooq request returned browser verification, a public Investing-style CSV began in 2015, and other same-feed or undocumented mirrors did not establish independent coverage. [Cboe](https://cdn.cboe.com/api/global/us_indices/daily_prices/SPX_History.csv) is date and level only. No eligible OHL reference established. To reopen, independently verify dated index definitions, opens, highs and lows across evidence-backed eras, vendor flags, corrections and conventions, then separately freeze adequate training and evaluation windows. No post hoc substitution.

[Cross-check](quality.json): Cboe from 1975, 8,877 exact and 8,982 within .01 of 9,085 common dates. The 1985-09-27 Cboe-only date coincides with [Hurricane Gloria closure](https://www.washingtonpost.com/archive/business/1985/09/28/hurricane-closes-markets/2490d2c9-741a-4ded-9b67-8b87702ab0e7/). [An SEC filing](https://www.sec.gov/Archives/edgar/data/777001/000114420407004430/v063959_424b2.htm) corroborates the archive-only 1999-12-31 level. Largest absolute difference 31.09 on 2000-12-22, Cboe equals archive open. Cause unresolved. No calendar or level patched, no exclusions by outcome. Close results conditional on finalized project series.

## What was actually measured

[Scores](results.csv) use 2,607 mature nonoverlapping forward returns across 42 parent groups, 1,429 advances (54.81%). Last Dec 30 2010 forecast censored. Every third session, annual refits, 31 supported folds. Extreme confirmation uses only information at or before issuance. The 358 lag flags spanned 36 cycles, 191 true and 167 false, precision 53.35%, detection 13.37%, false alarm ratio 46.65%, false positive rate 14.18%. No model reached .80. Empty precision undefined. No high-confidence study. No historical shape through the estimator. [Tests](trials.csv): all four gains negative, adjusted p=1 each. L/B1 and D/P both had negative intervals at both lengths and after every single group deletion, but the one-sided hypotheses tested improvement, not harm. No retrospective reverse test. Phase and interaction intervals cross zero. No evidence of incremental skill. No TSP wealth or savings calculation. Cycles are dependence units, not guaranteed independent events. Resampling conditions on fitted forecasts. Unresolved revisions and reuse across studies limit claims.

[Counts](summary.json) list groups with down/up outcomes, phase 0/1, then (phase,lag) 00,01,10,11. Cell sizes follow the same order. Events use zero-based parent cycle, phase 1 after low confirmation, lag 1 for positive/negative/positive close changes, y=1 for strict net rise. Timestamps Eastern, modeled finalization at 20:00. Calls and fixed calibration bins in CSV. Missing tests reserved as one for adjustment, blank reported estimates. No claim of historical independence or trading value.

## Reproduction

Bash from root, Python 3.12, NumPy, SciPy, inherited pandas and Node. Keep inputs external. Pin the Cboe prefix, stop on drift. If that receipt is unavailable, replay controls from the independent project clip via phase6b/clip.py. No need to reacquire for each run.

```bash
set -eu
umask 077
sha256sum --quiet -c research/tsp/{phase1,phase4,phase5,phase5r,phase6a,phase6b,phase6c,phase6d,pilot,phase6e,x01,phase6f,bp1,phase6g}/SHA256SUMS
cd research/tsp
export OPENBLAS_NUM_THREADS=1 PYTHONPATH=src
for suite in tests phase5 phase5r phase6b phase6d; do python -m unittest discover -s "$suite"; done
PYTHONPATH=src:phase5r:phase6a python -m unittest discover -s phase6a
(cd phase6c && PYTHONPATH=../src python -m unittest discover)
(cd pilot && PYTHONPATH=../src:../phase6d python -m unittest discover)
(cd phase6e && PYTHONPATH=../src:../phase6b python -m unittest discover)
(cd x01 && PYTHONPATH=../src python -m unittest discover)
cd phase6f
export PYTHONPATH=../src:../phase6b:../phase6e:../phase6c
python -m unittest discover
cd ../bp1
PYTHONPATH=../src python -m unittest discover
cd ../phase6g
export PYTHONPATH=../src:../phase6b:../phase6e:../phase6c:../phase6f
python -m unittest discover
tmp=$(mktemp -d)
python clip.py > "$tmp/clip"
node parity.cjs < "$tmp/clip"
curl -fsSL https://cdn.cboe.com/api/global/us_indices/daily_prices/SPX_History.csv -o "$tmp/cboe"
python candles.py "$tmp/cboe" "$tmp" < "$tmp/clip"
python forecast.py "$tmp" < "$tmp/prices"
python readback.py "$tmp" < "$tmp/prices"
for file in *.csv *.json; do cmp "$file" "$tmp/$file"; done
```

259 inherited and 16 new tests passed. Initial short-prefix fixture exposed missing warm-up validation. Required complete 21 returns, 13 months and 39 prior weeks before any historical forecast. No parameter or trial change. Independent Node parity on unlinked counts and Decimal/integer clock, outcome, six score, four gain and first-year Newton baseline checks passed. No raw archive, date-linked candle flags or private records committed.
