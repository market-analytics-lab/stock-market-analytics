set -eu
umask 077
sha256sum --quiet -c research/tsp/{phase1,phase4,phase5,phase5r,phase6a,phase6b,phase6c,phase6d,pilot,phase6e,x01,phase6f,bp1,phase6g,ax1,bp2}/SHA256SUMS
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
cd ../bp2
export PYTHONPATH=../src:../bp1
python -m unittest discover
out=$(mktemp -d)
python plan.py "$out"
cmp scenarios.csv "$out/scenarios.csv"
echo "6c333f05047d1ef99e6e6d4333ed20ebc36c476a04505c511cd351920fd48c15  $out/paychecks.csv" | sha256sum -c -
echo "$out"
