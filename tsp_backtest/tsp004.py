"""Run the preregistered 100/25 graduated Fabian allocation comparison."""

import argparse
from datetime import datetime, time
from decimal import Decimal, ROUND_HALF_UP
from functools import partial
from hashlib import sha256
from pathlib import Path

from .daily_fabian import daily_reentry_targets
from .data import MIRROR_CSV, MIRROR_SHA256, download, parse_prices
from .engine import EASTERN, Reallocation, backtest
from .fabian import replay_fabian, weekly_targets
from .graduated_fabian import DEFENSIVE_C, allocation_marks, defensive_details, graduated_targets
from .historical import (BLACKOUT, CALENDAR_VERSION, END, INITIAL, SPX_SHA256, START, WARMUP,
                         exchange_sessions, fund_calendar, spx_closes)
from .metrics import annual_returns, diagnostics
from .tsp001 import CONSTRAINED, STATIC, UNCAPPED, _counts, _signal_rows, _transaction_rows
from .tsp002 import (EXPERIMENTAL as CONFIRM2, EXPERIMENTAL_UNCAPPED as CONFIRM2_UNCAPPED,
                     MATCHED, _baseline_check, _events, _matched_ledger, _matched_requests)
from .tsp002_analysis import paired_bootstrap, start_sensitivity, trip_totals
from .tsp003 import DAILY, DAILY_UNCAPPED, _charts, _verify_and_summarize, _write_bundle
from .tsp003_analysis import exposure_attribution

PROTOCOL = "ee3ae3cae59be6fe189a52f527413e1a7530ff74"
BASELINE = "4d2a75774e72b3641f59077b02dd22f1e5ea315e"
GRAD = "fabian_100_25_constrained"
GRAD_UNCAPPED = "fabian_100_25_uncapped"
CHART = (
    ("always_c", "100% C", "#263444", "-"),
    (MATCHED, "Exposure-matched quarterly", "#886817", ":"),
    (CONSTRAINED, "Original, constrained", "#086b8a", "-"),
    (UNCAPPED, "Original, uncapped", "#086b8a", "--"),
    (GRAD, "100/25, constrained", "#6d4a9b", "-"),
    (GRAD_UNCAPPED, "100/25, uncapped", "#6d4a9b", "--"),
)


def _trades(key, replay, dates, market, prices):
    rows = _transaction_rows(key, replay.result, replay.request_kinds, dates, market, prices)
    if key in (GRAD, GRAD_UNCAPPED):
        for row in rows:
            row["signal_direction"] = "exit" if row["target_c_percent"] == DEFENSIVE_C else "reentry"
    return rows


def _annotated_trades(rows, marks):
    lookup = {row["date"]: row for row in marks}
    for row in rows:
        scheduled = lookup.get(row["scheduled_date"])
        yield {
            **row,
            "pre_posting_c_weight": scheduled["pre_posting_c_weight"] if scheduled else None,
            "post_close_c_weight": scheduled["post_close_c_weight"] if scheduled else None,
        }


def _decision(performance, starts, events, uncertainty, attribution, lags):
    a, b, passive = (performance[key] for key in (CONSTRAINED, GRAD, MATCHED))

    def wins(rows, group, metric):
        original = {row[group]: row[metric] for row in rows if row["strategy"] == CONSTRAINED}
        experiment = {row[group]: row[metric] for row in rows if row["strategy"] == GRAD}
        return sum(experiment[key] > value for key, value in original.items()), len(original)

    annual_wins, annual_n = wins([r for r in starts if r["first_close"] != START.isoformat()],
                                 "first_close", "terminal_value")
    event_wins, event_n = wins(events, "event", "total_return")
    drawdown_delta = b["max_drawdown"] - a["max_drawdown"]
    criteria = {
        "beats_original_wealth": b["terminal_value"] > a["terminal_value"],
        "beats_matched_passive_wealth": b["terminal_value"] > passive["terminal_value"],
        "majority_annual_starts_improved": annual_wins > annual_n / 2,
        "three_event_windows_improved": event_wins >= 3,
        "within_provisional_drawdown_tolerance": drawdown_delta >= -0.05,
        "bootstrap_lower_bound_positive": uncertainty["percentile_2_5"] > 0,
        "positive_without_best_event": attribution["log_difference_after_excluding_best_positive_event"] > 0,
        "positive_without_best_run": attribution["log_difference_after_excluding_best_positive_run"] > 0,
        "positive_at_both_added_lags": all(r["paired_terminal_difference"] > 0 for r in lags[1:]),
    }
    if all(criteria.values()):
        label = "retain_as_candidate"
    elif ((not criteria["beats_original_wealth"] and not criteria["majority_annual_starts_improved"])
          or (not criteria["within_provisional_drawdown_tolerance"]
              and not criteria["beats_matched_passive_wealth"])):
        label = "reject"
    else:
        label = "inconclusive"
    return {"classification": label, "annual_start_wins": annual_wins, "annual_starts": annual_n,
            "event_window_wins": event_wins, "event_windows": event_n, "retention_criteria": criteria}


