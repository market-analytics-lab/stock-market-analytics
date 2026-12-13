# BP1 • Synthetic contribution feasibility

[Freeze](DESIGN.md) 762ad17, implementation c73434e. [Parent](../phase5r/OPERATIONS.md). No price data. No modification to S1, the original staircase, prior signals or any live election. No extrapolation from the earlier multi-year matching loss.

## Rules and assumptions

* [IRS Notice 2025-67 p.1](https://www.irs.gov/pub/irs-drop/n-25-67.pdf) and [IRS limits](https://www.irs.gov/retirement-plans/plan-participant-employee/retirement-topics-401k-and-profit-sharing-plan-contribution-limits) support the 2026 $24,500 elective and $72,000 annual additions limits. Apply compensation ceiling and include employer contributions in additions. No catch-up, outside deferrals, Roth spillover, make-up, bonus, hardship or midyear eligibility changes. Employee under 50.
* [Federal TSP participant guide p.6](https://www.ohsd.uscourts.gov/sites/ohsd/files/Managing%20Your%20TSP%20Account%20for%20Civilian%20Federal%20Employees.pdf#page=6) and [5 CFR 1600.19](https://www.law.cornell.edu/cfr/text/5/1600.19): 1% automatic plus first 3% matched and half the next 2% per eligible pay period. No assumed later restoration. Statutory excess requests truncated in the inherited payroll model. Actual handling must be confirmed with the payroll provider.
* [5 CFR 1600.12](https://www.law.cornell.edu/cfr/text/5/1600.12) specifies no later than the first full period after receipt. [DoD FMR vol 8 ch 11 §10.2.5](https://comptroller.defense.gov/Portals/45/documents/fmr/current/08/08_11.pdf) documents whole percentage and dollar elections. DoD practice is an example. BP1 uses percentage only, half-up cents per source. Dollar elections could change grid failures. Confirm agency rounding, election granularity, cancellation deadlines and simultaneous pending requests before operational use.
* [GSA payroll chart](https://www.gsa.gov/buy-through-us/shared-services/hr-and-payroll-services/hr-links-user-guides/benefits/tsp-contribution-charts) illustrates effective vs deduction dates and period 27 on Dec 31. [Federal holidays](https://www.opm.gov/policy-data-oversight/pay-leave/federal-holidays/) inform closures. Synthetic payment-year anchors include the following Jan 1 advanced to Dec 31 where applicable. Period numbering alone cannot establish paycheck count. Assumed lead times are pre-receipt, one pending change per successive slot allowed. No agency-specific payroll validation. File dates are last modeled decision dates, not evidence of actual transmission. Fixed checks were already committed. Paired stress collapses two checks to one filing. No next-year election modeled, so reset must be separately arranged. Pay is an input per check, no salary conversion. The raise is known before planning. An unknown change requires abstention or a new plan with paid and pending amounts locked.

## Findings

12/16 cases feasible in both arms. See [results](results.csv). Eight payroll failures across four cases retained. Full budget feasibility differs from satisfying every flag. Flags are invented 12% states compared with the registered 10% threshold (binary encoding). Future flags cannot enter backward reachability. Whole percentage marginal dollars on $3,500 move by $35. BP1 holds its baseline as long as feasible absent flags. The steady arm tracks cumulative equal dollars with smaller-rate ties. Only reachable suffix totals survive. Each future check reserves at least the rounded baseline and full employer amounts. Fixed initial rates and paired deadlines are hard constraints. Only known scenarios in DESIGN.md supported.

Multi: $11,200 each, six boosts of $175 and $1,050 extra on final check. Steady uses 12–13%. Two delays shift the first opportunity from check 7 to 9. November leaves one flagged check already forced to 40%, December none. Paired lock suppresses isolated boosts. Raise forces 16% at check 13 to keep exact reachability. Low $350 target allows two boosts. $350 cash against $2,100 or $2,101 on $35 grid fails and falls back to baseline.

At $24,500 BP1 and steady preserve all $3,640 match. With 14 prior 40% deductions still feasible. With 16, $2,100 remains against $3,500 baseline or $1,750 pure match minimum. $560 missed on fallback is conditional on the baseline floor, not inevitable if that floor could be relaxed. With 18 commitments the cap is exhausted. Eight unmatched checks cost $1,120. Locked histories require extra cash beyond declared reserves and are diagnostic only. No deficit financed.

Separate synthetic stairs paid $24,500, lost $420 on last three checks, versus $3,640 match paid under paced limit. $16,450 gross incremental cash less $1,050 released baseline = $15,400 net. All realized deferrals compliant. No modeled trading gains. The steady comparator is simpler when flexibility is unimportant. No market-timing advantage tested.

CSV monetary fields USD. exact_flag15 counts actual 15% in free flagged slots, not signal attribution. clipped sums unfilled requests. cash_needed sums above-baseline checks, unfunded exposes impossible history. tracked includes payroll flows and reserve left. household_zero also includes released baseline cash, blank for unfunded cases. This is a zero-return subaccount only, no taxes or net worth. Budget in separate savings rows is ceiling only.

## Reproduction

Run Bash from repository root with Python 3.12 and inherited dependencies. 245 inherited tests and 14 new passed. Independent readback initially mixed float zero with Decimal in a zero-match branch. Changed zero to Decimal and independently reconciled 938 checks, all 36 summaries and 12 pairs. No simulation changed.

```bash
set -eu
umask 077
sha256sum --quiet -c research/tsp/{phase1,phase4,phase5,phase5r,phase6a,phase6b,phase6c,phase6d,pilot,phase6e,x01,phase6f,bp1}/SHA256SUMS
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
export PYTHONPATH=../src
python -m unittest discover
tmp=$(mktemp -d)
python pacing.py "$tmp"
python audit_bp.py "$tmp"
cmp results.csv "$tmp/results.csv"
```

## Future BP2 proposal only

Separate authorization and pre-outcome freeze required. First validate actual agency deadlines, rounding, annual limits, consistent signal release timestamps and household liquidity. Compare identical annual employee principal, match, automatic dollars, initial assets and cash carry under steady vs a single independently justified prior-month drawdown trigger, identical C routing and realistic deposit delays. Keep trend, major-low and unconventional candidates separate and unpromoted. Require common admissible historical NAVs, no sealed access, preregistered exclusions and economic threshold, chronological holdout, episode-aware paired household wealth uncertainty, multiplicity control and prospective verification. Count failed schedules and cap losses. No trigger selected by returns. No BP2 run.
