"""Run the preregistered TSP-002 Fabian exit-confirmation comparison."""

import argparse
from bisect import bisect_left, bisect_right
import csv
from datetime import date, datetime, time
from decimal import Decimal, ROUND_HALF_UP
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from .data import MIRROR_CSV, MIRROR_SHA256, download, parse_prices
from .engine import EASTERN, Reallocation, backtest
from .fabian import replay_fabian, weekly_targets
from .historical import (
    BLACKOUT, CALENDAR_VERSION, END, INITIAL, SPX_SHA256, START, WARMUP,
    exchange_sessions, fund_calendar, spx_closes,
)
from .metrics import diagnostics, drawdowns, verify_terminal_value
from .tsp001 import (
    CONSTRAINED, EVENTS, STATIC, UNCAPPED, _counts, _csv, _signal_rows, _transaction_rows, _write_csv,
)
from .tsp002_analysis import defensive_trips, exit_attribution, paired_bootstrap, start_sensitivity, trip_totals

PROTOCOL = "a0bb612a3a2d392d01c2bb59f6036be2d360ff91"
BASELINE = "b76905b7dd8f5b78f9a35e41834dd4f58b00b7ce"
EXPERIMENTAL = "fabian_confirm2_constrained"
EXPERIMENTAL_UNCAPPED = "fabian_confirm2_uncapped"
MATCHED = "matched_quarterly"
ARTIFACTS = Path(__file__).resolve().parents[1] / "docs" / "research" / "tsp-001"


