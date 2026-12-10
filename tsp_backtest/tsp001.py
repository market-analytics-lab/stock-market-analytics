"""Run the preregistered TSP-001 historical performance comparison."""

import argparse
from bisect import bisect_left, bisect_right
from collections import Counter
import csv
from datetime import date, datetime, time
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from .data import MIRROR_CSV, MIRROR_SHA256, download, parse_prices
from .engine import EASTERN, Backtest, backtest
from .fabian import FabianWeek, replay_fabian, weekly_targets
from .historical import (
    BLACKOUT, CALENDAR_VERSION, END, INITIAL, OMITTED_VALUATIONS, SPX_SHA256, START, WARMUP,
    exchange_sessions, fund_calendar, spx_closes,
)
from .metrics import annual_returns, diagnostics, drawdowns, verify_terminal_value

PREREGISTRATION = "0c2d672751754a4db912b6fb6e6e5998529bef11"
STATIC = {"always_c": 100, "always_g": 0, "static_80_20": 80, "static_60_40": 60}
CONSTRAINED = "fabian_constrained"
UNCAPPED = "fabian_uncapped"
EVENTS = (
    ("2008 financial crisis and early recovery", "2008-05-01", "2009-12-31"),
    ("2011 selloff and recovery", "2011-01-01", "2011-12-31"),
    ("2015–2016 corrections", "2015-01-01", "2016-12-31"),
    ("Late 2018 selloff and recovery", "2018-09-28", "2019-06-28"),
    ("2020 pandemic selloff and recovery", "2020-01-01", "2020-12-31"),
    ("2022 bear market and 2023 recovery", "2022-01-01", "2023-12-29"),
)
LABELS = {
    "always_c": "100% C", "always_g": "100% G", "static_80_20": "Static 80/20",
    "static_60_40": "Static 60/40", CONSTRAINED: "Fabian with cap",
    UNCAPPED: "Fabian without cap",
}


def _csv(stream, rows: list[dict]) -> None:
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


def _write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        _csv(stream, rows)


def _transaction_rows(strategy, result, request_kinds, days, market, prices):
    fills = [p.posting_date for p in result.postings if p.posting_date]
    next_fill = dict(zip(fills, fills[1:] + [days[-1]]))
    rows = []
    for posting in result.postings:
        request = posting.request
        source = request.close_session
        filled = posting.posting_date
        attempt_date = request.requested_at.astimezone(EASTERN).date()
        signal_mark_index = bisect_right(days, source) - 1
        paired = days[signal_mark_index] if signal_mark_index >= 0 else None
        next_day = next_fill.get(filled)
        rows.append({
            "strategy": strategy,
            "signal_session": source,
            "target_c_percent": request.target_c_percent,
            "signal_direction": "reentry" if request.target_c_percent else "exit",
            "observed_at": request.observed_at.isoformat(),
            "calculated_at": request.calculated_at.isoformat(),
            "request_kind": request_kinds[request.requested_at],
            "requested_at": request.requested_at.astimezone(EASTERN).isoformat(),
            "request_date_et": attempt_date,
            "scheduled_date": posting.scheduled_date,
            "posting_date": filled,
            "status": posting.status,
            "unrestricted_used": posting.unrestricted_used,
            "signal_to_post_calendar_days": (filled - source).days if filled else None,
            "signal_to_post_valuation_sessions": (
                bisect_right(days, filled) - bisect_right(days, source) if filled else None
            ),
            "signal_available_to_close_hours": (
                (market[filled] - request.observed_at).total_seconds() / 3600 if filled else None
            ),
            "signal_paired_tsp_mark": paired,
            "c_return_signal_mark_to_fill": (
                float(prices[filled].c / prices[paired].c - 1) if filled and paired else None
            ),
            "next_fill_or_end": next_day,
            "c_return_fill_to_next_fill_or_end": (
                float(prices[next_day].c / prices[filled].c - 1) if next_day else None
            ),
            "g_return_fill_to_next_fill_or_end": (
                float(prices[next_day].g / prices[filled].g - 1) if next_day else None
            ),
        })
    return rows


