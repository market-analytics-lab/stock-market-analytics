set -eu
umask 077
sha256sum --quiet -c research/tsp/{phase1,phase4,phase5,phase5r,phase6a,phase6b,phase6c,phase6d,pilot,phase6e,x01,phase6f,bp1,phase6g,ax1,bp2,pv1}/SHA256SUMS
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
out=$(mktemp -d)
python demo.py "$out/demo"
cmp summary.json "$out/demo/summary.json"
python ../phase6b/clip.py > "$out/clip"
echo "3f878bd68182ca733fca6594a427c38cfa6ff2ab7b056b5ac7ef4cdb2ee93f64  $out/clip" | sha256sum -c -
rm "$out/clip"
echo "$out/demo"
