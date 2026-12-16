set -eu
umask 077
sha256sum --quiet -c research/tsp/bp3/SHA256SUMS
if [ "${BP3_ONLY:-0}" != 1 ]; then bash research/tsp/pv3/reproduce.sh; fi
cd research/tsp/bp3
export PYTHONPATH=../src:../x01:../bp1:../bp2:../phase6d OPENBLAS_NUM_THREADS=1
python -m unittest discover
root=$(mktemp -d)
echo "Private outputs $root"
cp "${FF_ZIP:?absolute pinned daily zip required}" "$root/ff.zip"
python ../phase6d/clip.py "${TSP_CSV:?absolute original supplied file required}" > "$root/nav"
python ../phase6b/clip.py > "$root/spx"
python matched.py "$root" "$root/out"
python verify.py "$root" "$root/out"
python report.py "$root/out"
for file in aggregate.csv audit.json cycles.csv environments.csv; do cmp "$file" "$root/out/$file"; done
(cd "$root/out" && sha256sum paychecks.csv years.csv) | cmp - derived.sha256
