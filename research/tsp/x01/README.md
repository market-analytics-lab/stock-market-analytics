# X01 • Long-history market proxies

[Design](DESIGN.md) edf05c4 and [implementation](https://github.com/market-analytics-lab/stock-market-analytics/tree/2604f78/research/tsp/x01) 2604f78 were committed before performance extraction. Verification 3927c10. [Prior pilot](../pilot/README.md) was dominated by one crisis, [C05](../phase6e/README.md) found no advantage over matched return controls. Neither supplied a parameter. Retrospective development only. No TSP returns, matching, account limits, cash flows or new policy. No later history in scores.

## Findings

One unit grew to 562.75 (monthly) or 578.82 (weekly), vs 395.04 for annual 80/20 and 725.70 all equity. Growth and worst loss favored both rules vs 80/20. No advancement. Primary Holm p=.1334 for both. All three block lengths failed adjusted significance. Both missed the primary growth lower bound. Suppressing the early-2000s defenses reversed the sign of both depth advantages. The weekly sign also reversed for the 1970s and last crisis clusters. Removing the final cluster still left 446.29 and 513.14 units. This removes related orders including later reversals, not all crisis returns. Every single omission retained a wealth lead over B80. Top three clusters explain 67.8% and 64.7% of absolute active cluster score. Distinct clusters (28/36) are independence candidates only. Omissions are diagnostic, not executable strategies.

Monthly and weekly defenses beat continued equity in 12/51 and 25/107 full spells. Median equity rebound already elapsed at restoration 8.59% and 4.43%. The weekly portfolio still held 40% at defensive target. False exits use the 63-session loss criterion, not the sign of spell value. During 11 crash months equity averaged −13.05% geometrically against −6.89% monthly rule and −8.81% weekly. In 11 surge months these figures were +12.22%, +4.55%, +8.21%. No recession dating was added after results. Consider independent confirmation of regime and reentry ideas in future C06/C07. No evidence on incremental deposits or BP1. Do not translate proxy findings into live instructions.

## Data admission and limitations

Downloaded 13 December 2026 UTC, official free research downloads. [French data library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) and [factor definitions](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library/f-f_factors.html) credit Fama and French. Broad value-weighted US equity and one-month Ibbotson bill proxies. The published daily RF is a month-equivalent simple daily rate, rounded, not a daily executable yield. Its realized value is used only for accounting. Mkt−RF plus RF can also inherit daily rounding. The later bill source change is outside scope. Current files incorporate historical revisions. No vintage publication or tradeable close guarantee. Data library copyright notice, no blanket redistribution license assumed. Private inputs only, publish derived summaries. [BLS via FRED CPIAUCNS](https://fred.stlouisfed.org/series/CPIAUCNS) U.S. city average all items NSA, monthly, 1982–84=100, positive complete 1,008 months. December 2010 agrees with the earlier snapshot at 219.179. Deflator 10.19437 (December 1946–December 2010). No inflation in orders.

Primary 202610 CIZ, ex-date reinvestment. [December 2024 archive](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library_202412_archive.html) FIZ monthly reinvestment at month-end. Daily/monthly comparisons are within-vintage. Median absolute current equity/bill discrepancies 4.25/4.02 bp. One equity outlier −40.04 bp September 1931 outside precision bounds, unresolved. This date predates the first retained lookbacks by over 14 years, scaling subsequent levels equally. No repair. In 1947–2010 all monthly observations pass the rounding envelope. Maximum discrepancies 18.07/13.00 bp and signed mean −0.66/−0.79 bp monthly, potentially material over 64 years. Daily RF shown to .01 percentage point vs .001 in FIZ. 19,207 daily equity values and 18,379 bill values differ across releases (includes precision effects). Vintage comparison is a sensitivity, not independent verification. No counterfactual smoothing of RF.

22,229 trading days, 1,135 Saturdays through May 24, 1952, no Sundays. Two gaps over five calendar days, [1933 suspension](https://www.bridgewater.com/big-debt-crises/principles-for-navigating-big-debt-crises-by-ray-dalio.pdf) and [September 2001](https://www.sec.gov/investor/mktrecovery.shtml). Only 28 Wednesdays traded in 1968, consistent with [paperwork interruptions](https://public-inspection.federalregister.gov/2015-32755.pdf). Both daily releases agree on dates, 13,553 sessions match the project SPX date inventory from March 1957. Dates before then lack full independent confirmation. Completed periods depend on a schedule reconstructed from observed dates. No missing prices filled. A final close cannot trigger a fill beyond cutoff.

## Reproduction

Python 3.12 with NumPy, SciPy, pandas and inherited Node environment. Bash at repository root, private absolute directory outside Git. Reuse the originals if available. Source files change over time. A digest mismatch stops reproduction and requires a separately versioned admission, never silently replace. No credentials. URLs and private receipt digests in [intake](intake.py) and below.

```bash
set -eu
umask 077
sha256sum --quiet -c research/tsp/{phase1,phase4,phase5,phase5r,phase6a,phase6b,phase6c,phase6d,pilot,phase6e,x01}/SHA256SUMS
cd research/tsp
export OPENBLAS_NUM_THREADS=1 PYTHONPATH=src
for suite in tests phase5 phase5r phase6b phase6d; do python -m unittest discover -s "$suite"; done
PYTHONPATH=src:phase5r:phase6a python -m unittest discover -s phase6a
(cd phase6c && PYTHONPATH=../src python -m unittest discover)
(cd pilot && PYTHONPATH=../src:../phase6d python -m unittest discover)
(cd phase6e && PYTHONPATH=../src:../phase6b python -m unittest discover)
cd x01
export PYTHONPATH=../src
python -m unittest discover
D=${X01_PRIVATE:?}
mkdir -p "$D"
base=https://mba.tuck.dartmouth.edu/pages/faculty/ken.french
function fetch_x01_receipt() {
  if [ ! -f "$D/$1" ]; then curl -fsSL "$2" -o "$D/$1"; fi
}
fetch_x01_receipt ff.zip "$base/ftp/F-F_Research_Data_Factors_daily_CSV.zip"
fetch_x01_receipt month.zip "$base/ftp/F-F_Research_Data_Factors_CSV.zip"
fetch_x01_receipt olddaily.zip "$base/ftp_202412/F-F_Research_Data_Factors_daily_CSV.zip"
fetch_x01_receipt old.zip "$base/ftp_202412/F-F_Research_Data_Factors_CSV.zip"
fetch_x01_receipt cpi.csv 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCNS'
python ../phase6b/clip.py > "$D/dates"
python run.py "$D" "$D/out"
python verify.py "$D" "$D/out"
python check_stats.py "$D/out"
for f in results.csv summary.json omissions.csv panels.csv; do cmp "$f" "$D/out/$f"; done
```

207 inherited tests and 19 new passed. 155 inherited checksum entries passed. Full study run 3.27 s, peak child RSS 43,916 KiB. Independent calendar and cumulative-return segment arithmetic reproduced 7 × 769 base monthly values, daily maxima, RMS and all defensive entry dates. Additional diagnostics verified growth, real deflation, 649 starts, mean effects and Holm corrections, 120 checkpoints. The first attribution equality check exposed one flat equity segment in the 1990 monthly defense. Added flat_log and a regression fixture, rebuilt two base episode tables and verified all original fields unchanged. No portfolio, label or inference modification. No other failed numerical tests.

## Outputs

- results.csv contains 49 case/arm rows. Returns are fractions, wealth per starting unit, drawdowns positive magnitudes. Mean equity uses beginning of return interval. Recovery sessions for an unrecovered major drawdown are elapsed to cutoff only. Longest counts peak-to-recovery intervals including open tails. Bills have no peak loss. Moves exclude unchanged target resets. Separate costs, delays and archived release, no combination.
- summary.json holds data checks, support gates and bootstrap arrays in order B10 R, F39 R, B10 annual active log, F39 annual active log. Raw and Holm arrays span first two, floor spans final two. Negative lower limit means losses relative to B80 are compatible with the sample. No unpaired wealth resampling.
- panels.csv gives annual returns and era CAGR. Alphabetic rows are geometric monthly rates for predeclared states. Inflation uses prior available calendar-month index level ex post. Crash/surge are current-month descriptive extremes. Categories overlap.
- omissions.csv reports paired score after deleting cluster months and full score replay without that intervention. Cluster spans include recovery or censoring for scores. Dates shown are first and last intervention, not necessarily end of index recovery. A restore stays in place. Relative wealth factors are not additive.
- Local episodes.csv lists spells, avoided, missed and flat log contributions, restoration lag from in-spell low. rolling.csv has real multipliers (deflator) and nominal wealth. curves.csv and bootstrap checkpoints stay local. Do not redistribute recoverable raw series.
