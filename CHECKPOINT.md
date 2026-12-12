# Phase 1 checkpoint • 12 December 2026

[Research plan](RESEARCH_PLAN.md) · [Implementation sequence](research/tsp/phase1/IMPLEMENTATION.md)

| Item | State |
|---|---|
| Repository | market-analytics-lab/stock-market-analytics, public |
| Isolated branch | research/tsp-strategic-allocation |
| Audited main commit | 817874537bc390b221f63e3aba8ce9ea0e7b317c |
| Study state | Design and v1 preregistration complete. No historical portfolio simulation, tuning, prospective monitoring, new workflow or deployment. |
| Diagnostic state | Python 15/15 passed. Five of six Node suites passed. Existing candle UI mock fails at explorer line 76. Historical early-era reconstruction matches four classes. Partial December changes final model fit and one scored origin. |
| Data gate | TSP official payloads not retrieved. Rule-history certification incomplete. No approved historical breadth panel. No unrestricted daily SPTR source established. |
| Safe boundary | Research documentation, one offline diagnostic and its aggregate output only. Keep private scenarios and raw data outside this public checkout. |

## Resume checks

Use a fresh checkout of the named branch or a clean worktree. From repository root run the following checks. Compare to the pinned commit, not the subsequently refreshed main tip.

```sh
git branch --show-current
git status --short
git diff --name-status 817874537bc390b221f63e3aba8ce9ea0e7b317c HEAD
sha256sum -c research/tsp/phase1/SHA256SUMS
```

The manifest covers the Phase 1 files except this checkpoint and the manifest itself. Git records their versions. To reproduce the snapshot with Node 24.24.0 use the original Phase 1 checkout and run the following.

```sh
node research/tsp/phase1/audit.cjs > /tmp/tsp-phase1-replay.txt
diff -u research/tsp/phase1/snapshot.txt /tmp/tsp-phase1-replay.txt
```

If a branch has progressed, inspect its changes first. Preserve subsequent work and use a separate worktree for historical replication. Never dispatch existing write-capable workflows on this branch. Keep the known UI failure visible and separate from new fixture tests.

## Exact Phase 2 continuation prompt

> Continue Phase 2 only in market-analytics-lab/stock-market-analytics on research/tsp-strategic-allocation. Read CHECKPOINT.md and RESEARCH_PLAN.md, verify the Phase 1 manifest and follow IMPLEMENTATION.md stages 2A–2B. Build the offline Python intake, dated rule and calendar registries, synthetic fixtures, validation CLI and tests. Check authorized official TSP daily and monthly evidence once if available. Report coverage, rights, timestamps, reconciliation and gaps for C, G and L 2040. Keep L 2065 inception-safe. If blocked, finish offline validation and mark real data unavailable. Keep private inputs outside Git. No paid resources, proxy substitution, strategy runs, optimization, existing dashboard edits, publishing workflows or main changes. Commit only on the research branch, preserve the preregistration, update the checkpoint with test results and stop before Phase 3.
