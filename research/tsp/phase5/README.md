# Phase 5A • Hold historical scoring

[Decision](decision.json) · [Matrix](matrix.csv) · [Sources](EVIDENCE.md) · [Date audit](dates.json) · [Registry](trials.csv) · [Invented-price rehearsal](synthetic.json)

Read these records together. The freeze covers readiness and a synthetic evaluator only. There is no authorized historical execution command. No locked tactical positions, scores, returns, p-values, episode counts, regime, exit or reentry diagnostics exist. Family placeholders are one by design. No empirical rejection or advancement. Retain the prior passive reference.

## Reproduce offline

From release root on Python 3.12.16, NumPy 2.3.5 and Node 24.24.0. Supply the original private TSP_CSV, TSP_CONFIG from Phase 3 and a fresh private directory OUT outside Git. Commands use one worker and no network.

```sh
set -eu
umask 077
for i in 1 4 5; do sha256sum -c research/tsp/phase$i/SHA256SUMS; done
cd research/tsp
mkdir -p "${OUT:?}"
export PYTHONPATH=src OPENBLAS_NUM_THREADS=1
python3 -m unittest discover -s tests
python3 -m tsp_research.development "${TSP_CSV:?}" "${TSP_CONFIG:?}" > "$OUT/dev.json"
cmp phase4/diagnostics.json "$OUT/dev.json"
python3 phase5/admission.py "$TSP_CSV" > "$OUT/dates.json"
cmp phase5/dates.json "$OUT/dates.json"
python3 phase5/registry.py > "$OUT/trials.csv"
cmp phase5/trials.csv "$OUT/trials.csv"
python3 -m unittest discover -s phase5
python3 phase5/rehearse.py > "$OUT/synthetic.json"
cmp phase5/synthetic.json "$OUT/synthetic.json"
```

Check config digest fafebe9548e27e42e271edd862fc5aed17ef5e499e3ca90ca11e03bed0f9974b. Original NAV digest 140caecc508e7807722584313615f5f907f1a59e3853e26f9d6809874abdfd23. Release hashes cover dependent manifests, scripts, input contracts, output and CPI. Recheck each dependent manifest. Never regenerate a hash to bypass admission.

## Trial and rehearsal log

1. Starting head fa2d828. Phase 1 and 4 integrity, 95 retained tests and development byte comparison passed. Date and CPI audit only. Matrix, registry and hold fixed in f28c5ed before any synthetic rehearsal. Registry lists 134 historical design entries including deferred studies. Each stress inherits its matched reference and both segment reports with continuous state. Shared passive controls and diagnostic slices do not expand the three-test family.
2. Synthetic construction attempt stopped before simulation on a calendar iterator returning date/flag pairs. Corrected to extract keys. No strategy edit. Successful rehearsal used only deterministic waves, synthetic fund values and invented CPI on a modeled calendar. No historical price loader called. 60 continuous paths, 415 modeled paychecks on the primary path, no-flow comparisons, fixed variants, calendar and all-C routing, passive and launch controls. Rehearsed 1/3 day lags, switched order, late reopening, missed request, unavailable release, alternate pay cycle, deposit delays and 5/10 bp overlays. 108 and 83 month split with one continuous ledger. Nine primary pair restarts and 216 fresh flat-account pairs check rolling machinery. Full tactical restarts for every possible month were not run. No-flow P3 matched B80-flow.
3. Three joint 9,999-draw bootstrap runs with frozen PCG64, block sizes and 40 batches per run. Verified first scalar draw against vector sampling and each first-batch accumulator digest. Temporary batch states discarded after checks. Retain batch files in a future admitted job. The invented repeated cycle produced 13 intervals per primary arm. P1 counts distinct posted defensive regimes, P2 counts episodes with deployment, P3 requires an affected deposit. Mechanical intervals are not evidence of statistical independence. Birth and recovery months may overlap. Review attribution on pending cross-episode orders before any real use.
4. Ten supplemental tests passed, including small drift, a full synthetic reverse trade with identical pre-price orders, delayed reentry, activation, prior-exposure rounding and reporting constraints. No historical trial attempted. The rehearsal deliberately sets clean=false and withholds the median. Block lower bounds exercise a conservative synthetic failure branch only. The historical gate requires the frozen direction check. Synthetic estimates have no economic interpretation.
5. Before any scoring, require admission, an approved historical adapter and separate frozen review of all month restarts, exposure controls from training only, fully matched stresses, unavailable-arm masking, delayed episode boundaries, adverse reentry, real household funding and regime definitions. Retain every trial. Do not relabel a synthetic success as market evidence. Preserve S1 equal annual budgets and the persistent staircase separately. Future match pacing requires its own registration.

## Dormant research

Keep dH, dL, JH, JL, RH and RL, all annotations, intervals, candles, monthly engine, Fabian and Coppock intact. Test later whether confirmed sequences improve reentry after a defensive exit, whether major-low ranks add information beyond drawdown and trend, whether spacing identifies accumulation opportunities, and whether prefix-only analogs or nonlinear interactions improve a fixed comparator. Separate loss avoidance, missed gains and reentry delay. Preserve [other tracks](../phase4/FUTURE.md) including survival, dynamic time warping, multiscale and wavelet analyses, hidden regimes, change points and calibration. Require independent event counts, prevalence, error bands, opportunity costs, multiple-testing correction and genuine prospective evidence for any 80% idea. No discovery here.
