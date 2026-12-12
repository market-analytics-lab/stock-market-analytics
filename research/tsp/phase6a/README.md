# C01 • Can an original watch still be used?

Track C timing audit v1, 12 December 2026. [Plan](../../../RESEARCH_PLAN.md) · [A held](../phase5r/A.md) · [B design only](../phase5r/B.md) · [C roadmap](../phase5r/C.md). No post-2010 tactical evaluation, outcomes, return calculations, model fitting or parameter selection. No admission change. A usable posting says nothing about predictive skill, a target already reached, or direction of trade.

## Reproduce from the repository root

Use full Git history and the existing research Python environment with Eastern time zone data. Keep intermediate metadata outside Git.

```sh
set -eu
sha256sum --quiet -c research/tsp/phase{1,4,5,5r,6a}/SHA256SUMS
cd research/tsp
export OPENBLAS_NUM_THREADS=1 PYTHONPATH=src
for suite in tests phase5 phase5r; do python -m unittest discover -s "$suite"; done
export PYTHONPATH=src:phase5r:phase6a
python -m unittest discover -s phase6a
tmp=$(mktemp -d)
python phase6a/timing.py > "$tmp/grid"
cmp "$tmp/grid" phase6a/synthetic.csv
python phase6a/clip.py > "$tmp/labels"
python phase6a/history.py --events < "$tmp/labels" > "$tmp/history" 2> "$tmp/events.jsonl"
cmp "$tmp/history" phase6a/history.json
wc -l "$tmp/events.jsonl"
```

Executed 95 + 10 + 10 prior tests, 18 C01 tests, no failures. Includes 1,680 synthetic delay cases checking nonincreasing opportunity with later knowledge, source parity, receipt after cutoff hour, holidays, missing calendar, access closure, date clipping, ambiguous provenance and deterministic grid. [360 synthetic rows](synthetic.csv) · [Historical metadata](history.json).

## Source and missing evidence

