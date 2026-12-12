# What the current dashboard establishes

[Plan](../../../RESEARCH_PLAN.md) · [Pinned source](https://github.com/market-analytics-lab/stock-market-analytics/tree/817874537bc390b221f63e3aba8ce9ea0e7b317c) · [Raw diagnostics](snapshot.txt)

**Verdict, 12 December 2026.** Preserve the historical viewer, signal definitions, offline reporting pattern and regression fixtures. Treat every existing market result as exploratory. None measures whether an investor could move between C and G on permitted dates and end up better off after the cost of time out of equities. The best initial use of the existing low signal is a replication test.

## Scope and evidence

Checked the 50 tracked files by inventory on main at `817874537bc390b221f63e3aba8ce9ea0e7b317c`. Reviewed README, live entry points, active research code, importers, archived payloads, four workflows and tests. Recomputed key diagnostics against those files. No refresh, website deployment, broker connection, personal inputs or optimization. This is a source and offline test audit. It does not certify the live browser, the vendors' accuracy, complete exchange calendars or historical uptime.

| Asset | Measured at this commit | What can be reused and what must change |
|---|---|---|
| spx-long-ohlc.js | 17,563 daily rows, 1957-03-04 through 2026-12-11. Zero non-increasing dates or invalid OHLC inequalities | Candidate price signal after independent calendar and close reconciliation. Yahoo archive via vijinho, bridge and recent feed have different provenance. Source dates alone cannot show when corrections became known. |
| spx-ohlc-data.js | 523 daily rows from 2024-11-11, all identical to long overlap. Also 1,175 one-minute, 913 five-minute and 357 hourly bars | Use overlap as a consistency test only. One feed updates the other. Intraday data are unnecessary for strategic decisions. |
| spx-history-data.js | 1,872 monthly levels, 1871-01 to 2026-12, 1,871 classified complete | Monthly composite/averages, price only. Provenance changes within the mirror and again in October 2026. Neither a month-end close nor a reinvested wealth index. |
| spx-vix-data.js | 443 month-end observations Jan 1990–Nov 2026 plus a latest daily pair | Keep as dated context. Stored month keys denote the first of the month although values come from its end. No full daily history here. |
| spx-breadth-data.js | 501 dates 2024-12-12 to 2026-12-11, metadata universe 503 | Context only. Current membership conditions on survival. Require contemporaneous members, deletions, suspensions and corporate actions. |
| spx-turning-points.js | 175 dates through 2026-10-06. dH/dL 63 each, JH/JL 22/21, RH/RL 3 each | Human-selected close dates. No entry-time audit trail or guarantee of exhaustive negatives. Date-key deduplication can hide competing labels. Keep in a separate namespace. |
| Absent | No C, G or L share ledger, dated pay calendar, rule versions, macro vintages, total-return investable benchmark or trial ledger | A separate simulator and immutable inputs are necessary before estimating allocation value. |

**OHLC quality.** The repository's near-flat criterion (high minus low ≤0.011 index points) flags 1,255 bars, including **38 from 1962 onward**. Among within-decade comparisons, opens equal the preceding close exactly 1,920/1,986 times in 1962–69, 1,603/2,514 in 2000–09 and 1/1,745 in 2020–26. This large change could reflect index construction or vendor conventions. It does not establish invented values. Exclude gap, body and wick research until the fields are independently validated by era. A start-date filter alone is inadequate.

## What the indicators actually measure

- **Fabian adaptation** in `spx-timing-indicators.js:41–115` uses a 39-week SMA including the completed weekly close. Zero buffer, one confirmation, first valid average initializes state. Default 232 events across the archive. The ±15-session comparison finds 13/88 labeled highs and 23/87 lows. The original fund composite is absent.
- **Coppock** in the same file at lines 116–170 uses a 10-month linear WMA of percentage changes over 14 and 11 months. A turn needs the current month's confirmation. Positive peaks are a symmetric extension. 79 events, matching 11 highs and 2 lows. A turn's plotted trough date cannot be its order date.
- Both matches include late signals, permit many-to-one matches, and omit false-alarm costs. Adjustable settings and tolerance expose multiple testing. Last Friday/last weekday heuristics can suppress a finished holiday-shortened period until a later row appears. Use actual sessions and prefix-by-prefix replay. Preserve formulas and unit tests, discard the match fraction as a trading criterion.
- Hand-built elapsed-day windows from the last annotation and the daily RSI/SMA vote lists are descriptive. Neither constitutes a calibrated probability. Browser-local annotations have no role in research labels.

## Reproduced monthly model

`spx-pattern-engine.js:18–155` builds 16 features and four ridge logistic models with expanding 60-month refits and training-only standardization. The target is a pivot in the next three months. Moderate and major outcomes use ±2/±5 local extrema, 6%/16% subsequent reversals within 6/12 months **and** 2.5%/5% incoming moves over six months. The latter tests are easy to miss in the prose. A major pivot takes priority at the same pivot month. The overlapping three-month windows are dependent. A sum of marginal probabilities for different types is not generally a union probability.

**Defect with a measured effect.** The code filters a complete series at line 15 but calculates pivots, training boundaries and the final fit from raw length at lines 58–91 and 128–154. The nominal 15-month maturation rule admits September 2025 when December 2026 is partial. The final fit also sees more information than the stated November forecast date. Removing only the incomplete row moves the last eligible origin to August 2025, changes 429 to 428 origins and changes November's major-low estimate from 10.7532% to 10.7567%. The change is small here. The information boundary is consequential. Filter inputs before feature and label creation and require actual availability by each decision.

| Outcome | Jan 1990–Aug 2025 positives / 428 | Top 43 hits | Brier skill vs fitted base | 1930–89 top 72 hits | Earlier Brier skill |
|---|---:|---:|---:|---:|---:|
| Moderate high | 45 | 8 | +1.69% | 13 | −2.70% |
| Moderate low | 64 | 5 | −0.05% | 11 | −1.31% |
| Major high | 15 | 0 | −1.13% | 4 | −0.81% |
| Major low | 33 | 9 | +3.16% | 16 | −0.03% |

These are positive **forecast windows**, not distinct market cycles. Replaying the earlier era by moving the evaluation origin to 1930 and stopping inputs at March 1991 matches all four static `spx-era-report.js` summaries to 1e−10. The repository does not supply a dedicated era builder. The major-low ranking is worth investigating, but probability skill changes sign. Lines 164–192 rank the entire test history and explicitly mark chart thresholds retrospective. Using those thresholds in a backtest would leak future score distributions. Refit thresholds on past data only.

**VIX and breadth.** `spx-pattern-context.js:11–59` uses prior 60 monthly VIX observations for quartiles. In the complete-only rerun, major-low positives were 18/126 elevated, 11/122 ordinary and 1/120 subdued. These raw counts can reflect the drawdown already underway. Require incremental skill over price and realized volatility, vintage-aware month-end release times, clustered inference and a separate action test. Breadth compares 20 matched rows with price and five recent net advances. It is neither a full historical panel nor an input to the monthly model.

## Candlestick evidence and search burden

The original generator masks the three sessions before the split, fits 1997–2018 (5,533 windows) and ranks 43,266 candidates on training support and a Wilson-based score. The expanded generator uses 1,020 features, 28 families and 205,892 candidates, 4,527 training windows through 2014 and 1,003 validation windows in 2015–18. It reranks up to 300 training finalists per class. Both report 1,995 eligible 2019+ sessions. See `generate_spx_candle_report.cjs:31–72,210–246` and `spx-candle-advanced.cjs:26–53,299–364`.

| First listed rule per class | Original training hits/fires | Original 2019+ | Expanded 2019+ |
|---|---:|---:|---:|
| dH | 15/138 | 0/7 | 0/17 |
| dL | 54/685 | 20/195 | 11/129 |
| JH | 4/24 | 0/41 | 0/25 |
| JL | 7/53 | 0/11 | 0/8 |

These are individual leaders, not ensemble returns. The original dL's 20 hits cover 11 different labels, the expanded dL's 11 cover seven. Adjacent windows multiply hits. Three-session purging helps with overlap but cannot repair hindsight labeling, repeated inspection of 2019+, selection across model revisions or incomplete annotation after October 6. Missing labels must remain unknown. RH/RL each have just two pre-2019 examples. A nominal binomial interval cannot correct selection across these correlated searches. Do not sum candidate counts as independent tests.

The 1962–96 backcasts use rules chosen from later labels. Training-era circles, seven/eight-rule voting, cooldowns and the post-label watchlist are visual aids. The expanded pivot check at lines 483–506 uses a **65-session** low despite a “20+” source string, a five-session pivot and a 4% rebound 5–15 sessions later. Only `knownAfter` can inform a decision. Use its separation of pivot and knowledge time as a design pattern.

## Engineering and publication

- `index.html:13–30` loads static global data, Lightweight Charts 5.0.9 via CDN, timing math, two charts and dashboard scripts. `tv-chart.js` handles aggregation and scales, `app.js` theme/fullscreen, pattern dashboard/context display evidence and `spx-candle-explorer.js` handles controls, labels and overlays. Legacy chart.js and spx-data.js are outside the active script chain. Keep CSS, chart attribution and local preferences intact. Avoid eager loading additional data or model fitting on the main page.
- `build_ohlc.py` checks ordering and symbol on relevant paths. Backfill and repair scripts add historical coverage with count and gap checks. `refresh_spx.py:60–165` uses a 16:20 ET guard, key merges, rolling 4,000-row daily retention and monthly regeneration from October 2026. Eventually that retention can truncate the regenerated suffix. `refresh_spx_long.py:21–50` replaces same-day bars and hashes only the last five for cache versioning. Preserve input vintages and detect gaps independently.
- `refresh_context.py:53–115,135–164` drops invalid rows and keeps older snapshots on failure. Last date and count checks cannot prove complete coverage. UTC month rollover alone cannot prove a final observation is present. `spx-candle-miner.js` checks shapes, end dates and counts, missing same-count label edits and potentially stale reports bounded to their own end date. Use content hashes across a single versioned bundle.
- Four workflows. **refresh-spx** schedules three Chicago attempts, allows model/context failures before an explicit main push and Pages build. A caught context error can leave stale data with a successful process exit. **backfill-spx-daily** and **build-spx-candle-report** also write main and request Pages builds. Their concurrency groups differ. Rebase retries do not ensure regenerated inputs agree. Never dispatch these from the research branch. **test-spx-pattern** is read-only, path-filtered on main or manual, with no pull-request trigger. A push-run query returned no runs for this exact head. No inference about the deployed site's health follows.
- Root MIT terms do not grant redistribution of third-party market data. No credentials or external API calls are needed for the diagnostics.

## Reproduction and test debt

From the Phase 1 commit, with the pinned dashboard files intact, run independently from the repository root.

```sh
python3 -B -m unittest discover -p '*_test.py'
for file in *-test.cjs; do node "$file" || printf 'FAILED %s\n' "$file"; done
node research/tsp/phase1/audit.cjs
```

Python 3.12.16 passed all 15 tests. Node 24.24.0 passed long, timing, pattern, candle and advanced suites. **candle UI failed** at explorer line 76. The mock scale at `spx-candle-ui-test.cjs:67–81` lacks subscribeVisibleLogicalRangeChange. Test the callback and real chart integration separately. The candle test's success string says 159 although assertions check 175. The pattern prefix test compares 309 historical predictions, but misses the final-fit partial-month defect. Add a partial-tail mutation test, holiday prefix cases, frozen-label tests and workflow freshness checks separately from this research branch. No existing defect was patched in Phase 1.
