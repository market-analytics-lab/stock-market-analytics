# TSP C/G backtest foundation

Run the offline verification with Python 3.12 and an IANA time-zone database.

```sh
python3 -m unittest discover -s tests -v
```

The following command reproduces the synthetic portfolio ledger from the repository root.

```sh
python3 -m tsp_backtest replay --prices tests/fixtures/tsp/prices.csv --calendar tests/fixtures/tsp/sessions.csv --requests tests/fixtures/tsp/requests.csv --initial-value 1000
```

The ledger starts at $1,000 and marks to $1,200 on January 29 before posting a 25% C reallocation. It finishes January at $1,190. The weekend-delayed 100% G order posts February 2 at $1,150. The final G close values the portfolio at $1,265, for a 26.5% return. All prices and requests in the fixture are synthetic.

## Acquire share prices

This command reproduces the pinned snapshot in a new directory.

```sh
python3 -m tsp_backtest ingest --output downloads/tsp-cg-pinned
```

This verifies the source SHA-256 and archives the input bytes in `source.csv`, paired dates and prices in `cg-prices.csv`, and provenance and both hashes in `manifest.json`. The same input yields the same bytes. Choose a new output directory for a new retrieval. Keep downloads out of Git.

For a current official download, add `--official` and use a new output directory. The URL is the CSV used by the TSP share-price page, identified in the archived source notes. If access is restricted, download **All share prices → All Time → Actions → Download CSV** from the public TSP page and pass its path using `--input`. Use `--source-url` to record the origin of a local file and `--sha256` to check known bytes. [TSP download page](https://www.tsp.gov/share-price-history/) · [Official CSV endpoint](https://www.tsp.gov/data/fund-price-history.csv) · [Archived source notes](https://github.com/grummpy/TSPPredictor/blob/a054072370e1caa46edc9451cbe5eed1c09447cf/data/snapshot/SOURCES.md)

| Verified snapshot property | Value |
| --- | --- |
| Source | Public GitHub mirror of TSP exports, commit `6d5215118ab0adadce4de31aea0cda4b7347bc81` |
| Paired C/G rows | 5,869 from 2003-06-02 through 2026-12-03 inclusive |
| Source SHA-256 | `83605cdf72405810d1c33af826ed66d6520b567d034e714bb231da42377af5c3` |
| Normalized SHA-256 | `400d5c231ef73a8c53826dd68abb1a6da98b72781b8466b953ac7492fb5cf897` |
| Comparison | Both C and G values agree on all 5,829 overlapping session dates with the separately archived October 2026 extract. The mirror has 40 newer dates. |

Direct TSP.gov and eCFR access was blocked by this Cloud environment's published network policy. The comparison uses two independently archived copies of the same underlying official data. The live downloader has local parser and archived-input coverage. A direct round trip still needs verification from an environment with access. [Pinned mirror](https://github.com/CAshad0w/tsp-share-price-history/blob/6d5215118ab0adadce4de31aea0cda4b7347bc81/data/tsp-share-price-history.csv) · [Second archived extract](https://github.com/grummpy/TSPPredictor/blob/a054072370e1caa46edc9451cbe5eed1c09447cf/data/snapshot/tsp_daily_share_prices.csv)

Coverage starts with the first weekday valuation after the May 2003 conversion to daily prices. The secondary archive includes a Saturday 2003-05-31 $10 initialization row. The loader excludes that record when present. It rejects malformed or missing C/G pairs and duplicate dates. It has no prices before daily inception or after the selected snapshot end. SPX, money-market, or interest-rate proxies are outside this dataset.

As a valuation check, the always-C and always-G ledgers across the 5,869 observed dates each matched starting capital multiplied by the relevant last-to-first share-price ratio. These runs used zero requests.

As a cross-check, XNYS from `exchange-calendars==4.11.3` has 5,916 sessions in the pinned span. TSP has no extra observations and omits 47 XNYS dates. Of those, 45 fall on October federal holidays or Veterans Day observances. The other dates are **2022-05-27** and **2022-05-31**, which are absent from both TSP archives around the 2022 recordkeeper transition. This comparison does not establish the exact dates transfers could be requested during that transition. Verify the processing calendar and any blackout periods independently before use in a historical strategy evaluation. The engine performs no interpolation or forward-fill.

## Replay inputs and timing

- `--prices` accepts the normalized C/G CSV. `--calendar` is a separate, increasing `date` CSV of TSP business sessions in the valuation window. It must include all and only modeled balance-valuation dates, including the initial close. Reconcile it against TSP closures before replay. The engine rejects missing prices on an included date and rejects quoted dates skipped within the window.
- The optional `--requests` CSV has the same five columns as the fixture. `target_c_percent` is a whole number from 0 to 100. G receives the remainder. Timestamps are ISO 8601 with a UTC offset. Use `observed_at` for when all signal inputs became available, `calculated_at` for when the target was computed, and `requested_at` for when the instruction was submitted. Set `close_session` to the latest source close used by a closing-price signal, even when publication is later. Leave it blank for signals that do not use a closing price.
- The engine enforces observation ≤ calculation ≤ request, and schedules any marked close-based request strictly after that source session. Supply the actual release or modeled vendor availability timestamp upstream. The engine can validate timestamps and scheduling, while a causal signal generator and a source audit must establish that the timestamp represents the input vintage.
- Before noon Eastern on a business day, a request is scheduled for that date. At noon or later, or on a non-business day, it moves to the next supplied session. US daylight saving is handled by `America/New_York`. Any request beyond the valuation window is reported as outside the window.
- Up to two posted moves of either direction are unrestricted per posting calendar month. Subsequent reallocations can only move money into G. For a target allocation, this means a lower C weight than the drifted holdings immediately before the posting, measured at posting prices. The price-based comparison enforces the rule at execution against the already frozen request. It never changes the target. Rejected orders and modeled no-ops do not consume a slot.
- The old shares earn the return through the posting close. That same valuation sets the new share counts at that date's prices. The new shares start earning returns on the following valuation interval. The ledger reports close value, close-to-close return, post-close shares, scheduled and actual posting dates, and request status. The first close seeds shares and has no return. Use `--initial-unrestricted-used` to model slots already used in the first month.

The timing rules implement the ordinary electronic-request provisions of § 1601.32(a)(1), (a)(2), (a)(4) and (b). The two-per-month cap took effect May 1, 2008. Applying this engine before that date is a current-rule counterfactual. [eCFR](https://www.ecfr.gov/current/title-5/section-1601.32) · [Archived rule text](https://github.com/grummpy/TSPPredictor/blob/a054072370e1caa46edc9451cbe5eed1c09447cf/data/snapshot/rules/ecfr_5cfr1601.32_2026-10-06.txt) · [TSP transaction guidance](https://www.tsp.gov/how-to-change-your-tsp-investments/) · [2008 effective-date notice](https://www.govinfo.gov/content/pkg/FR-2008-04-24/html/E8-8957.htm)

The foundation CLI models one account and C/G target reallocations. It assumes frictionless fractional shares, no contributions or withdrawals, a no-op when weights are equal, and the latest request as the operative instruction when several requests map to the same close. Explicit cancellations, recordkeeper outages or corrections, blackout-specific request handling, contribution elections, and dollar or source-fund transfer tickets are outside the model. Historical share prices can reflect corrections unavailable live. Use timestamped SPX vintages and a documented TSP calendar before interpreting any strategy results.

## GitHub verification

`Verify TSP backtest foundation` is a manual workflow on `ubuntu-latest`. It runs the offline tests and retrieves the hash-pinned mirror. The workflow must be present on the default branch before GitHub exposes manual dispatch. The same commands can be run from the feature branch without triggering a site build.

The [TSP-001 runner](tsp-001-results.md) supplies separate valuation and processing calendars to the engine and models the 2022 blackout. See the [SPX repository audit](tsp-audit.md) and [experiment registry](tsp-experiments.md).
