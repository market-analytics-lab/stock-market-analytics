# PV3 • Local publication and recovery

**Decision on 15 December 2026 — offline acceptance only.** [Design](DESIGN.md) · [test evidence](summary.json) · [admission and consolidated evidence](READINESS.md). Synthetic inputs only. No forecast credit or changes to the frozen registry. Design 96e446b precedes implementation 02082c0.

## Repeat

From repository root on Linux, Python 3 with NumPy, zoneinfo America/New_York, SQLite, fork, Bash and GNU sha256sum. Use the existing research environment. Stop on any error. No API credentials, network or price files are required.

```bash
bash research/tsp/pv3/reproduce.sh
# For only the two new deterministic runs
cd research/tsp/pv3
export PYTHONPATH=../src:../x01:../pv1:../pv2
out=$(mktemp -d)
python rehearse.py "$out/one.json" && python rehearse.py "$out/two.json" &&
cmp "$out/one.json" "$out/two.json" && cmp summary.json "$out/one.json"
```

The full runner checks the manifests, executes the inherited suites including the PV2 rehearsal and compares PV3 evidence. The isolated runner records only PV3 results. The inherited counts are separately recorded facts. Each output requires a fresh path. Random temporary directories, secrets and database files are deliberately outside the deterministic output. Tests preserve damaged originals for the life of their temporary stores. They remove the entire synthetic sandbox on teardown.

## Protocol

1. Explicitly initialize a new private directory with Gate.create. No automatic creation on open. Local calendar digest binds the synthetic scheduled dates and closing hours. Supply an independent current pin, or EMPTY only at commissioned genesis. Request a lease. Inside BEGIN IMMEDIATE a monotonically increasing epoch and random capability digest replace the prior owner only after expiry. No lease renewal while active. Issued leases are independent of generation changes.
2. Gate.commit(token, pin, request) accepts only receive, prepare and issue. Verify ownership, clock high-water mark, current pin, complete ancestry, exact serialized bytes, linked manifests and all local copies. Use PV1 journal on private scratch. Prior APIs cannot publish an accepted generation. Duplicate origins leave the journal unchanged. A new observation attempt may log a retry without creating a second accepted receipt.
3. Store a complete candidate under a unique name. Write in two halves with length checks, set files owner-read-only, sync both files and directory, rename, sync parent and compare bytes. Manifest commits to predecessor, generation, calendar, epoch, request timestamp, journal bytes, count, hash and tip. The pin is SHA-256 of the canonical manifest. Renaming alone conveys no authority.
4. Under a second exclusive writer transaction recheck the current owner, history and staged bytes. Insert backup and receipt, update head only against matching parent and epoch, then check expiry, clock and decision time again. Commit with SQLite synchronous FULL. Backup and head share one transaction in simulated custody. The external expected receipt must come separately. Losing the acknowledgement can block progress. No local scan may resolve it. See [SQLite durability assumptions](https://www.sqlite.org/atomiccommit.html).
5. At intake use the fixture clock, retain raw bytes and release identity, refuse ambiguous duplicate fields. Open or canceled sessions, stale dates, invalid values and absent payloads cannot supply data. A changed payload under a reused accepted release quarantines issuance. A new release preserves prior receipts. Same-second conflicting attempt IDs raise an error. The synthetic transport assumes a trusted clock and schedule. No live identity validation.
6. At 20:00 New York time apply only exceptional closures announced by then. Require completed week or month via a scheduled successor. Run the unchanged PV1 rule on that snapshot. At 20:01 require the original preparation and unchanged notice and cutoff receipt sets. Record the decision or abstention at actual simulated issue time. A late commit rolls back. A late retry records a miss. An unresolved miss blocks continuation of that model version. Incomplete periods halt, with no retroactive credit. Only valid marks as of cutoff count. Known closure changes may conservatively block even unrelated origins. Synthetic timestamps use exact seconds. This samples before database commit and does not certify durable wall-clock completion.

## Evidence and corrections

346 prior tests and 240 inherited manifest entries verified. 30 new tests, 376 total, no final failures. Two final runs produced identical JSON. The crash test kills a child with os._exit at 18 points. The first 17 retained the previous head and allowed a clean retry. After commit, only the independently recomputed new pin worked. A separate interrupted issue left just preparation and a late miss after restart. Four targeted file/directory sync errors and a SQLite trigger abort retained prior state. Two simultaneous children sharing one capability produced one winner. A paused older owner was refused after takeover. An intact independent pin exposed database rollback. Corrupt backup, absent authority and missing generation tests refused unsafe access.

A first test run had one fixture error. The last session extended beyond a 500-day synthetic lease. Reacquisition isolated the intended missing-successor result. Initial count-based sync injections could hit scratch writes. The reported run targets each publication boundary by name. Added same-second receipt snapshot protection and rejection of duplicate JSON fields. External sha256sum matched journal and manifest. Synthetic means of 3880/39 and 990/10 produced P1 40 and B10 0, respectively. P1 versions remained distinct after a revision. No live calendar, investment or forecasting conclusion follows.

## Incident procedure

Stop writers, preserve the entire tree, database and any SQLite sidecars with timestamps and read-only hashes under separate access. Use a consistent filesystem snapshot with all processes stopped. Preserve notices, original payloads and failed candidates. Check the latest externally held generation number and digest. Do not use a stale pin, prior valid generation, orphan directory or recomputed local chain as a replacement. With no external receipt or conflicting histories, quarantine and escalate. With verified custody but damaged local bytes, Gate.recover(pin, fresh_path) validates custody alone, exclusively writes an audit copy and checks equality and chain. It never repairs or promotes the copy. Invalid custody requires independent restore and reconciliation by a second reviewer before any newly authorized restart. Log missed slots. Never replay an unissued forecast for credit.
