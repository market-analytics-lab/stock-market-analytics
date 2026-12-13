# C05 • Historical analogs and price-time symmetry

[Design](DESIGN.md) be1fab4 and [implementation](https://github.com/market-analytics-lab/stock-market-analytics/tree/2c2081a/research/tsp/phase6e) 2c2081a preceded C05 outcomes. [Machine results](results.json) • [Scores](aggregate.csv) • [X01 proposal](PROXY.md). Prior samples already studied. Track C only, no economic returns, no later outcomes. Track A remains held. The prior Track B finding that major defenses dominated five years motivates the question without selecting settings.

## Findings

135 ONLINE confirmations from 13,553 finalized closing observations. Three lacked warm-up and ten further origins lacked joint neighbor support. 82 candidate confirmations in 1980–2010. 1980/81/82 training contained only 16/17/18 negatives, excluding 3/5/4 forecasts. 1983 eligible with no origin. 70 paired forecasts from 1984-02-06 to 2010-07-26. No pending 91-day label, even though C02's final open-ended wait was censored. The last waiting time need not be known to establish no event within 91 days.

47 next confirmations within 91 days. 28/35 after high confirmations vs 19/35 after lows, a descriptive asymmetry. High confirmation means the market already fell 8% from the extreme. The next low confirmation requires an 8% rise from a subsequent running low. Neither confirms sustained recovery. HUMAN dH/dL (moderate), JH/JL (major), RH/RL (bear) and monthly PIVOT were excluded. [C01](../phase6a/README.md) preserves all six original calendar windows and the 204-day exception. No contemporaneous author timestamps inferred.

B1 Brier .203432. S .202181 vs L2 .198066. Standard E .199300 and D .199566 vs L1 .198739. Retaining amplitude Ea .202556 and Da .199055. All five additions improve B1 descriptively but lose to equal-count lag controls. Standard DTW lost narrowly to straight alignment. DTW beat straight alignment on centered unscaled paths. Standard E/D shared at least four neighbors 43/70 times and had equal votes 47/70. Direct votes alone all underperformed B1. S and E improvements reverse after at least one cluster omission. D and Da stay positive vs B1 under single deletions but neither clears L1. Nominally 36 C02 parent IDs including partial cycles, only eight connected clusters (1,10,2,2,16,6,12,21 origins). Fewer than 20. All 14 contrasts are descriptive. No bootstrap or inferential p-values, all placeholders one. Independent economic sample size unknown. No 80% alert classification or calibration claim.

Earliest scored example selected before outcomes. 1983-10-10 high confirmed 119 days later on 1984-02-06. Both standard five-match sets unanimously indicated another confirmation, yet none arrived by 1984-05-07. Never treat five votes as calibrated odds. No matching on outcome. The two ratios have overlapping distributions by target. They test predictive information in ratios, not a search around unity or a general disproof of symmetry.

## Reproduce privately

Python 3.12 with inherited NumPy, SciPy and Node. Bash from repository root. No raw observations or event-level file in Git.

```bash
set -eu
umask 077
sha256sum --quiet -c research/tsp/{phase1,phase4,phase5,phase5r,phase6a,phase6b,phase6c,phase6d,pilot,phase6e}/SHA256SUMS
cd research/tsp
export OPENBLAS_NUM_THREADS=1 PYTHONPATH=src
for suite in tests phase5 phase5r phase6b phase6d; do python -m unittest discover -s "$suite"; done
PYTHONPATH=src:phase5r:phase6a python -m unittest discover -s phase6a
(cd phase6c && PYTHONPATH=../src python -m unittest discover)
(cd pilot && PYTHONPATH=../src:../phase6d python -m unittest discover)
cd phase6e
export PYTHONPATH=../src:../phase6b
python -m unittest discover
tmp=$(mktemp -d)
python ../phase6b/clip.py > "$tmp/spx"
python evaluate.py "$tmp/run" < "$tmp/spx"
python verify.py "$tmp/run" < "$tmp/spx"
python audit_export.py "$tmp/run" < "$tmp/spx"
cmp results.json "$tmp/run/results.json"
cmp aggregate.csv "$tmp/run/aggregate.csv"
```

145 prior hash entries matched. 189 inherited plus 18 new automated tests passed. Corrected list subtraction in distance and a future-tail fixture that accidentally added a mature candidate before historical execution. One worker, 240,826 input bytes, 5.03 s, 65,044 KiB peak child RSS. First query verified independently using full matrix costs and separate eligibility, 20 neighbor distances and labels. Recomputed nine Briers and checked all 1,400 slots for time and overlap. Synthetic block reproducibility tested, no historical resampling. No failed trial hidden.

Scores use lower-is-better Brier, positive skill = 1 − arm/B1. Low/high columns are side-specific errors. E/D = Euclidean/DTW, suffix a retains amplitude. Trial difference is reference minus augmented error, share uses absolute group sums, deletion values are remaining means in chronological group order. Event file includes all candidate dates, status, ET issuance, ratios, modeled probabilities and pipe-separated ordered matched dates, distances and binary outcomes. No source closing levels. Clusters key paired evaluation only. Unavailable fields blank.

Future questions only. Separate direction conditioning from shape, test the incremental value of simple acceleration against a stronger conventional control, and require actual subsequent recovery or renewed loss as a separately frozen decision endpoint. No tactical translation, threshold search or departure from C06's registered program.
