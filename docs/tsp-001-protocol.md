# TSP-001 frozen benchmark protocol

Status at registration is pre-evaluation. The foundation revision is `d863465429949e4847e316f5de1e4862aa7b1ab5`. This is retrospective historical research. The evaluation window includes periods already examined for other research.

## Sample and portfolio comparisons

- Initialize $100,000 at the TSP close on **2008-05-01** and mark through the TSP close on **2026-12-03**. Use one account with zero prior May transfers and no contributions, withdrawals, or additional transaction costs.
- Use the pinned C/G snapshot already verified against another archived TSP extract. Use the foundation's committed SPX OHLC archive at the registered revision. Use the independent XNYS calendar from `exchange-calendars==4.11.3` and SPX observations from January 2007 for warm-up.
- Compare 100% C, 100% G, static initial 80% C / 20% G, static initial 60% C / 40% G, constrained Fabian, and Fabian with the monthly cap removed. Static allocations drift with prices. Both Fabian cases share all other rules.

## Fabian signals and execution

- Take the official scheduled final XNYS close of each Monday-based exchange week. Use the current and previous 38 completed weekly SPX closes for a 39-week simple average. Use a zero price buffer and one confirmation. Closing above the SMA selects C. Closing below selects G. Equality carries the prior state. The first eligible week initializes state without an order.
- Initialize the Fabian holdings to the last observed warm-up state at the start close, using C for a neutral state. Act after each later regime change. A missing expected observation fails the evaluation. A trailing partial week produces no signal.
- Model closing data as available 30 minutes after the scheduled close, calculation one minute later, and initial submission one minute after calculation. Actual historical vendor release timestamps are unavailable. Scheduled market closures, including half days, are used as documented; unexpected delays outside the modeled blackout are unobserved.
- Apply noon Eastern processing and posting-date prices. Use reconciled market sessions minus observed October federal holidays and Veterans Day as the normal TSP valuation schedule. The transition removes 2022-05-27 and 2022-05-31 as valuation dates. Keep 2022-05-26 for marking existing holdings. For a conservative date-granular model, disable submissions and postings from 2022-05-26 through 2022-05-31 inclusive and resume June 1. The agency documents the dates, with intraday channel availability on the boundary unverified.
- A blackout attempt is logged as blocked. A rejected or blocked request is terminal. If its signal is still the latest calculated target, issue a new request at 09:00 Eastern on the first eligible processing day after the blackout or, for a monthly-cap rejection, on the first processing day of the next month. Record its original signal and new request time. A newer contrary signal invalidates the retry. Latest request for a common posting close supersedes earlier requests under the foundation convention. The unbounded comparison disables only the monthly-cap check.

## Diagnostics

- Calculate elapsed-year CAGR using 365.2425 days, maximum peak-to-trough drawdown, and longest peak-to-recovery duration in elapsed calendar days, counting open episodes through the last observed close. Annualize simple valuation-interval volatility with 252 intervals. For Sharpe and Sortino, subtract matched G interval returns, use sample excess-return standard deviation for Sharpe and root-mean-square downside excess of all intervals for Sortino. Return null when a ratio is undefined.
- Compound calendar-year returns using the last available mark, with the first and last years flagged as partial. Weight C exposure at the previous close by elapsed calendar days. Report time with positive C exposure and average C capital exposure.
- Record gross defensive losses avoided and gains missed as sums of interval dollar differences between the G holdings and the same prior-close capital hypothetically invested in C. Record fills, attempted requests, status, and signal-to-posting delays in elapsed time and TSP valuation sessions. Attribute cap impact by paired constrained versus unbounded wealth, drawdown, exposure, and differences in moves and timings.
- Use fixed event windows 2008-05-01 through 2009-12-31, calendar 2011, calendar 2015–2016, 2018-09-28 through 2019-06-28, calendar 2020, and 2022-01-01 through 2023-12-29. Measure between the first and last observed marks inside each window. Show changes in signals and fills during those windows. These are descriptive episode diagnostics.