def run(cg_raw, spx_raw, output):
    if output.exists():
        raise ValueError(f"Output directory already exists: {output}")
    if sha256(cg_raw).hexdigest() != MIRROR_SHA256:
        raise ValueError("C/G source bytes must match the TSP-001 snapshot")
    prices, spx = parse_prices(cg_raw).prices, spx_closes(spx_raw)
    market = exchange_sessions(WARMUP, END)
    if {day for day in market if day <= END} != {day for day in spx if WARMUP <= day <= END}:
        raise ValueError("Unreconciled SPX observations")
    calendar = fund_calendar(market, prices, START, END)
    dates = calendar.valuations
    as_of = datetime.combine(END, time.max, EASTERN)
    weekly = weekly_targets(market, spx, as_of)
    two_week = weekly_targets(market, spx, as_of, exit_confirmations=2)
    daily = daily_reentry_targets(market, spx, as_of)
    graduated = graduated_targets(weekly)
    binary_rules = {
        CONSTRAINED: (weekly, True), UNCAPPED: (weekly, False),
        CONFIRM2: (two_week, True), CONFIRM2_UNCAPPED: (two_week, False),
        DAILY: (daily, True), DAILY_UNCAPPED: (daily, False),
    }
    rules = binary_rules | {GRAD: (graduated, True), GRAD_UNCAPPED: (graduated, False)}

    def replay(rows, limited, lag=0):
        return replay_fabian(rows, prices, dates, calendar.processing, market, BLACKOUT,
                             initial_value=INITIAL, enforce_monthly_limit=limited,
                             extra_posting_sessions=lag)

    targets = dict(STATIC)
    results = {key: backtest(prices, dates, initial_value=INITIAL, initial_c_percent=value)
               for key, value in targets.items()}
    trades = {key: [] for key in STATIC}
    for key, (rows, limited) in rules.items():
        targets[key] = next(r.target for r in reversed(rows) if r.calculated_at <= market[START])
        result = replay(rows, limited)
        results[key] = result.result
        trades[key] = _trades(key, result, dates, market, prices)
    _baseline_check(results, trades, prices, weekly)
    exposure = diagnostics(results[GRAD].balances, prices)["average_c_exposure"]
    target = int((Decimal(str(exposure)) * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    targets[MATCHED] = target
    requests = [Reallocation(target, when, when, when) for when in _matched_requests(calendar.processing)]
    results[MATCHED] = backtest(prices, dates, requests, initial_value=INITIAL, initial_c_percent=target,
                               processing_sessions=calendar.processing, unavailable_request_dates=BLACKOUT)
    trades[MATCHED] = _matched_ledger(results[MATCHED], trades[CONSTRAINED][0].keys())

    performance, trips = _verify_and_summarize(results, trades, prices, targets, binary_rules)
    pairs = (("constrained", CONSTRAINED, GRAD), ("uncapped", UNCAPPED, GRAD_UNCAPPED))
    marks = {key: allocation_marks(results[key], prices, targets[key])
             for _, a, b in pairs for key in (a, b)}
    defensive_stints = []
    for key in (GRAD, GRAD_UNCAPPED):
        trips[key], defensive = defensive_details(key, marks[key], prices)
        defensive_stints.extend(trips[key])
        performance[key].update(defensive | trip_totals(trips[key]))
    events, event_actions = _events(results, prices, dates, trades, trips)
    starts = start_sensitivity(results, dates, prices)
    uncertainty = paired_bootstrap(results[CONSTRAINED], results[GRAD])

    runs, event_wealth, contributions, changes = [], [], {}, {}
    for label, old, new in pairs:
        states = tuple([m["posted_target_c_percent"] for m in marks[key]] for key in (old, new))
        intervals, windows, concentrations = exposure_attribution(
            label, results[old], results[new], dates, posted_states=states)
        runs.extend(intervals)
        event_wealth.extend(windows)
        contributions[label] = concentrations
        a, b = performance[old], performance[new]
        changes[label] = {field: b[field] - a[field] for field in (
            "terminal_value", "cagr", "max_drawdown", "longest_drawdown_calendar_days",
            "average_c_exposure", "rejected", "executed", "whipsaws", "whipsaw_cost",
        )}
        changes[label]["relative_terminal_wealth"] = b["terminal_value"] / a["terminal_value"] - 1

    lag_rows, lag_trades = [], []
    for lag in (0, 1, 2):
        comparison = {}
        for key, rows in ((CONSTRAINED, weekly), (GRAD, graduated)):
            if lag:
                result = replay(rows, True, lag)
                orders = _trades(key, result, dates, market, prices)
                comparison[key] = diagnostics(result.result.balances, prices) | _counts(orders)
                lag_trades.extend({"extra_posting_sessions": lag, **r} for r in orders)
            else:
                comparison[key] = performance[key]
        a, b = comparison[CONSTRAINED], comparison[GRAD]
        lag_rows.append({
            "extra_posting_sessions": lag,
            "original_terminal": a["terminal_value"], "graduated_terminal": b["terminal_value"],
            "paired_terminal_difference": b["terminal_value"] - a["terminal_value"],
            "original_max_drawdown": a["max_drawdown"], "graduated_max_drawdown": b["max_drawdown"],
            "original_rejected": a["rejected"], "graduated_rejected": b["rejected"],
            "original_outside_window": a["outside_window"], "graduated_outside_window": b["outside_window"],
        })
    report = {
        "experiment": "TSP-004", "status": "provisional_retrospective",
        "protocol_commit": PROTOCOL, "baseline_commit": BASELINE,
        "start": START.isoformat(), "end": END.isoformat(), "initial_value": str(INITIAL),
        "valuation_sessions": len(dates), "processing_sessions": len(calendar.processing),
        "cg_sha256": MIRROR_SHA256, "spx_sha256": SPX_SHA256,
        "market_calendar": f"XNYS exchange-calendars {CALENDAR_VERSION}",
        "market_calendar_sha256": sha256(
            "".join(f"{day},{close.isoformat()}\n" for day, close in market.items()).encode()
        ).hexdigest(),
        "initial_c_percent": targets, "matched_target_c_percent": target,
        "matched_realized_minus_graduated_exposure": performance[MATCHED]["average_c_exposure"] - exposure,
        "strategy_metrics": performance, "graduated_minus_original": changes,
        "wealth_attribution": contributions, "paired_bootstrap": uncertainty,
        "execution_lag_sensitivity": lag_rows,
        "decision": _decision(performance, starts, events, uncertainty, contributions["constrained"], lag_rows),
        "prospective": {"first_close_on_or_after": "2027-01-01", "last_close_on_or_before": "2031-12-31",
                        "weekly_sma_length": 39, "bullish_c_percent": 100, "defensive_c_percent": DEFENSIVE_C},
    }
    signal_rows = _signal_rows(weekly)
    for row, graduated_week in zip(signal_rows, graduated):
        row["graduated_target_c_percent"] = graduated_week.target
    _write_bundle(output, report, dates, results, {
        "signals.csv": signal_rows,
        "transactions.csv": [r for key, group in trades.items()
                             for r in _annotated_trades(group, marks.get(key, []))],
        "allocation_ledger.csv": [{"strategy": key, **r} for key, group in marks.items() for r in group],
        "defensive_stints.csv": defensive_stints,
        "binary_whipsaw_round_trips.csv": [
            r for key in binary_rules for r in trips[key]
        ],
        "exposure_attribution.csv": runs, "event_wealth_attribution.csv": event_wealth,
        "event_metrics.csv": events, "event_actions.csv": event_actions,
        "start_date_sensitivity.csv": starts, "execution_lag_sensitivity.csv": lag_rows,
        "lag_transactions.csv": lag_trades,
        "calendar_year_returns.csv": [{"strategy": key, **r} for key, result in results.items()
                                      for r in annual_returns(result.balances)],
    }, chart=partial(_charts, selected=CHART, title="TSP-004  |  Graduated Fabian 100/25"))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cg-source", type=Path)
    parser.add_argument("--spx", type=Path, default=Path("spx-long-ohlc.js"))
    args = parser.parse_args()
    try:
        result = run(args.cg_source.read_bytes() if args.cg_source else download(MIRROR_CSV),
                     args.spx.read_bytes(), args.output)
    except (ImportError, OSError, ArithmeticError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    print(f"TSP-004 complete: {result['decision']['classification']}, {args.output}")


if __name__ == "__main__":
    main()
