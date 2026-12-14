set -eu
umask 077
sha256sum --quiet -c research/tsp/{phase1,phase4,phase5,phase5r,phase6a,phase6b,phase6c,phase6d,pilot,phase6e,x01,phase6f,bp1,phase6g,ax1}/SHA256SUMS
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
cd ../ax1
export PYTHONPATH=../src:../x01:../phase6b:../phase6e:../phase6c:../phase6f
python -m unittest discover
D=${X01_PRIVATE:?}
mkdir -p "$D"
base=https://mba.tuck.dartmouth.edu/pages/faculty/ken.french
function fetch_x01_receipt() {
  if [ ! -f "$D/$1" ]; then curl -fsSL "$2" -o "$D/$1"; fi
}
fetch_x01_receipt ff.zip "$base/ftp/F-F_Research_Data_Factors_daily_CSV.zip" &
fetch_x01_receipt month.zip "$base/ftp/F-F_Research_Data_Factors_CSV.zip" &
fetch_x01_receipt olddaily.zip "$base/ftp_202412/F-F_Research_Data_Factors_daily_CSV.zip" &
fetch_x01_receipt old.zip "$base/ftp_202412/F-F_Research_Data_Factors_CSV.zip" &
fetch_x01_receipt cpi.csv 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCNS' &
python ../phase6b/clip.py > "$D/dates"
wait
(cd ../x01
 python run.py "$D" "$D/out"
 python verify.py "$D" "$D/out"
 python check_stats.py "$D/out"
 for f in results.csv summary.json omissions.csv panels.csv;do cmp "$f" "$D/out/$f";done)
python study_ax.py "$D" "$D/ax"
python audit_ax.py "$D" "$D/ax"
for f in results.csv folds.csv distribution.csv inference.json;do cmp "$f" "$D/ax/$f";done
sha256sum "$D/ax/events.csv"
