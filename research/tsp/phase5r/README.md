# Phase 5R • Research redesign v1

As of 2026-12-12. [A • evidence and strict hold](A.md) · [B • practical historical protocol](B.md) · [B orders and pacing](OPERATIONS.md) · [C • author-led science](C.md) · [Rare signals](SIGNALS.md) · [Paper journal](JOURNAL.md) · [Registry](registry.json) · [Fixtures](synthetic.json)

## Completed

The original decision remains binding. Checked 10, 55 and 14 hashes in prior manifests. Reproduced the development and synthetic evaluation JSON byte for byte and ran 95 + 10 retained tests. Added 10 passing synthetic tests. No tactical evaluation on later data. No novel pattern discovery. The sealed interval remains protected. All designs use different research identifiers and private outputs. No changes to original policies.

Illustrations only. An invented JH anchor with weekday-only sessions maps to 10, 5 or 0 possible postings with knowledge on days 40, 55 or 62. A threshold correction from 90.01 to 89.99 against a peak of 100 flips a retrospective 10% call. The first decision hash stays fixed. The original ledger accepts 0/1/2/3 extra sessions on a toy request. Both modern G transfer forms buy 100 units of currency in the example where a 90% target sells 140. The legacy transfer form is rejected. Four invented checks of 2,000 with 600 remaining employee room illustrate equal spending of 600. Rates 30/0/0/0 earn 80 matching versus 320 at 15/5/5/5 or 7/8/7/8. This is not the BP1 algorithm, a guarantee of feasible filing or a historical result. Wilson intervals assume independent Bernoulli events. No empirical success rate was measured.

## Roadmap and limits

1. 6A only on future instruction. Build C01 clock and completeness tests before any modeling. Use synthetic fixtures first. Allow pre-2011 metadata on the development side only via a physically clipped input. No author script execution or importing full archives into the policy. Treat rules and historical annotations traced to later data as retrospective. Deliver coverage, expiry and exclusions only. If manual timestamps are absent keep them unknown.
2. Later separate approval. Build the isolated B replay adapter including two-session parity, as-of and delay controls. Rehearse all BR tickets, report direction and prepare BP1 feasibility. Restrict actual pilot to development, never resolve lack of modern data by backcasting modern mechanisms.
3. After clock feasibility, propose one C study at a time. Prioritize C02 and C03 independently, then C04. Only after a new freeze consider later families, proxy experiments or prospective capture. Separate future authorization required for any sealed access.
4. Local, deterministic, one worker, no acquisition loop. 6A cap 5 minutes, 1 GiB, one pass per hash, six fixed windows. Later jobs inherit [original budgets](../phase1/IMPLEMENTATION.md), at most ten minutes per fixed replay and 15 per inference job, no grid search. On limit persist attempted and unattempted IDs, input hashes, exclusions, root digest and resume instruction. Incomplete trials cannot advance.

## Reproduce

Use the original private TSP_CSV and Phase 3 TSP_CONFIG paths from [Phase 5](../phase5/README.md). Set OUT to a new absolute private directory outside Git. Python 3.12, NumPy 2.3.5, Node 24.24.0. No network. The new tests and demo alone need no private inputs. Run at repository root.

```sh
set -eu
umask 077
for i in 1 4 5 5r; do sha256sum -c research/tsp/phase$i/SHA256SUMS; done
mkdir "${OUT:?}"
cd research/tsp
export PYTHONPATH=src OPENBLAS_NUM_THREADS=1
for d in tests phase5 phase5r; do python3 -m unittest discover -s "$d"; done
python3 -m tsp_research.development "${TSP_CSV:?}" "${TSP_CONFIG:?}" > "$OUT/development.json"
cmp phase4/diagnostics.json "$OUT/development.json"
python3 phase5/rehearse.py > "$OUT/rehearsal.json"
cmp phase5/synthetic.json "$OUT/rehearsal.json"
python3 phase5r/demo.py > "$OUT/demo.json"
cmp phase5r/synthetic.json "$OUT/demo.json"
```
