# Preregistration v1 • 12 December 2026

[Plan](../../../RESEARCH_PLAN.md) · [Execution](ENGINE.md) · [Tests and rejection gates](VERIFICATION.md)

These are untested design choices. No return series was searched to pick settings. The historical dashboard and published market history are already known. This is a prospective commitment for new tests, not a claim that historical prices are unseen. Only P1–P3 form the confirmatory family. S1 is a separate savings experiment. E1–E12 are exploratory and cannot become winners in this version.

## Common language fixed before scoring

- P is the last eligible SPX price close. D = 1 − P / maximum daily close since 1957-03-04 through the signal. A drawdown episode starts on first crossing of 10% and ends on a new or equal high. Use full available pre-start price history to classify state, never grant past trades.
- Dly, W and M mean 20:00 America/New_York on the completed daily, weekly or monthly last exchange session. Use only observations publicly available then. Submit at the next eligible 10:00 ET per the engine. A data gap causes abstention with unchanged holdings and an explicit flag. No same-close execution. Pure forecasts have no trade.
- B100 and BG buy C and G respectively at inception and for every deposit. B80, B60 and B50 start with 80%, 60% and 50% C, remainder G, allocate all deposits in those proportions and rebalance annually after December's close. BL buys actual L 2040. B10 uses the M close above its trailing 10 completed closes' arithmetic mean for 100% C, else 100% G, for both existing and future money. First target posts after the first M decision. Regular investment means every scheduled deposit without discretionary delay. Report all controls on identical common dates, with identical realized flows per pair.
- Unless specified otherwise start tactical policies at 80/20 C/G with matching deposit weights. Decisions to target an existing mix occur only on a regime change or a scheduled annual reset. Use one whole-account reallocation, suppress exact no-ops. Drift otherwise. A blocked change is revisited only on the next specified decision with a still-valid condition. A simultaneous reset and signal use one final target. Keep routing and balance commands distinct.
- **R** measures lower mean squared month-end underwater depth with a return floor. **W** measures greater annualized log growth of flow-adjusted wealth with terminal-wealth and risk checks. Both use all admitted monthly pairs and 10-year rolling real wealth. **F** uses next-12-month C-minus-G compounded simple return and squared forecast error versus the expanding mean of mature outcomes. **Q** uses binary Brier skill versus expanding prevalence. **S** compares real household wealth at equal annual savings. Exact rules are in the protocol. Secondary horizons never replace the registered endpoint.
- Numbers in parentheses prefixed “stress” are one-at-a-time challengers only. They never replace the center. No parameter range beyond values written here. For every rule, insufficient valid data means unavailable or inconclusive, not falsified.

## Confirmatory family

### P1 • Does a slow trend filter reduce sustained losses?

**Mechanism.** Persistent selling may make temporary partial de-risking useful. **W clock.** Compute the Fabian-style arithmetic mean of the last 39 weekly closes including this one. If P is strictly below, target 40% C. Otherwise target 100% C. Remainder G. Apply to existing holdings only. Deposits stay 80/20. Initialize on the first eligible W and reset to the current regime on the first W ending in January. Stress 35 and 43 weeks separately. No buffer or extra confirmation.

**Test R against B80** over all paired months with a ten-year wealth check. Reject advancement if the underwater metric fails the adjusted test, the return cost exceeds the registered floor, or the risk reduction is not robust to delays. Compare B60, B100 and B10 to identify simple exposure reduction.

### P2 • Does buying a drawdown improve an existing reserve policy?

**Mechanism.** Releasing a funded reserve after a decline may capture recovery, but it can add risk mid-crash. **Dly clock.** Start 80/20, deposits 80/20. Tag all G as reserve. On first observed D ≥10% in an episode, target 90% C. On D ≥20%, target 100% C. A jump across both uses one 100% target. Record the highest successfully posted rung. Do not refill depleted rungs on a bounce or sell C to reach a buy target. If already at or above the rung, mark satisfied. Revalidate blocked requests daily. On recovery to the episode high, reset to 80/20 once. Apply the B80 annual reset only outside active episodes. Stress paired thresholds (8,18) and (12,22) percent.

**Test W against B80.** Also compare B100 for the cost of holding G from inception and a calendar control targeting 90% after June, 100% after September and 80% after December each year with unchanged deposit weights. A positive post-trough return is insufficient. Reject advancement on failed W, concentration or missing funded reserve. Describe a result that loses to B100 as conditional on already owning reserves.

### P3 • Can future deposits alone exploit lower prices?

**Mechanism.** Redirecting regular savings may buy more C shares at depressed prices while protecting existing holdings from turnover. **M clock.** Start at 80/20. No existing-balance transactions. Future deposits are 100% C while D ≥10%, otherwise 80/20. Stress 8% and 12%. Use one election for every source.

**Test W against B80-flow**, defined as 80/20 initial and deposits with no rebalancing. Also report constant 100% C deposits from the same opening mix. Reject advancement on failed W or no effective election differences. Report share accumulation, incremental equity exposure and money-weighted return. A result explained by simply routing more to C is not evidence of skill versus constant C deposits.

