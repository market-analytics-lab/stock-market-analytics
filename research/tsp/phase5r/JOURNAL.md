# Prospective paper journal v1 • proposed, inactive

Start only with separate authorization and rights review. No scheduled task, dashboard change, brokerage connection or trade. Keep each study version and track in a private directory outside Git. Public repo holds code, design and eventually approved aggregate counts only.

## Immutable event stream

Canonical UTF-8 JSON lines, one writer, atomic append, monotonically increasing sequence, explicit UTC timestamps with original source timezone, decimals as strings. All rows require schema version, run ID, track, event ID, kind, logged time, parent IDs, previous SHA-256, content hash, code commit, configuration and manifest hash. Canonicalize sorted keys with compact separators and exclude self hash. Use append-only storage and a separately held daily digest. A chain detects a changed prefix only when compared with a trusted earlier digest. Do not claim independent timestamp proof from a local hash alone.

| Kind | Payload and constraint |
|---|---|
| receipt | Provider ID, instrument, observed_at, published_at or null, retrieved_at, raw bytes digest, exact first value, precision, license, source timestamp quality, session ID, series revision and timezone. Retries are separate attempts. |
| correction | Superseded receipt, new observation, retrieved_at and provider reason. Never replace original bytes or rewrite decisions. |
| decision | Model and hypothesis ID, training cutoff, input receipt hashes, feature vintage, prior state hash, threshold and probability or null for deterministic rules, expected action, horizon, clock, abstention reason, hypothetical size and reference. Require observation, publication where known, retrieval and any required confirmation no later than decision. |
| request | Decision ID, next eligible time, holdings as known, active routing, balance/election/payroll channel, cutoff, monthly count, era, eligibility, pending restrictions and intended instruction. One logical idempotency key per channel and decision. |
| simulated posting | Posted, blocked, expired or pending, reason, realized date and NAV receipt, prior and resulting shares by source, signed internal dollars, external flow, fees, direction exception and resulting state hash. No real accounts. |
| matured outcome | Decision and fill IDs, target start/end, final availability, event ID, label version, full payoff and shadow reference, scored_at, censor status. Unknown or unmatured stays pending. Keep corrections linked. |

## Proposed low-cost operation

Run one deterministic local Python command after each scheduled close, or a manual offline file import where automated retrieval rights are absent. Reuse the data contract, policy interface, restrictions and accounting library, with separate future-event adapters. Cache once per authorized version, compare digests, append in time order, verify on read. No dashboard refresh dependency. Reject naive clocks, future parents, duplicate IDs, conflicting same-vintage values, stale or partial endpoints, broken chains, and impossible postings. Store outage heartbeats and late attempts, never backdate. A missed 20:00 signal stays missed. Require a fresh freeze after methodological changes. Test DST, interruptions, corrections, replays and duplicate delivery offline first.

Review integrity monthly and issue annual descriptive counts only. No interim efficacy selection. Preserve A's own single review at 120 complete paired months. No prospective evidence begins before a versioned operational freeze. The synthetic prototype checks ordered IDs, timezone awareness, correction chaining and input isolation only. Receipt authenticity, signatures, secure storage, rule checks, delivery and maturation automation remain future engineering.
