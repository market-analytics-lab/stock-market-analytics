set -eu
umask 077
sha256sum --quiet -c research/tsp/{phase1,phase4,phase5,phase5r,phase6a,phase6b,phase6c,phase6d,pilot,phase6e,x01,phase6f,bp1,phase6g,ax1,bp2,pv1,pv2,pv3}/SHA256SUMS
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
cd ../pv1
export PYTHONPATH=../src:../x01
python -m unittest discover
cd ../pv2
export PYTHONPATH=../src:../x01:../pv1
root=$(mktemp -d)
python rehearse.py "$root/fixtures"
cmp summary.json "$root/fixtures/summary.json"
echo "$root/fixtures"
cd ../pv3
export PYTHONPATH=../src:../x01:../pv1:../pv2
python rehearse.py "$root/pv3.json"
cmp summary.json "$root/pv3.json"
echo "$root/pv3.json"
