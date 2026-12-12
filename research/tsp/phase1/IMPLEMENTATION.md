# Architecture, delivery sequence and resource budget

[Plan](../../../RESEARCH_PLAN.md) · [Checkpoint](../../../CHECKPOINT.md)

## Integration boundary

All new Python modules live under `research/tsp/`. The existing site remains a static consumer. Phase 1 adds documents and an offline audit helper only. The following paths are **proposals**, not installed capabilities.

| Proposed path | Responsibility and contract |
|---|---|
| src/tsp_research/catalog.py, sources/ | Typed input manifest, rights gate, offline CSV adapters, hash-addressed raw storage outside checkout, immutable revision history and source status. Never execute downloaded JavaScript to ingest financial data. |
| calendar.py, rules/ | Versioned exchange, pricing, agency and request calendars, eligibility, fund universe, legal timing and caps with effective intervals and citations. Refuse unverified intervals. |
| payroll.py, events.py, ledger.py | Pure functions from prior state and authorized events to new state and journal. Decimal cash and shares, explicit rounding and deterministic event priorities. No model imports. |
| features/, labels/, policies/ | `as_of(t)` snapshot hides future outcomes. Policy consumes a read-only snapshot and prior state and emits intentions. Labels run separately with maturity times. Python mirrors of JS formulas use shared fixtures. |
| folds.py, inference.py, metrics.py | Purged chronological folds, matched-flow assertions, score vectors, uncertainty, adjustment and diagnostics. Retain complete trial registry. |
| cli.py, tests/, fixtures/ | Explicit offline entry points, schema checks, golden ledgers, invariant and prefix tests. Public fixtures must be synthetic and plainly labeled. |
| reports/, schemas/ | Machine-readable run manifest and aggregate JSON with schema version, data vintage, code hash, rule hash, horizon, sample, exclusions, benchmarks, confidence intervals, limitations and release status. Private logs never enter the site. |
| optional future research view | Separately loaded, namespaced JS and CSS on an opt-in page. Read validated aggregate JSON only. A missing, mismatched or stale artifact disables the new panel. No change to chart globals, labels, storage keys or existing refresh semantics. |

Use Python 3.12 standard library first, SQLite for versioned rows, CSV/JSON for interchange and SHA-256 for provenance. Pin dependencies with hashes before using NumPy for PCG64, statistical libraries or columnar formats. Preserve a clean environment manifest. Separate acquisition from offline replay. Order equal timestamps explicitly and use canonical sorted-key serialization for IDs. A run ID hashes inputs, calendar, rules, locked specification, code, package versions and seed. Store private inputs, balances and journal outside the checkout. Only a disclosure-reviewed aggregate can be public.

## Priority and exit conditions

| Order | Deliverable | Exit test and stop condition |
|---|---|---|
| 2A • now next | Create isolated package skeleton, manifest schema, local fixture reader, rule and exception registers, offline CLI and tests. Pin audit baseline. | Clean offline replay, stable hashes and rejection of missing, duplicate, revised, pre-inception and out-of-order examples. No market download necessary. |
| 2B | Assess one authorized official TSP daily export and independent monthly evidence if available. Audit C, G, L 2040 and optional L 2065 dates, ceilings and calendar exceptions. | Coverage, rights, hash and reconciliation report. If blocked, mark actual track unavailable, finish synthetic validation and stop. No silent use of a secondary vendor. **End Phase 2 here.** |
| 3 | Implement rule engine, payroll, share ledger and passive baselines. | Hand calculations and property tests pass, daily identities reconcile, month-end checks explained, legal eras supported, identical realized flows, no signals. |
| 4 | Implement B10 and P1–P3, register all attempts and verify the as-of interface. | Synthetic and development-only prefix tests, JS parity on eligible periods, execution stress and frozen hashes before late-window scoring. No new rules. |
| 5 | One locked historical evaluation, paired uncertainty and failure analysis. | Report every registered arm with nulls, date exclusions, statistical and economic gates. Separate S1 and persistent-step decomposition. |
| 6 | Explore only those secondary tests with admissible inputs, then freeze operational version for prospective observation. | Versioned private paper journal. Prepare opt-in aggregate visualization only after privacy review and independent browser regression. No unattended investment actions. |

A failed data gate stops dependent scoring. Complete independent tests, document the smallest unresolved dependency and preserve the last passing commit. Treat repair of the existing UI mock and the partial-month bug as separate maintenance work, requiring their own review. Do not deploy or merge during these stages without a new instruction.

## Proposed computational limits

These are hard research-job budgets, not measured runtimes or subscription estimates. Start with one local process and no network. Track elapsed time, peak memory where available, source bytes, hash hits, failed checks and checkpoint location.

| Task | Proposed maximum per run | Placement |
|---|---|---|
| Intake and fixture validation | 5 minutes, 1 GiB RAM, 50 MiB input, one fetch per approved changed source | Local only for restricted data. Immutable cache, network off for replay. |
| Calendar and small-ledger tests | 5 minutes, 1 GiB, one interpreter version | Local or read-only hosted test on synthetic inputs. |
| Fixed policy replay | 10 minutes, 2 GiB, one worker, three primary rules plus controls | Local deterministic Python. Cache feature arrays once by hash. |
| Inference | 15 minutes, 2 GiB, 9,999 draws in batches of at most 250 for each predeclared block length | Local paired score arrays. Persist seed state, next draw index and accumulator hashes per batch. Never silently reduce draws or report a partial trial. |
| Optional presentation checks | 5 minutes, 1 GiB, one browser smoke test and schema validation | No deployments, no persistent build artifacts or raw data in hosted logs. |

No paid model calls, APIs, subscriptions, data purchases, larger runners, paid storage or telemetry assumptions. [GitHub's billing documentation](https://docs.github.com/en/actions/concepts/billing-and-usage) describes standard hosted runner minutes for public projects. Recheck project visibility and billing before any future enablement. Default to local if uncertain. If subsequently authorized, use a new path-filtered research-only workflow with read-only contents, pinned action SHAs, no secrets, one standard Linux runner, 10-minute timeout, no artifact uploads, one concurrency group, no cron and no publish rights. Do not dispatch the existing main-writing jobs. No new workflow is installed here.

**Plus usage discipline.** One bounded task per stage. Use small manifests and changed-file summaries instead of re-reading archives. Cache source checks, avoid duplicate downloads and delegate loops to deterministic scripts. End each stage with commit, tests, input hashes, unanswered questions, exact next command and remaining gates. If usage is unknown, stop at a reproducible boundary. Never infer a remaining allowance or initiate additional paid capacity.
