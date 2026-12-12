# TSP event ledger specification v1

[Plan](../../../RESEARCH_PLAN.md) · [Data](DATA.md) · [Strategy contracts](HYPOTHESES.md)

Scope is a hypothetical civilian FERS accumulation account, core funds only, no loans, withdrawals, corrections, taxes, rollovers, mutual fund window, catch-up or other-plan deferrals in the base case. Assume full eligibility, acknowledgments on file, vested benefits and sufficient disposable pay. These are scenario assumptions. Unknown eligibility, conflicting contribution limits or unsupported account types block a claim of exact personal replication.

## Separate four decisions

| Command | Changes | Does not change |
|---|---|---|
| Reallocate existing balance | Whole percentages summing to 100 across all holdings by source. Uses one eligible posting. | Payroll rate or future deposit weights |
| Set future investment election | One whole-percent vector totaling 100, applied to all future deposit sources when effective | Existing shares, transfer count or salary deduction |
| Change employee contribution | Payroll percent or dollar election, one active form per modeled source under dated rules. A step adds five percentage points of basic pay. | Fund mix, shares already held or match formula |
| Deploy tagged G reserve | A constrained existing-balance instruction, through a transfer or a valid whole-account reallocation. Shares and transfer budget are shared. | External cash, cost-free new money or a separate legal subaccount |

A different fund for only the incremental employee contribution is infeasible under one direct election. Show any separate-sleeve calculation as counterfactual. To target a combined split, compute one whole-percent vector using information available before deposit, apply to all sources and report the rounding and matching differences. Never model an extra payroll dollar as a direct G-to-C transfer.

## Dated rule evidence

