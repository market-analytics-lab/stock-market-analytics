# SPX market intelligence and TSP strategic allocation

**Phase 1 • Research protocol v1 • 12 December 2026**
[Checkpoint and Phase 2 prompt](CHECKPOINT.md) · [Audited main](https://github.com/market-analytics-lab/stock-market-analytics/tree/817874537bc390b221f63e3aba8ce9ea0e7b317c)

**Decision now.** Keep passive investing as the reference. The dashboard contains useful price history and a reproducible major-low ranking result. It has not established that moving retirement assets improves wealth or prevents losses at an acceptable cost. Validate actual fund data and posting mechanics before testing strategy returns.

## Read the study

| Question | Phase 1 deliverable |
|---|---|
| What really runs, what broke, and what reproduced? | [Repository audit](research/tsp/phase1/AUDIT.md) · [Offline helper](research/tsp/phase1/audit.cjs) · [Output and input hashes](research/tsp/phase1/snapshot.txt) |
| Which prior findings justify testing? | [Academic and institutional evidence](research/tsp/phase1/EVIDENCE.md) |
| Which inputs are defensible and obtainable? | [Historical data and rights catalogue](research/tsp/phase1/DATA.md) |
| Which rules are fixed before testing? | [Three primary hypotheses, one savings study and twelve secondary tests](research/tsp/phase1/HYPOTHESES.md) |
| How are pricing, matching, transfers and deposits modeled? | [TSP backtesting engine specification](research/tsp/phase1/ENGINE.md) |
| How can a plausible rule fail? | [Chronological validation, uncertainty and rejection protocol](research/tsp/phase1/VERIFICATION.md) |
| What should be implemented, in what order and at what cost? | [Module map, roadmap and bounded resource plan](research/tsp/phase1/IMPLEMENTATION.md) |

## Research decision

The primary question is whether a participant with **the same starting assets and dated cash flows** can use observable information to improve an investable outcome after actual posting constraints. A second question asks what happens if a participant saves more. Keep both questions visible in every report.

| Evidence status | Implication |
|---|---|
| Verified from pinned files | 17,563 daily rows and 175 human labels. A partial-month boundary affects forecast maturation. Removing the incomplete input leaves 428 scored months. Major-low top-decile hits are 9/43 against 33/428 overall. Brier skill is +3.16% in the later period and −0.03% in the earlier reconstruction. There is no demonstrated C/G performance. |
| Hypotheses | P1 reduces sustained drawdowns with a weekly trend rule. P2 deploys an already funded G reserve at prespecified drawdowns. P3 changes only future deposit routing. S1 moves an equal savings budget through time. Each can fail independently. |
| Design assumptions | Hypothetical eligible FERS accumulator, regular biweekly deposits, 10% baseline employee rate, five-percentage-point steps for scenario analysis, L 2040 historical control, next eligible request after a completed signal. Specific dollar inputs stay private. |
| Unavailable or incomplete | Official daily and monthly TSP files could not be inspected here. Exact historical payroll dates, all rule exceptions, point-in-time breadth and unrestricted long daily total-return data are unverified. No substitution is permitted in an actual-fund result. |

## Rules for later decisions

1. Compare passive C, G, actual L 2040, static C/G allocations, regular investing and a simple monthly trend rule on matched dates. L 2065 is eligible only from its own inception. Label every proxy and keep proxy wealth separate.
2. Estimate the cost of maintaining reserves from the beginning, including missed upside. Test both the sale and the return to equities. Quantify savings principal, agency contributions, investment earnings and interaction separately.
3. Preserve nulls. A failed advantage test leaves the passive reference in place. A result that protects drawdowns while losing too much wealth fails its defined objective. An underpowered comparison remains inconclusive.
4. Use the three-test family and economic gates exactly as recorded. No ranking of hundreds of thousands of historical candle patterns for retirement decisions. No current trade signal, recommendation or live account integration.
5. Freeze versions by commit and [SHA-256 manifest](research/tsp/phase1/SHA256SUMS). Amendments require a dated rationale, old and new hashes, evidence already viewed and a new version before further evaluation. Keep the original results, including failures. This is a repository preregistration, not an independent registry or a completed prospective trial.

**Next boundary.** Phase 2 ends with offline data contracts, fixtures, rules and coverage checks. No portfolio scoring, optimization, publication workflow or change to main.