## Savings study, kept separate

**S1 • M clock, fixed budget.** A lower price may improve the timing of discretionary deferrals. Start at 10%. Reserve six increments of five percentage points each for the year, each increment applied to **one check**. Use one increment per eligible check after D ≥10% while tokens remain. When remaining effective checks equal remaining tokens, schedule one on each. Plan at the payroll receipt deadline, using the latest eligible M state. Revert after each boosted check unless re-elected. Stress 15% drawdown only. Use constant C routing throughout. Precompute the same dollar budget under fixed pay and statutory headroom. Compare with equal dollar increments spread across all checks, with cents reconciliation and a final preannounced adjustment if feasible. No borrowing against future earnings. Set aside the full incremental budget in an external zero-return account at year start in both arms. Deduct actual extra dollars when paid, include remaining funds, and stress a documented bill return. Report feasibility and lost match. If equal budgets cannot be implemented, exclude that year from matched inference and report it explicitly.

**S endpoint** is paired ten-year real household terminal wealth. Fail the exploratory screen if the median difference is nonpositive, a defensible interval includes zero, match is sacrificed or the benefit depends on unmatched dollars. Separately replay a persistent payroll staircase (10% plus five points per specified event up to 40%, reset on a dated instruction only). This is an accounting scenario, not a timing test. Use the engine decomposition and a fully matched passive ledger.

## Bounded secondary register

Each row inherits the clocks, default information boundary, execution, benchmark and rejection rules above. Unless specified, evaluation is monthly. For exposure rules change the existing balance only and keep 80/20 deposits. Apply a December reset to the prevailing target. All parameters below are fixed.

| ID and mechanism | Inputs and rule | Horizon, comparator and rejection |
|---|---|---|
| E1 • own momentum | M, positive 12-month SPX price change targets 100% C, otherwise 40%. Persistence without moving-average smoothing. | R vs B80. Fail if no risk gain or excessive return loss. Compare B10. |
| E2 • Coppock recovery | M, WMA10 of ROC14 + ROC11 in percentage points, newest weight 10. Prior value negative and ≤ value two months ago, current above prior. Override B10's defensive state to C for three monthly decisions including the trigger. Ignore repeats while active. Match B10 deposit policy. | W vs B10. Fail if no excess growth or recovery lag eliminates gain. |
| E3 • confirmed recovery | Dly after D ≥20%, wait for first close ≥1.05 times running trough since trigger before targeting 100% C. Hold to old high, reset 80%. No 10% rung. | W vs P2. Fail if waiting reduces growth or the drawdown guard fails. |
| E4 • realized volatility | M, annualized sample SD of last 21 daily log returns times √252 above 25% targets 50% C, else 90%. Volatility clusters. | R vs B80. Fail without durable risk reduction. |
| E5 • option stress | M, add VIX ≥ prior 60-month 75th percentile to a price-only return model with D and E4 volatility. Implied risk may contain recovery information. | F vs same model without VIX and historical mean. Fail if either improvement ≤0. |
| E6 • yield curve | M, three-month mean of monthly mean 10y minus 3m Treasury spread below zero. Fit two conditional recession rates and separately C−G return means. | Q for any recession month in next 12 vs prevalence using only announced chronology for training. F for returns. A recession-only win fails allocation screen. |
| E7 • labor deterioration | M, latest vintage three-month mean unemployment rate ≥0.5 percentage points above its minimum across the previous 12 available monthly means. Fit conditional return means. | F vs mean. Fail if skill ≤0 or vintages missing. |
| E8 • credit stress | M, as-released BAA10Y rise ≥100 basis points over three completed month-ends, conditional means. Funding stress may precede de-risking. | F vs mean and E6 return model. Fail without incremental skill in both comparisons. |
| E9 • valuation | M, log CAPE with genuine publication vintages predicts next 60-month real equity annualized log return via univariate OLS. High valuations imply lower expected returns. | Squared error vs mature historical mean. Fail on wrong slope or nonpositive skill. Reconstructed valuations remain descriptive. |
| E10 • breadth | M, add mean of (advances−declines)/eligible members over 20 sessions to E5 price-only base. Narrow leadership may signal fragility. | F vs price base and mean. Ineligible without contemporaneous membership and delistings, fail on either nonpositive skill. |
| E11 • historical analogs | M, nearest five mature prior states by Euclidean distance in training-standardized D, trailing 12-month price return and E4 volatility. Equal mean of outcomes. Choose closest first, tie earlier, origins ≥12 months apart. | F vs mean and same-feature linear regression. Fail on either nonpositive skill or fewer than five candidates. |
| E12 • ensemble | M, one defensive vote each for E1 nonpositive momentum, E4 high volatility and E6 inversion. At least two votes target 40% C, otherwise 100%. No imputation or reweighting. | R vs B80 and E1. Fail without incremental improvement against both. |

**Diagnostic replication only.** Recreate the corrected monthly pivot model against expanding class prevalence at the three-month horizon with 15-month outcome maturation. Report four Brier skills, calibration and episode counts. Never turn the full-sample top decile or manual labels into orders. No new candle search or calendar-window fitting is authorized.