[README](../../../README.md#L134-L143) defines dH/dL moderate high/low, JH/JL major high/low and RH/RL bear-market high/low. Subjective closing-price labels. No reproducible manual threshold, exhaustive negative sample, tie resolution for extrema or timestamped recognition log established. RH/RL have no outgoing rule. Preserve these as cases. [Timing code](../../../spx-turning-points.js#L192-L245) iterates recent then prior, last assignment wins per date, sorts and projects from the latest point only. This audit enumerates each potential anchor separately without matching, superseding or predicting any subsequent event. It cannot reconstruct the actual sequence of displayed watches.

|ID|Transition|Inclusive days|Comment gaps|Anchors|Verified|Unknown|Beyond cutoff|
|---|---|---|---|---:|---:|---:|---:|
|1|dH → dL|8–10|8|23|0|23|0|
|2|dH → dL|22–35|22, 34, 35|23|0|23|0|
|3|dL → JH|20–25|20|23|0|23|0|
|4|dL → JH|40–68|40, 68|23|0|23|1|
|5|JH → JL|48–62|48, 62|9|0|9|0|
|6|JL → dH|60–68|64, also 204 outside|9|0|9|0|

All six are hard-coded exploratory fits to selected gaps per header and comments. Exact edge-selection procedure unknown. No inference of systematic derivation or real-time registration. Rule lines identical in a7c612d and 0474768 (grep 'startDays: ' then sha256sum, bac772d447c4d7c434d664357633ebe0a8eb883293e7c67a3372210a52e4cdff). Preserve 204 without expanding rule 6.

Git path history through 0474768, filtered to dates through 2010 before analysis. First source version a7c612d (20 Nov 2026) has zero eligible rows. On 23 Nov 2026 b269819 adds 54 and 690ef7d adds 14. No eligible duplicate dates, deletions or reclassifications in these snapshots. This is first observed presence in this file only. Git dates are recorded metadata, no evidence of author knowledge at the pivot or publication to a participant. No claim about private notes, unmerged branches or earlier sources. The clipping process emits only date/code rows in original order plus version metadata. No dashboard scripts executed. Exclude machine guesses and local browser marks.

1997-02-18 through 2010-11-16 contains 68 labels including two RH and two RL. 64 candidate anchors, 110 window instances, 109 end within the date boundary. Censoring overlaps unknown recognition. **Full, partial, expired, remaining exchange and posting counts unavailable for every historical rule**. Zero verified forecasts is an evidence count. None admitted for trading. No validated daily calendar or NAV availability assumed before or after fund inception. No historical time imputation.

## Clock contract and interpretation

HUMAN event export key = namespace, version, anchor, code, rule. First source appearance is separate. Objective confirmation, actual human annotation, documented receipt, first eligible forecast, submission and posting remain null. Never use a later correction to overwrite an earlier claim. Retain ordered source snapshots. Future releases need independent evidence of availability and version links. PIVOT and ONLINE require distinct identifiers. All date boundaries inclusive Eastern calendar days from original anchor, never from recognition.

Synthetic timing.py accepts aware recognition and receipt instants plus a dense date map of exchange, permissible request and pricing flags. Require both times, take later, first completed exchange decision at or after knowledge at 20:00 Eastern, first allowed 10:00 submission thereafter, first pricing date on/after request plus lag. Fields truncated at original end, no later forecast or posting looked up. Censored if end exceeds study boundary, incomplete if calendar gaps, unknown when evidence missing. No terminal classification in these cases. Otherwise days and sessions count strictly after forecast date within original interval. Slots count distinct reachable in-window posting dates across alternative first requests including pre-window submissions. Full covers all pricing dates, partial some, expired none including operational closure. Earliest posting may precede start. A skipped first request and 1/2/3 extra pricing sessions are separate stresses. A lag can shift an access gap. No simultaneous trades or guarantee of account permission.

Synthetic Monday 2009-09-14 with weekday exchange, federal payroll holiday exclusions from pricing and access, request-only outage day 45. Hypothetical eligible account with available transfer capacity. No historical calendar validation. Fixed delays in days including longer 55, 62, 150 and 365 illustrations. Day 7 recognition leaves rule 1 three sessions and 3/2/1/0 posting choices under lag 0/1/2/3. Day 30 leaves rule 2 three ordinary choices, none at +3. Calendar alignment matters. Counts are neither frequencies nor forecasts.

## Recognition methods and handoff

[Monthly engine](../../../spx-pattern-engine.js#L58-L145) uses a different label family. Centered ±2 months, 6% reversal within six, incoming 2.5% over six for moderate. Major ±5, 16% reversal within twelve and 5% incoming, overrides moderate on same side. Incoming ratios use price/prior minimum for highs and prior maximum/price for lows, less one. All labels wait 12 subsequent rows. Require completed months independently because code uses raw length. Four logistic forecasts ask about the next three months with 15-month maturity, minimum 240 training rows and 60-month refits. A forecast is distinct from label confirmation. Even five future months exceed 62 days. All six expire before full monthly label availability.

Ask the author for dated originals and revision chains, provisional versus final definitions, rules for close versus intraday, ties and overlapping categories, missed or withdrawn calls, window derivation and alternative ranges tried, treatment of 204, supersession policy and intended action before versus inside each watch. Request redacted time-zone-aware records with receipt evidence and usage permission.

Future only. C02 use separately identified directional changes at reversal close, with extreme date retained and risk entry delayed until confirmation. Fixed right-bar swings wait for their last bar. Trailing trend crossings or provisional alerts may be earlier, may reverse, and need independent IDs. C03 enforce completed labels and calibration maturity. C04 separate defensive posting and feasible reentry. C05 analogs and symmetry require known legs and prefix-only alignment. C06 use causal filters and filtered regimes. C07 delay candle context until both candle and phase are known. No promotion or novelty claim.