def _counts(actions: list[dict]) -> dict:
    states = Counter(row["status"] for row in actions)
    fills = [row for row in actions if row["posting_date"]]
    delays = [row["signal_to_post_valuation_sessions"] for row in fills]
    elapsed = [row["signal_to_post_calendar_days"] for row in fills]
    return {
        "exits": sum(row["signal_direction"] == "exit" for row in fills),
        "reentries": sum(row["signal_direction"] == "reentry" for row in fills),
        "attempts": len(actions),
        "submitted": len(actions) - states["blocked_unavailable"],
        "executed": len(fills),
        "rejected": states["rejected_monthly_limit"],
        "blocked_unavailable": states["blocked_unavailable"],
        "superseded": states["superseded"],
        "no_change": states["no_change"],
        "outside_window": states["outside_window"],
        "monthly_reset_retries": sum(row["request_kind"] == "monthly_reset_retry" for row in actions),
        "blackout_retries": sum(row["request_kind"] == "blackout_retry" for row in actions),
        "g_only_executed": states["g_only"],
        "median_signal_to_post_valuation_sessions": median(delays) if delays else None,
        "max_signal_to_post_valuation_sessions": max(delays, default=None),
        "median_signal_to_post_calendar_days": median(elapsed) if elapsed else None,
        "max_signal_to_post_calendar_days": max(elapsed, default=None),
    }


def _event_rows(results, prices, days, actions):
    episodes, event_actions = [], []
    for event, start_iso, end_iso in EVENTS:
        start, end = date.fromisoformat(start_iso), date.fromisoformat(end_iso)
        lo, hi = bisect_left(days, start), bisect_right(days, end)
        for key, result in results.items():
            strategy_actions = [
                row for row in actions[key] if start <= row["request_date_et"] <= end
                or (row["posting_date"] and start <= row["posting_date"] <= end)
                or start <= row["signal_session"] <= end
            ]
            event_actions.extend({"event": event, **row} for row in strategy_actions)
            fills = [row for row in strategy_actions
                     if row["posting_date"] and start <= row["posting_date"] <= end]
            marks = result.balances[lo:hi]
            performance = diagnostics(marks, prices)
            episodes.append({
                "event": event,
                "strategy": key,
                "starting_c_percent": float(marks[0].c_shares * prices[marks[0].date].c
                                            / marks[0].value * 100),
                **performance,
                "signal_count": len({row["signal_session"] for row in strategy_actions
                                     if start <= row["signal_session"] <= end}),
                "requests_in_window": sum(start <= row["request_date_et"] <= end
                                          for row in strategy_actions),
                "exits_posted_in_window": sum(row["signal_direction"] == "exit" for row in fills),
                "reentries_posted_in_window": sum(row["signal_direction"] == "reentry" for row in fills),
            })
    return episodes, event_actions


def _signal_rows(weeks: tuple[FabianWeek, ...]):
    return [{
        "close_session": row.close_session,
        "market_close_et": row.close_at.astimezone(EASTERN).isoformat(),
        "observed_at_et": row.observed_at.astimezone(EASTERN).isoformat(),
        "calculated_at_et": row.calculated_at.astimezone(EASTERN).isoformat(),
        "spx_close": row.close,
        "sma_39": row.sma,
        "target_c_percent": row.target,
        "regime_changed": row.changed,
        "warmup": row.close_session < START,
    } for row in weeks]


def _charts(path: Path, days, results: dict[str, Backtest]) -> None:
    from matplotlib import use
    use("Agg")
    from matplotlib import dates as mdates, pyplot as plt
    from matplotlib.ticker import FuncFormatter, PercentFormatter

    palette = ("#202639", "#77879a", "#5a66a8", "#996821", "#006c62", "#c34b35")
    figure, axes = plt.subplots(2, 1, sharex=True, figsize=(11, 7), layout="constrained")
    figure.suptitle("TSP-001  |  Fabian 39-week benchmark", x=0.07, ha="left",
                    fontsize=16, fontweight="bold")
    for (key, result), color in zip(results.items(), palette):
        line = "--" if key == UNCAPPED else "-"
        axes[0].plot(days, [float(mark.value) for mark in result.balances],
                     label=LABELS[key], color=color, lw=1.25, ls=line)
        axes[1].plot(days, drawdowns(result.balances), color=color, lw=1.05, ls=line)
    axes[0].set_yscale("log")
    axes[0].set_ylabel("Portfolio value (USD, log scale)")
    axes[0].set_yticks([50000, 100000, 200000, 400000, 800000])
    axes[0].yaxis.set_major_formatter(FuncFormatter(lambda x, _: f"${x:,.0f}"))
    axes[0].legend(loc="upper left", ncol=2, fontsize=9, frameon=False)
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


