# Phase 3 • Passive benchmark verification

[Evidence register](EVIDENCE.md) · [Verification](verification.json) · [Independent returns](reconciliation.csv) · [Public example](example_results.csv) · [Checkpoint](../../../CHECKPOINT.md)

The ledger passed its synthetic and historical accounting checks. Results are conditional on the assumed payroll and execution calendar. No certified personal history, live instruction, tactical score or statistical superiority claim follows. Daily NAVs are supplied TSP data only. Report dollars are nominal and pretax. No CPI vintage was admitted.

## Reproduce offline

From the branch root use Python 3.12, an absolute private CSV path and a new private output location outside Git. No dependencies beyond the standard library. Redirect logs privately.

```sh
sha256sum -c research/tsp/phase1/SHA256SUMS
cd research/tsp
export PYTHONPATH=src
umask 077
mkdir -p "${TSP_PRIVATE:?}"
python3 -m unittest discover -s tests -v
python3 -m tsp_research.cli "${TSP_CSV:?}" "$TSP_PRIVATE/cache" > "$TSP_PRIVATE/intake.json"
cmp phase2/quality.json "$TSP_PRIVATE/intake.json"
python3 -m tsp_research.reconcile "$TSP_CSV" > "$TSP_PRIVATE/checks.csv"
cmp phase3/reconciliation.csv "$TSP_PRIVATE/checks.csv"
python3 -m tsp_research.passive "$TSP_CSV" phase3/example.json "$TSP_PRIVATE/example"
python3 -m tsp_research.verify "$TSP_CSV" "$TSP_PRIVATE/example"
```

Compare the example summary to example_results.csv by case and control. The example uses arbitrary public test amounts. To reproduce the full private study, substitute the supplied private config.json, keep the original raw CSV outside Git and choose another new output directory. To repeat deterministically use a fresh output directory and compare recursively. Every run needs the intact pinned Phase 2 data hash. The CLI never downloads or dispatches anything.

## Components and assumptions

- [payroll.py](../src/tsp_research/payroll.py) splits covered annual salary across adjusted biweekly dates, handles 27 checks, year changes, eligibility, compensation checks, 402(g) clipping, annual-addition rejection, per-check automatic and matching amounts and foregone match. Payroll event changes are absolute whole percentages effective at the next full period after assumed receipt. A cash reserve offsets additional take-home cost up to the balance and earns zero. It never adds extra shares. No tax, catch-up or breakage correction model.
- [execution.py](../src/tsp_research/execution.py) accepts explicit online Order objects with local Eastern timestamps, whole-percent fund weights, optional single origin for dollar or percent transfers and optional knowledge time. Legacy allocate means whole-account IFT. The policy boundary observable accepts aware observation, release and decision times, skips unknown availability and exposes an immutable numeric snapshot. Only separately authorized features may enter it. The caller must provide true dates and an independently valid calendar.
- [ledger.py](../src/tsp_research/ledger.py) tracks separate opening, employee, automatic and matching shares. It marks prior holdings at posted NAV, applies effective elections, then executes existing-balance orders and books deposits. Reverse order is a stress option. Receivables remain outside invested wealth. Financial arithmetic uses 36-digit Decimal, half-up pay cents, unrounded fractional shares and reported cents. Unknown recordkeeper share rounding can affect replication. Same-day requests use conservative conflict handling. Blocked moves expire. Share-price input and request history are hashed through the source manifest and chained daily journal.
- [passive.py](../src/tsp_research/passive.py) runs B100, BG, B80, B60, B50, BL, B80-flow and L2065 when eligible. Mixed benchmarks reset on the first price day after December under a 10 a.m. request convention. B80-flow uses 80/20 deposits without resetting existing shares. Each group requires identical opening value, interval, payroll hash and posted totals. Single-fund time returns must reproduce the NAV ratio. B10 is deferred because it consumes a signal.
- [verify.py](../src/tsp_research/verify.py) independently reprices prior and current share books against the source, checks all daily hashes, contribution totals, outstanding cash, unit returns, date completeness and terminal wealth. The input hash plus configuration, program version and ledger hashes identify a replay. Journal entries include the fund shares by source, closing value, receipt/election metadata, pending amounts, effective requests, posted check identifiers and monthly counts. Daily NAVs stay in the private source. Match by date to reconstruct exact trades from adjacent share books.
- [reconcile.py](../src/tsp_research/reconcile.py) uses the frozen intake and period controls. Review any false compatibility manually. Aggregate results are published without account values from the private configuration.

## Inputs and results

Use decimal strings for initial and salary and an integer rate. Each named case needs year and an inclusive end NAV date. Optional opening_nav starts at a specific closing NAV in the same year with previous payroll used only for cap state. The model rejects open receivables there. Fresh passive accounts assume no earlier transfers. Other case keys are no_flow, ledger, deposits_first, lag in pricing days, and reopen. Under pay set growth as a decimal fraction, anchor, delay, receipt_lag in pay periods, eligible, outside, changes as date/rate pairs, or calendar as year to complete sorted pairs of period start and adjusted payday. An actual salary change during a calendar year or nonstandard pay amount requires an independently verified custom payroll stream. The lower-level simulate API accepts trusted, validated pay events and an explicit session list. Do not bypass the intake or payroll guards with unchecked data.

Return measures use an opening unit of one, daily prior holdings repriced before external flows, ACT/365 annualization and dated investor IRR using the opening investment and all posted sources as negative flows. XIRR is a portfolio-level measure. Maximum drawdown is peak-to-trough loss of the daily unit index, expressed as a positive fraction. Wealth excludes unpaid receivables. Ratios in machine output are decimal fractions. Different pay schedules may change contributions, so compare only within matched groups for attribution.

## Reproducibility and limits

Two private executions produced identical outputs. The main history opens at the last 2005 price, the registered comparison at end-2010, and the L 2065 comparison at its first actual NAV. The short example verifies the transition. Historical development and evaluation windows are reported only for passive controls. The late period is now exposed for these benchmarks. Keep future tactical results isolated. Missing L 2040 2018 independent control, earlier agency-rule continuity, release vintages, individual access, holidays, agency timing and actual transaction ordering remain open. See EVIDENCE.md for the distinction between a valid valuation and a feasible trade. No historical transaction path is released as confirmed.