def _matched_requests(processing):
    first = {}
    for day in processing:
        first.setdefault((day.year, (day.month - 1) // 3), day)
    return tuple(datetime.combine(day, time(9), EASTERN) for day in list(first.values())[1:])


def _matched_ledger(result, columns):
    rows = []
    for p in result.postings:
        r = p.request
        rows.append(dict.fromkeys(columns) | {
            "strategy": MATCHED,
            "target_c_percent": r.target_c_percent,
            "signal_direction": "rebalance",
            "observed_at": r.observed_at.isoformat(),
            "calculated_at": r.calculated_at.isoformat(),
            "request_kind": "quarterly_rebalance",
            "requested_at": r.requested_at.isoformat(),
            "request_date_et": r.requested_at.date(),
            "scheduled_date": p.scheduled_date,
            "posting_date": p.posting_date,
            "status": p.status,
            "unrestricted_used": p.unrestricted_used,
            "signal_to_post_calendar_days": None,
            "signal_to_post_valuation_sessions": None,
        })
    return rows


def _baseline_check(results, trades, prices, weeks):
    """Require the original configuration to reproduce the committed TSP-001 observations."""
    expected = json.loads((ARTIFACTS / "performance.json").read_text())
    with (ARTIFACTS / "signals.csv").open(encoding="utf-8", newline="") as stream:
        prior_signals = list(csv.DictReader(stream))
    with (ARTIFACTS / "transactions.csv").open(encoding="utf-8", newline="") as stream:
        prior_trades = list(csv.DictReader(stream))
    with gzip.open(ARTIFACTS / "daily_equity.csv.gz", "rt", encoding="utf-8") as stream:
        prior_equity = list(csv.DictReader(stream))

    def as_csv_rows(rows):
        buf = io.StringIO()
        _csv(buf, rows)
        return list(csv.DictReader(io.StringIO(buf.getvalue())))

    if as_csv_rows(_signal_rows(weeks)) != prior_signals:
        raise ArithmeticError("Original Fabian signal ledger differs from TSP-001")
    if as_csv_rows(trades[CONSTRAINED] + trades[UNCAPPED]) != prior_trades:
        raise ArithmeticError("Original Fabian fills differ from TSP-001")
    for key in (*STATIC, CONSTRAINED, UNCAPPED):
        result = results[key]
        if diagnostics(result.balances, prices) | _counts(trades[key]) != expected["strategy_metrics"][key]:
            raise ArithmeticError(f"Original benchmark metrics differ from TSP-001 for {key}")
        equity = [(mark.date.isoformat(), f"{mark.value:.8f}", f"{dd:.10f}")
                  for mark, dd in zip(result.balances, drawdowns(result.balances))]
        earlier = [(row["date"], row[f"{key}_value"], row[f"{key}_drawdown"]) for row in prior_equity]
        if equity != earlier:
            raise ArithmeticError(f"Original equity marks differ from TSP-001 for {key}")


def _events(results, prices, days, trades, trips):
    metrics, actions = [], []
    for event, start_iso, end_iso in EVENTS:
        start, end = date.fromisoformat(start_iso), date.fromisoformat(end_iso)
        lo, hi = bisect_left(days, start), bisect_right(days, end)

        def in_window(value):
            return value is not None and start <= value <= end

        for key, result in results.items():
            rows = [r for r in trades[key] if any(
                in_window(r[field]) for field in ("signal_session", "request_date_et", "posting_date")
            )]
            actions.extend({"event": event, **row} for row in rows)
            fills = [r for r in rows if in_window(r["posting_date"])]
            request_rows = [r for r in rows if in_window(r["request_date_et"])]
            event_trips = [row for row in trips[key] if in_window(row["exit_post_date"])]
            metrics.append({
                "event": event,
                "strategy": key,
                **diagnostics(result.balances[lo:hi], prices),
                "requests_in_window": len(request_rows),
                "rejected_requests_in_window": sum(r["status"] == "rejected_monthly_limit" for r in request_rows),
                "fills_in_window": len(fills),
                "exits_in_window": sum(r["signal_direction"] == "exit" for r in fills),
                "reentries_in_window": sum(r["signal_direction"] == "reentry" for r in fills),
                **trip_totals(event_trips),
            })
    return metrics, actions


def _decision(strategies, starts, events, interval):
    a, b = strategies[CONSTRAINED], strategies[EXPERIMENTAL]

    def paired_wins(rows, group, metric):
        orig = {r[group]: r[metric] for r in rows if r["strategy"] == CONSTRAINED}
        alt = {r[group]: r[metric] for r in rows if r["strategy"] == EXPERIMENTAL}
        return sum(alt[key] > value for key, value in orig.items()), len(orig)

    annual = [r for r in starts if r["first_close"] != START.isoformat()]
    annual_wins, annual_n = paired_wins(annual, "first_close", "terminal_value")
    event_wins, event_n = paired_wins(events, "event", "total_return")
    wealth_gain = b["terminal_value"] > a["terminal_value"]
    drawdown_difference = b["max_drawdown"] - a["max_drawdown"]
    if (wealth_gain and annual_wins > annual_n / 2 and event_wins >= event_n / 2
            and interval["percentile_2_5"] > 0 and drawdown_difference >= -0.05):
        decision = "retain_as_candidate"
    elif not wealth_gain and annual_wins < annual_n / 2 and drawdown_difference < 0.05:
        decision = "reject"
    else:
        decision = "inconclusive"
    return {
        "classification": decision,
        "annual_start_wins": annual_wins, "annual_starts": annual_n,
        "event_window_wins": event_wins, "event_windows": event_n,
    }


def _charts(path, days, results):
    from matplotlib import use
    use("Agg")
    from matplotlib import dates as mdates, pyplot as plt
    from matplotlib.ticker import FuncFormatter, PercentFormatter

    chart_strategies = [
        ("always_c", "100% C", "#273345", "-"),
        (MATCHED, "Exposure-matched quarterly", "#966819", ":"),
        (CONSTRAINED, "Original, constrained", "#086c8a", "-"),
        (UNCAPPED, "Original, uncapped", "#086c8a", "--"),
        (EXPERIMENTAL, "Two-week exit, constrained", "#b74632", "-"),
        (EXPERIMENTAL_UNCAPPED, "Two-week exit, uncapped", "#b74632", "--"),
    ]
    figure, axes = plt.subplots(2, 1, sharex=True, figsize=(11.5, 7), layout="constrained")
    figure.suptitle("TSP-002  |  Fabian exit confirmation", x=0.07, ha="left",
                    fontsize=16, fontweight="bold")
    for key, label, color, style in chart_strategies:
        marks = results[key].balances
        axes[0].plot(days, [float(mark.value) for mark in marks],
                     color=color, ls=style, lw=1.3, label=label)
        axes[1].plot(days, drawdowns(marks), color=color, ls=style, lw=1.15)
    axes[0].set_yscale("log")
    axes[0].set_yticks([50000, 100000, 200000, 400000, 800000])
    axes[0].yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"${value:,.0f}"))
    axes[0].set_ylabel("Portfolio value (log scale)")
    axes[0].legend(loc="upper left", ncol=2, fontsize=8.5, frameon=False)
    axes[1].set_ylabel("Drawdown from peak")
    axes[1].yaxis.set_major_formatter(PercentFormatter(1))
    axes[1].xaxis.set_major_locator(mdates.YearLocator(2))
    axes[1].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    axes[1].set_xlabel("2008-05-01 to 2026-12-03  •  Provisional retrospective research")
    for axis in axes:
        axis.grid(axis="y", color="#dce2e8", linewidth=0.6)
        axis.set_axisbelow(True)
        axis.spines[["top", "right"]].set_visible(False)
        axis.margins(x=0)
    figure.savefig(path, dpi=170)
    plt.close(figure)