def run(raw_cg: bytes, raw_spx: bytes, output: Path) -> dict:
    if output.exists():
        raise ValueError(f"Output directory already exists: {output}")
    if sha256(raw_cg).hexdigest() != MIRROR_SHA256:
        raise ValueError("TSP inputs must match the preregistered mirror SHA-256")
    prices = parse_prices(raw_cg).prices
    spx = spx_closes(raw_spx)
    market = exchange_sessions(WARMUP, END)
    market_dates = {day for day in market if day <= END}
    observed_spx = {day for day in spx if WARMUP <= day <= END}
    if market_dates != observed_spx:
        raise ValueError("Unreconciled SPX observations in the warm-up or evaluation calendar")
    calendar = fund_calendar(market, prices, START, END)
    days = calendar.valuations
    weeks = weekly_targets(market, spx, datetime.combine(END, time.max, EASTERN))
    initial_target = next(row.target for row in reversed(weeks) if row.calculated_at <= market[START])
    results = {key: backtest(prices, days, initial_value=INITIAL, initial_c_percent=target)
               for key, target in STATIC.items()}
    actions = {key: [] for key in results}
    for key, limited in ((CONSTRAINED, True), (UNCAPPED, False)):
        replay = replay_fabian(weeks, prices, days, calendar.processing, market, BLACKOUT,
                               initial_value=INITIAL, enforce_monthly_limit=limited)
        results[key] = replay.result
        actions[key] = _transaction_rows(key, replay.result, replay.request_kinds, days, market, prices)
    summary = {}
    for key, result in results.items():
        verify_terminal_value(result, prices, STATIC.get(key, initial_target))
        summary[key] = {**diagnostics(result.balances, prices), **_counts(actions[key])}
    capped, uncapped = summary[CONSTRAINED], summary[UNCAPPED]
    fills = {
        key: {(row["signal_session"], row["posting_date"]) for row in actions[key] if row["posting_date"]}
        for key in (CONSTRAINED, UNCAPPED)
    }
    market_calendar_sha256 = sha256(
        "".join(f"{day},{close.isoformat()}\n" for day, close in market.items()).encode()
    ).hexdigest()
    manifest = {
        "experiment": "TSP-001",
        "status": "provisional_retrospective",
        "protocol_commit": PREREGISTRATION,
        "start": START.isoformat(), "end": END.isoformat(), "initial_value": str(INITIAL),
        "fabian_initial_c_percent": initial_target,
        "cg_source": MIRROR_CSV,
        "cg_source_sha256": MIRROR_SHA256, "spx_sha256": SPX_SHA256,
        "market_calendar": f"XNYS exchange-calendars {CALENDAR_VERSION}",
        "market_calendar_sha256": market_calendar_sha256,
        "valuation_sessions": len(days),
        "processing_sessions": len(calendar.processing),
        "october_federal_holidays": [str(day) for day in calendar.october_federal_holidays],
        "veterans_holidays": [str(day) for day in calendar.veterans_holidays],
        "transition_missing_valuations": list(map(str, sorted(OMITTED_VALUATIONS))),
        "transition_unavailable_request_dates": list(map(str, sorted(BLACKOUT))),
        "strategy_metrics": summary,
        "monthly_cap_effect_constrained_minus_uncapped": {
            field: capped[field] - uncapped[field] for field in (
                "terminal_value", "cagr", "max_drawdown", "average_c_exposure", "executed",
            )
        } | {
            "relative_terminal_value": capped["terminal_value"] / uncapped["terminal_value"] - 1,
            "uncapped_fills_not_matched_in_constrained": len(fills[UNCAPPED] - fills[CONSTRAINED]),
            "constrained_fills_not_matched_in_uncapped": len(fills[CONSTRAINED] - fills[UNCAPPED]),
        },
    }
    episodes, event_actions = _event_rows(results, prices, days, actions)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent, prefix=".tsp001-") as scratch:
        bundle = Path(scratch) / "benchmark"
        bundle.mkdir()
        _write_csv(bundle / "signals.csv", _signal_rows(weeks))
        _write_csv(bundle / "transactions.csv", [row for group in actions.values() for row in group])
        _write_csv(bundle / "event_metrics.csv", episodes)
        _write_csv(bundle / "event_actions.csv", event_actions)
        _write_csv(bundle / "calendar_year_returns.csv", [
            {"strategy": key, **row} for key, result in results.items()
            for row in annual_returns(result.balances)
        ])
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
    parser.add_argument("--output", type=Path, required=True, help="New directory for the results")
    parser.add_argument("--cg-source", type=Path, help="Optional local copy of the exact pinned raw CSV")
    parser.add_argument("--spx", type=Path, default=Path("spx-long-ohlc.js"))
    args = parser.parse_args()
    try:
        manifest = run(args.cg_source.read_bytes() if args.cg_source else download(MIRROR_CSV),
                       args.spx.read_bytes(), args.output)
    except (ImportError, OSError, ArithmeticError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    print(f"TSP-001 complete: {manifest['valuation_sessions']} closes, provisional results in {args.output}")


if __name__ == "__main__":
    main()
