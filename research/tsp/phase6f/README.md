# C06 • Can multiscale history improve a three-month downside forecast?

Track C historical discovery only. [Parent](../phase5r/C.md) fixed methods but left the outcome open. [Design](DESIGN.md) 2e4c45b chose the endpoint and trials before extraction. Implementation a9a79d0. Numerical correction 8285441 before forecasts. Prior [X01](../x01/README.md) and [C05](../phase6e/README.md) motivated whipsaw research and simple controls. Neither supplied measurements. No trading, regime tuning, retrospective breaks or label mining. HUMAN, ONLINE, PIVOT, the six windows and the 204-day exception remain separate and untouched.

## Evidence and decision

**None advances.** A lower SPX close three months later occurred for 127/369 scored month-ends (34.4%). This tests net direction only. The data cannot distinguish a rapid rebound from uninterrupted gains at the same endpoint. There were 39 connected decline groups, not 127 independent cycles. Of 274 resampling units, the other 235 were single negative origins. Dependencies can persist between groups. Three forecasts from October–December 2010 were issued and censored. No folds failed support. No later prices, TSP results or proxy substitutions.

|Addition to conventional B1|Brier (lower better)|Relative error reduction|12-cluster 95% gain interval vs B1|Raw p|Holm p|
|---|---:|---:|---:|---:|---:|
|None|.225903|—|—|—|—|
|Haar energy|.225078|+0.365%|−.003020 to .004184|.3373|1|
|Variogram slope|.226593|−0.305%|−.007849 to .005310|.5921|1|
|Filtered volatility|.226123|−0.098%|−.000929 to .000397|.7410|1|
|Variance alarm|.225631|+0.120%|−.002006 to .002425|.4077|1|

[All scores](results.csv) include B0 prevalence (.229032), L1/L3 lag returns (.226805/.227025), T1/T3 volatility (.227135/.227955), log loss, ROC area, average precision and calibration. Even the two extensions that lost to B1 beat their added conventional controls by point estimate. Beating a weaker control alone is insufficient. H raised ROC area from .541 to .566 but slightly worsened log loss and its calibration slope was .483 (ideal 1). [Bins](calibration.csv) have lower-inclusive cutoffs. H and B1 had no predictions at or above .60. No high-confidence claim.

[Contrasts](contrasts.csv) report Brier gain as reference minus candidate. All 13 intervals cover zero at both lengths. All 14 Holm values equal 1 at each length. M trailed C by .000492. [Report](report.json) includes all gains after omissions in [episode](episodes.csv) order and calendar order (1980–84 through 2005–09, then 2010). H remained positive against B1 after each single decline group deletion (minimum .000436), but turned negative without 1980–84 (−.000234). Excluding 2005–09 strengthened it to .002495. C reversed after removing group 4 (October 1981 origin through July 1982 final target). Largest absolute positive-group shares for H/V/M/C vs B1 were 25.9/17.6/11.5/14.7%. These fixed-forecast diagnostics remove origins, not training observations. Block uncertainty conditions on the fitted forecasts. Family control covers C06 only.

[Regime panels](regimes.csv) are descriptive, overlapping across definitions. High filtered volatility had 60/180 lower closes vs 67/189 low. Recent alarms had 14/45 vs 113/324 without. Prior completed week at or below its 39-week mean had 53/122 vs 74/247 above. A positive latest month had 78/226 vs 49/143 otherwise. Volatility can accompany both rallies and declines. No conditional rule was tested. H energies correlated .61/.60/.61 (rounded approximately) with 21-session volatility for the first two and 64-session volatility for the last. Mean V .91782 vs 999 block sign surrogates .93138 (central range .85683–1.00207, raw p .734). Equally spaced log lags make the middle point's slope weight zero. Sign flips also disrupt drift. No evidence here of an exceptional scaling slope or useful persistence. See [separate proposal](FUTURE.md).

## Audit and reproduction

C02 clip SHA-256 3f878bd68182ca733fca6594a427c38cfa6ff2ab7b056b5ac7ef4cdb2ee93f64. 13,553 completed daily observations from March 4, 1957 through December 31, 2010. Calendar reconstructed from the archive, independent date comparison in X01. Modeled Eastern availability, finalized prices and historical corrections limit point-in-time claims. 624 monthly feature rows from 1959. [States](states.csv) contains 52 ordered annual fits with no bound contacts. Occupancy is the fraction of sessions filtered high, ranging from zero to 96.84%. Persistent ordering does not imply a stable economic regime. 114 daily alarm crossings on the full input after warm-up. [Forecast fits](fits.csv) use 249–609 mature targets with training-only scaling. Private events.csv contains only derived fields including estimates, forecast clocks, outcomes and group IDs. An episode may include intervening non-declines. No raw prices distributed.

First attempt at a9a79d0 stopped during pre-forecast state fitting with an abnormal L-BFGS-B line search. 8285441 differentiated the identical objective analytically in RMS units, verified against central differences. Unchanged model, bounds, start, tolerances and gate. No results discarded. Corrected run took 3.8 s, peak RSS about 113 MiB. 226 inherited + 19 new unit tests passed (18 initially then added the gradient check). Independent verify.py uses signed dot products, OLS, Gaussian log odds, separate alarms and labels, a Newton solution for 12 baseline forecasts and independent score and Holm calculations. All passed. No further studies.

Bash from repository root, Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0, inherited pandas and Node. Use a clean checkout. Exact comparisons assume the same platform and numerical libraries. Keep the output outside Git.
```bash
set -eu
umask 077
sha256sum --quiet -c research/tsp/{phase1,phase4,phase5,phase5r,phase6a,phase6b,phase6c,phase6d,pilot,phase6e,x01,phase6f}/SHA256SUMS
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
tmp=$(mktemp -d)
python ../phase6b/clip.py > "$tmp/spx"
python study.py "$tmp/run" < "$tmp/spx"
python verify.py "$tmp/run" < "$tmp/spx"
for f in *.csv report.json; do cmp "$f" "$tmp/run/$f"; done
```