def run(cg_raw: bytes, spx_raw: bytes, output: Path) -> dict:
    if output.exists():
        raise ValueError(f"Output directory already exists: {output}")
    if sha256(cg_raw).hexdigest() != MIRROR_SHA256:
        raise ValueError("TSP inputs must match the TSP-001 snapshot")
    prices = parse_prices(cg_raw).prices
    spx = spx_closes(spx_raw)
    market = exchange_sessions(WARMUP, END)
    if {day for day in market if day <= END} != {day for day in spx if WARMUP <= day <= END}:
        raise ValueError("Unreconciled SPX observations")
    calendar = fund_calendar(market, prices, START, END)
    days = calendar.valuations
    as_of = datetime.combine(END, time.max, EASTERN)
    weeks = {n: weekly_targets(market, spx, as_of, exit_confirmations=n) for n in (1, 2)}
    rules = {
        CONSTRAINED: (1, True), UNCAPPED: (1, False),
        EXPERIMENTAL: (2, True), EXPERIMENTAL_UNCAPPED: (2, False),
    }
    targets = dict(STATIC)
    results = {key: backtest(prices, days, initial_value=INITIAL, initial_c_percent=value)
               for key, value in targets.items()}
    trades = {key: [] for key in STATIC}
    for key, (n, limited) in rules.items():
        targets[key] = next(row.target for row in reversed(weeks[n]) if row.calculated_at <= market[START])
        replay = replay_fabian(weeks[n], prices, days, calendar.processing, market, BLACKOUT,
                               initial_value=INITIAL, enforce_monthly_limit=limited)
        results[key] = replay.result
        trades[key] = _transaction_rows(key, replay.result, replay.request_kinds, days, market, prices)
    _baseline_check(results, trades, prices, weeks[1])
    matched_exposure = diagnostics(results[EXPERIMENTAL].balances, prices)["average_c_exposure"]
    target = int((Decimal(str(matched_exposure)) * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    targets[MATCHED] = target
    requests = [Reallocation(target, when, when, when) for when in _matched_requests(calendar.processing)]
    results[MATCHED] = backtest(prices, days, requests, initial_value=INITIAL, initial_c_percent=target,
                                processing_sessions=calendar.processing, unavailable_request_dates=BLACKOUT)
    trades[MATCHED] = _matched_ledger(results[MATCHED], trades[CONSTRAINED][0].keys())

    trips = {key: defensive_trips(key, result, prices) if key in rules else []
             for key, result in results.items()}
    strategies = {}
    for key, result in results.items():
        verify_terminal_value(result, prices, targets[key])
        if key == MATCHED:
            # A calendar-driven rebalance has no market signal or signal delay.
            counts = _counts([{**row, "signal_to_post_valuation_sessions": 0,
                               "signal_to_post_calendar_days": 0} for row in trades[key]])
            for field in counts.keys() & {
                "median_signal_to_post_calendar_days", "median_signal_to_post_valuation_sessions",
                "max_signal_to_post_calendar_days", "max_signal_to_post_valuation_sessions",
            }:
                counts[field] = None
        else:
            counts = _counts(trades[key])
        strategies[key] = {**diagnostics(result.balances, prices), **counts, **trip_totals(trips[key])}

    event_rows, event_actions = _events(results, prices, days, trades, trips)
    starts = start_sensitivity(results, days, prices)
    interval = paired_bootstrap(results[CONSTRAINED], results[EXPERIMENTAL])
    attribution_rows, attributions, differences = [], {}, {}
    for label, original, experimental in (
        ("constrained", CONSTRAINED, EXPERIMENTAL), ("uncapped", UNCAPPED, EXPERIMENTAL_UNCAPPED)
    ):
        rows, attribution = exit_attribution(label, weeks[1], weeks[2], results[original],
                                             results[experimental], days)
        attribution_rows.extend(rows)
        attributions[label] = attribution
        differences[label] = {
            k: strategies[experimental][k] - strategies[original][k] for k in (
                "terminal_value", "cagr", "max_drawdown", "longest_drawdown_calendar_days",
                "average_c_exposure", "executed", "rejected", "whipsaws", "whipsaw_cost",
            )
        }
    manifest = {
        "experiment": "TSP-002", "status": "provisional_retrospective",
        "protocol_commit": PROTOCOL, "baseline_commit": BASELINE,
        "start": START.isoformat(), "end": END.isoformat(), "initial_value": str(INITIAL),
        "valuation_sessions": len(days), "processing_sessions": len(calendar.processing),
        "cg_sha256": MIRROR_SHA256, "spx_sha256": SPX_SHA256,
        "market_calendar": f"XNYS exchange-calendars {CALENDAR_VERSION}",
        "market_calendar_sha256": sha256(
            "".join(f"{day},{close.isoformat()}\n" for day, close in market.items()).encode()
        ).hexdigest(),
        "matched_target_c_percent": target,
        "matched_realized_minus_experimental_exposure": strategies[MATCHED]["average_c_exposure"] - matched_exposure,
        "initial_c_percent": targets,
        "strategy_metrics": strategies, "experimental_minus_original": differences,
        "paired_bootstrap": interval, "original_exit_attribution": attributions,
        "decision": _decision(strategies, starts, event_rows, interval),
        "prospective": {"first_close_on_or_after": "2027-01-01", "last_close_on_or_before": "2029-12-31",
                        "weekly_sma_length": 39, "original_exit": 1, "experimental_exit": 2, "reentry": 1},
    }

    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent, prefix=".tsp002-") as scratch:
        bundle = Path(scratch) / "benchmark"
        bundle.mkdir()
        signals = [{"exit_confirmations": n, **row, "below_streak": week.below_streak}
                   for n, series in weeks.items() for row, week in zip(_signal_rows(series), series)]
        for filename, rows in {
            "signals.csv": signals,
            "transactions.csv": [row for group in trades.values() for row in group],
            "whipsaw_round_trips.csv": [row for group in trips.values() for row in group],
            "exit_attribution.csv": attribution_rows,
            "start_date_sensitivity.csv": starts,
            "event_metrics.csv": event_rows,
            "event_actions.csv": event_actions,
        }.items():
            _write_csv(bundle / filename, rows)
        curves = {key: drawdowns(result.balances) for key, result in results.items()}
        equity = [{"date": day} | {
            field: value for key, result in results.items() for field, value in (
                (f"{key}_value", f"{result.balances[i].value:.8f}"),
                (f"{key}_drawdown", f"{curves[key][i]:.10f}"),
            )
        } for i, day in enumerate(days)]
        with (bundle / "daily_equity.csv.gz").open("wb") as raw:
            with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as archive:
                with io.TextIOWrapper(archive, encoding="utf-8", newline="") as stream:
                    _csv(stream, equity)
        _charts(bundle / "equity_and_drawdown.png", days, results)
        (bundle / "performance.json").write_text(
            json.dumps(manifest, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8",
        )
        bundle.rename(output)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path, help="New benchmark output directory")
    parser.add_argument("--cg-source", type=Path, help="Local copy of the exact pinned TSP source CSV")
    parser.add_argument("--spx", type=Path, default=Path("spx-long-ohlc.js"))
    args = parser.parse_args()
    try:
        report = run(args.cg_source.read_bytes() if args.cg_source else download(MIRROR_CSV),
                     args.spx.read_bytes(), args.output)
    except (ImportError, OSError, ArithmeticError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    print(f"TSP-002 complete: {report['valuation_sessions']} closes, "
          f"{report['decision']['classification']}, {args.output}")


if __name__ == "__main__":
    main()
