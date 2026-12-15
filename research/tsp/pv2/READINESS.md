# PV2 decision • no deployment
| Requirement | Status | Evidence or required action |
|---|---|---|
| Pinned bytes, rollback, recovery | Passed | Simulated external reference only |
| Process death and local contention | Passed | Linux cooperating writers |
| Retry, revision, timing, model isolation | Passed | Scripted inputs and simulated UTC |
| Holiday, early close, announcement logic | Passed | Standalone calendar fixture |
| Independent custody and protected backups | Unavailable | Distinct principals, signed monotonic head and restore drill |
| Atomic checkpoint and restart across jobs | Failed | fsync fault leaves incomplete generation, no safe automatic fallback |
| Distributed lock and no bypass | Failed | Advisory only, direct PV1 calls bypass guards |
| Real clock and exchange integration | Failed | PV1 still uses 16:00 fixture and exact caller time |
| Feed rights, vintages, free limits, NAV and execution | Unavailable | Obtain dated evidence for each |
| Workflow, collection, authors and dashboard | Awaiting authorization | No activation or current signals |

## PV3 proposal only
First offline prove staged generation, independent custody receipt, compare-and-swap head and immutable previous generation across each crash boundary. Require one entry point with fencing token, fresh time and durable idempotency keys. Block invalid credentials, unexpected job gaps, stale feeds and uncertain posting. Compare independent timezone/calendar fixtures, use actual issue time, quarantine missed slots. PV2 session() treats a supplied scheduled list as already known and applies exceptional closures only after announcement. Thursday becomes final only after Friday closure is known. Never retroactively complete Thursday if notice arrives after deadline. Holiday omissions and early closes are artificial. Do not feed the standalone helper directly into PV1.

[NYSE calendar](https://www.nyse.com/trade/hours-calendars) plus dated exchange notices for sessions and early closes. Separate [TSP NAV](https://www.tsp.gov/share-price-history/), access notices and [5 CFR 1601.32](https://www.law.cornell.edu/cfr/text/5/1601.32) posting, including ordinary before-noon rules and different elections. No assumption NAV implies tradability. [FRED SP500](https://fred.stlouisfed.org/series/SP500) offers limited daily price history and flags copyright. No assumption of free automated retention or redistribution rights, timely availability, total returns or historical vintages. Confirm written permissions, storage and display terms first.

Later after explicit approval only: separate private repository, disabled by default. [GitHub schedule limits](https://docs.github.com/en/actions/how-tos/troubleshoot-workflows) mean default branch only and possible delay. No shared branch schedule. Daily after exchange close before 20:00 ET with DST guard, one retry before cutoff, generation by cutoff and independent 20:01 issuance guard. Weekly/monthly only on confirmed last sessions. [Concurrency](https://docs.github.com/en/actions/concepts/workflows-and-actions/concurrency) one group without interrupting active jobs, external lease plus catch-up audit for lost jobs. Record late arrivals without backdating. Approved private failure notice only. Fail closed if late, rights change, pin mismatch or budget at risk. Read-only repository token, pinned dependencies, distinct write-only intake and signing identities. Keep authorized raw bytes encrypted, retention per license, daily immutable backups and monthly recovery drill. Pilot budget ceiling 300 one-minute runs/year excluding retries, validate actual [billing limits](https://docs.github.com/en/billing/concepts/product-billing/github-actions) and zero spend first. Full copies scale quadratically, replace with protected incremental segments before growth. Stop scheduler, revoke writes, preserve all evidence, restore verified copy on separate path and require new authorization. No real accounts. Paper balances explicitly hypothetical. No public dashboard change. Branch docs and code visible to repository readers.

Read-only future dashboard: separate synthetic, historical and prospective tabs, freshness, source failures, integrity and last trusted checkpoint, unavailable candidates, fixed model/version, hypothetical exposure, pending/mature/censored counts and effective groups. Suppress stale or unsupported outputs. No recommendations.
 
Optional consenting author: record extreme date, dH/dL/JH/JL/RH/RL, actual recognition UTC and receipt UTC, absolute original window, supporting IDs, optional confidence verbatim, then append any change with prior ID and reason. Never replace prior entry. Unknown timing descriptive only.

[Registry](../pv1/NEXT.md) unchanged. PV2 adds offline evidence only. Keep strict Track A closed. Preserve [BP2 future study](../bp2/NEXT.md) steady vs half with one fixed drawdown flag, equal employee and agency amounts, finite reserves, interest, payroll delay, taxes, opportunity costs and multiple cycles. No execution.