- [5 CFR 1600.12](https://www.law.cornell.edu/cfr/text/5/1600.12) governs payroll elections. Under the current rule an agency-received change takes effect no later than the first full pay period following receipt. [1600.19](https://www.law.cornell.edu/cfr/text/5/1600.19) defines automatic and matching contributions per pay period. Verify historic eligibility and rule editions before replay.
- [1601.12](https://www.law.cornell.edu/cfr/text/5/1601.12), [1601.13](https://www.law.cornell.edu/cfr/text/5/1601.13), [1601.22](https://www.law.cornell.edu/cfr/text/5/1601.22) and [1601.23](https://www.law.cornell.edu/cfr/text/5/1601.23) separate future deposits, reallocations and core transfers. Current transfers allow whole percentages or dollars out and whole destination percentages. Apply across applicable source and tax balances. Verify [risk acknowledgment](https://www.law.cornell.edu/cfr/text/5/1601.33).
- [1601.32](https://www.law.cornell.edu/cfr/text/5/1601.32) governs ordinary timing and limits. [1645.1](https://www.law.cornell.edu/cfr/text/5/1645.1) defines business days by share pricing. [1645.2](https://www.law.cornell.edu/cfr/text/5/1645.2) and [1645.5](https://www.law.cornell.edu/cfr/text/5/1645.5) support posting-date share accounting and current four-decimal truncated prices. Share-unit precision is a separate question. Never round older inputs to a guessed modern format.

| Period | Evidence and required behavior |
|---|---|
| Before 2008-05-01 | Verify contemporary editions and access. [2008 final rule](https://www.govinfo.gov/content/pkg/FR-2008-04-24/pdf/E8-8957.pdf) records interim controls from Jan 7 and mail restrictions for selected frequent traders in April. No retroactive universal two-transfer assumption. Model an unaffected account only with supporting evidence. |
| From 2008-05-01 | Two unrestricted interfund transfers per account per calendar month, then only movement into G. Use the posting month. The [2010 compilation](https://www.govinfo.gov/content/pkg/CFR-2010-title5-vol3/pdf/CFR-2010-title5-vol3-part1601.pdf) includes exactly noon for ordinary same-day requests and treats contribution allocation under the older timing provision. Use the full-account IFT form. Resolve any intervening amendments before admitting each interval. |
| 2022 transition | [FRTIB notice](https://www.frtib.gov/pdf/reading-room/PressRel/PR_2022-05-02_PlannedDownTime.pdf) announced suspension beginning May 26. Holdings stay invested. Verify precise channel cutoff, reopening and delayed deposit postings separately. If unresolved, quarantine affected executions and report a conservative blackout sensitivity, never infer availability from NAV alone. |
| Current rules established by [2022 rule effective June 1](https://www.govinfo.gov/content/pkg/FR-2022-05-24/pdf/2022-10875.pdf) | Online reallocation/transfer strictly before 12:00 America/New_York ordinarily posts same business day. At or after noon or on nonbusiness day, next business day. Investment elections ordinarily post immediately on a business day and become effective next business day. Track nonbusiness requests separately. No numeric election limit. Reallocations and transfers collectively consume the two unrestricted postings. |

Build a version table keyed by inclusive start, exclusive end, account, channel and request type. Store source hash, verification status, cutoff inclusivity, event order, eligibility and holiday exceptions. Cross-check annual CFR editions and notices. Unknown era means an unavailable interval. The cited historical anchors are not a certification of every day. Maintain distinct exchange sessions, TSP pricing dates, request availability and payroll calendars with IANA time zones, holidays, extraordinary closures, early closes and daylight saving changes.

## Configuration, payroll and limits

Private input schema below describes parameters only. Use decimal strings for dollars and integer percentage points. Keep any real or user-specified dollar amounts and event dates outside version control and public build logs.

```text
scenario_id, start_at, end_at, initial_usd, initial_weights_pct
basic_pay_annual_usd, pay_basis, pay_calendar_id, annual_raise_schedule
base_employee_pct=10, step_pp=5, max_steps=6, employee_schedule[]
future_weights_pct, reserve_policy, request_channel, match_eligibility[]
rule_version, limits_by_tax_year, prior_deferrals, year_to_date_additions
receipt_delay, deposit_dates, pricing_calendar_id, source_manifest_hash
```

Support all-C, all-G, all-L2040 or whole-percent starting weights. A midyear start needs prior-year-to-date contributions and transfer counters for the current month. Use recorded payroll period start/end, agency receipt, pay date and actual contribution posting date. For a synthetic constant annual budget, split over actual scheduled checks in each calendar year and allocate cents by largest remainder. A separate [OPM 2,087-hour](https://www.opm.gov/policy-data-oversight/pay-leave/pay-administration/fact-sheets/computing-hourly-rates-of-pay-using-the-2087-hour-divisor) mode rounds hourly pay to cents before multiplying by payable hours for covered employees. Do not assume identical annual pay under these two conventions. Support 26/27 checks, payroll-year crossings, lump sums excluded from basic pay, partial periods and eligibility changes.

A synthetic calendar needs a declared anchor every 14 days and explicit holiday adjustments. Assume agency receipt next agency business morning and first full subsequent period for base simulations. Stress an extra one or two periods **before receipt**. With unknown remittance dates, use first pricing day on or after payday and stress +1/+3 pricing days, labeled as assumptions. Retain unposted deposits as receivables, never earn market returns on them. Use pay-date tax year for salary deferrals subject to validated payroll reporting. Track limit-year attribution for annual additions separately.

For eligible period basic pay B and actual eligible employee deferral E after clipping, compute

```text
automatic = 0.01 B
match     = min(E, 0.03 B) + 0.5 min(max(E − 0.03 B, 0), 0.02 B)
employee  = min(requested, available_pay, remaining_402g, admissible_415c_room)
```

Apply official rounding per component where documented. Otherwise use decimal half-up cents and label the approximation. Calculate admissible room jointly with automatic and match amounts by a monotone cents search subject to the applicable compensation limit and remaining annual additions. Unknown collision priority or unsupported excess correction stops certification. Do not silently trim guaranteed employer dollars. Maintain combined traditional/Roth elective deferrals, other covered deferrals if supported, additions and applicable exceptions. Annual caps reset by validated year, never by simulation anniversary. No assumed year-end match restoration. Report missed match against eligible 5%-each-check contributions. Use a distinct optional pacing policy reserving 5% room for known future checks, never silently pace an uncapped request.

Check each annual rule against [IRS historical tables](https://www.irs.gov/pub/irs-tege/cola-table.pdf), [2008 notice](https://www.irs.gov/pub/irs-news/ir-07-171.pdf) and [2026 notice in IRB 2025-49](https://www.irs.gov/irb/2025-49_IRB). Ordinary 402(g) and dollar 415(c) checkpoints are $15,500 / $46,000 in 2008 and $24,500 / $72,000 in 2026. Annual additions treatment includes applicable compensation ceilings. No forward fill of statutory limits. Exclude catch-up unless age, year, tax treatment and spillover rules are separately implemented.

## Deterministic replay

1. Freeze source hashes, initial holdings, calendars and composite rule version. For a hypothetical starting balance issue shares at the common start closing NAV. First return is next pricing day. An existing portfolio with different weights needs a real constrained posting to change. Do not award an overnight return on newly purchased shares.
2. Process release, agency receipt, payroll effectiveness, pay and remittance events in known timestamp order. A strategy sees only published inputs, last observable holdings and pending orders. Daily/weekly/monthly signals are sealed at 20:00 ET after the last relevant session. If a required close is missing at cutoff, abstain and log. Place an eligible online request at 10:00 ET on the next open TSP business day. Never use that day's closing NAV to size a submitted request.
3. Limit to one pending existing-balance instruction in this model. Coalesce identical intents, reject conflicting intents and log reasons. Count even a G-directed first or second posting. After two, require exclusively G-bound sales with no non-G increase. Reject blocked buys, expire the intent and reconsider at the next scheduled signal. No convenient retroactive fill. Use full reallocations for cross-era comparability. For partial reserve deployment compute a whole-percent target from previously observed holdings and record actual drift. A reserve tag is bookkeeping, always bounded by G holdings.
4. Mark prior shares at the actual posting NAV. Reallocate each source using effective weights and then book same-day deposits using the active investment election **as a modeling convention** until ordering is verified. Reverse the order in stress tests. If material and unresolved, no executable claim. Buy shares = dollars / posted price. Keep high-precision Decimal shares and a separately reconciled rounding residual. Never charge embedded fund expenses twice or add synthetic dividends.
5. Append immutable events with account/source, signal time, available data IDs, request/receipt/effective/post times, intended and actual weights, prices, share deltas, cash flows, count, rejection reason, version and state hashes. Check nonnegative shares and cash, reserve ≤ G, transaction conservation and daily identity to a cent after residuals. End value equals previous holdings at new prices plus posted net flows. Preserve pending receivables separately at period end.

## Attribution and acceptance fixtures

For baseline deposits F0 and changed realized deposits F1 including employer amounts, compare final wealth W under policy P and passive reference B. Use the identical dates, amounts and source IDs for every timing pair.

```text
W(P,F1) − W(B,F0)
  = [W(P,F1) − W(B,F1)] + [W(B,F1) − W(B,F0)]
```

The first term measures allocation timing. Split the second into employee dollars, employer dollars and their compounded earnings. Also show P with F0 and the interaction. For savings-date experiments compare the same annual budget invested steadily, record foregone take-home cash and include the outside cash balance for a household comparison. Never present increased principal as alpha.

**Synthetic tests, not historical observations.** On $2,000 basic pay, employee rates 0/3/4/5/10% yield matching $0/60/70/80/80 plus $20 automatic. If only $20 of elective room remains at 10%, match is $20 and automatic $20. Next fully capped check has zero match. Ten shares priced at 10 rising to 11 plus a closing deposit of 22 gives 12 shares, 132 wealth and 10% time-weighted return. Test flat prices, G growth, cash conservation, partial steps, exact noon by era, Friday into holiday, 27 checks, December pay/January posting, month-crossing second posting, blocked third buy, allowed third G move, blackout while holding, no pre-inception L, missing observations, contradictory revisions and identical ledger hashes on replay.
