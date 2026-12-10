"""Run the frozen TSP-003 daily Fabian reentry comparison."""

import argparse
from dataclasses import asdict
from datetime import datetime, time
from decimal import Decimal, ROUND_HALF_UP
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from .daily_fabian import daily_reentry_targets
from .data import MIRROR_CSV, MIRROR_SHA256, download, parse_prices
from .engine import EASTERN, Reallocation, backtest
from .fabian import replay_fabian, weekly_targets
from .historical import (
    BLACKOUT, CALENDAR_VERSION, END, INITIAL, SPX_SHA256, START, WARMUP,
    exchange_sessions, fund_calendar, spx_closes,
)
from .metrics import annual_returns, diagnostics, drawdowns, verify_terminal_value
from .tsp001 import CONSTRAINED, STATIC, UNCAPPED, _counts, _csv, _transaction_rows, _write_csv
from .tsp002 import (
    EXPERIMENTAL as CONFIRM2, EXPERIMENTAL_UNCAPPED as CONFIRM2_UNCAPPED, MATCHED,
    _baseline_check, _events, _matched_ledger, _matched_requests,
)
from .tsp002_analysis import defensive_trips, paired_bootstrap, start_sensitivity, trip_totals
from .tsp003_analysis import exposure_attribution, reentry_attribution, reentry_totals

PROTOCOL = "3a5c0e5b9b8aeb24da5803833e836bcc7f517d48"
BASELINE = "ab5823b1ce9361938943f7f8aa91148728d75abd"
DAILY = "fabian_daily_constrained"
DAILY_UNCAPPED = "fabian_daily_uncapped"
TSP002_METRICS = Path(__file__).resolve().parents[1] / "docs" / "research" / "tsp-002" / "performance.json"
PAIRS = (("constrained", CONSTRAINED, DAILY), ("uncapped", UNCAPPED, DAILY_UNCAPPED))


def _decision(strategies, starts, events, uncertainty, attribution):
    old, new = strategies[CONSTRAINED], strategies[DAILY]

    def improvements(rows, group, metric):
        a = {row[group]: row[metric] for row in rows if row["strategy"] == CONSTRAINED}
        b = {row[group]: row[metric] for row in rows if row["strategy"] == DAILY}
        return sum(b[key] > value for key, value in a.items()), len(a)

    annual = [row for row in starts if row["first_close"] != START.isoformat()]
    annual_wins, annual_n = improvements(annual, "first_close", "terminal_value")
    event_wins, event_n = improvements(events, "event", "total_return")
    gained_wealth = new["terminal_value"] > old["terminal_value"]
    drawdown_change = new["max_drawdown"] - old["max_drawdown"]
    criteria = {
        "terminal_wealth_improved": gained_wealth,
        "majority_annual_starts_improved": annual_wins > annual_n / 2,
        "three_event_windows_improved": event_wins >= 3,
        "drawdown_worsened_by_at_most_five_points": drawdown_change >= -0.05,
        "bootstrap_interval_wholly_positive": uncertainty["percentile_2_5"] > 0,
        "positive_after_largest_event_contribution_removed": (
            attribution["log_difference_after_excluding_best_positive_event"] > 0
        ),
        "positive_after_largest_exposure_run_removed": (
            attribution["log_difference_after_excluding_best_positive_run"] > 0
        ),
    }
    if all(criteria.values()):
        classification = "retain_as_candidate"
    elif not gained_wealth and annual_wins < annual_n / 2 and drawdown_change < 0.05:
        classification = "reject"
    else:
        classification = "inconclusive"
    return {
        "classification": classification,
        "annual_start_wins": annual_wins,
        "annual_starts": annual_n,
        "event_window_wins": event_wins,
        "event_windows": event_n,
        "retention_criteria": criteria,
    }


def _charts(path, dates, results, *, selected=None, title="TSP-003  |  Earlier Fabian reentry"):
    from matplotlib import use
    use("Agg")
    from matplotlib import dates as mdates, pyplot as plt
    from matplotlib.ticker import FuncFormatter, PercentFormatter

    selected = selected or (
        ("always_c", "100% C", "#263444", "-"),
        (MATCHED, "Exposure-matched quarterly", "#886817", ":"),
        (CONFIRM2, "Two-week exit, constrained", "#945347", ":"),
        (CONSTRAINED, "Original, constrained", "#086b8a", "-"),
        (UNCAPPED, "Original, uncapped", "#086b8a", "--"),
        (DAILY, "Daily reentry, constrained", "#6d4a9b", "-"),
        (DAILY_UNCAPPED, "Daily reentry, uncapped", "#6d4a9b", "--"),
    )
    figure, axes = plt.subplots(2, 1, sharex=True, figsize=(11.5, 7), layout="constrained")
    figure.suptitle(title, x=0.07, ha="left",
                    fontsize=16, fontweight="bold")
    for key, label, color, line in selected:
        marks = results[key].balances
        axes[0].plot(dates, [float(mark.value) for mark in marks], label=label,
                     color=color, ls=line, lw=1.25)
        axes[1].plot(dates, drawdowns(marks), color=color, ls=line, lw=1.05)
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


def _signals(daily):
    rows = []
    for signal in daily:
        row = asdict(signal)
        for field in ("close_at", "observed_at", "calculated_at"):
            row[field] = row[field].astimezone(EASTERN).isoformat()
        rows.append({**row, "warmup": signal.close_session < START})
    return rows


def _verify_and_summarize(results, trades, prices, targets, observed):
    previous = json.loads(TSP002_METRICS.read_text())["strategy_metrics"]
    trips, performance = {}, {}
    for key, result in results.items():
        verify_terminal_value(result, prices, targets[key])
        trips[key] = defensive_trips(key, result, prices) if key in observed else []
        if key == MATCHED:
            # Scheduled rebalancing has an execution clock, but no signal lag.
            counted = [{**row, "signal_to_post_calendar_days": 0,
                        "signal_to_post_valuation_sessions": 0} for row in trades[key]]
            counts = _counts(counted)
            for field in counts:
                if "_signal_to_post_" in field:
                    counts[field] = None
        else:
            counts = _counts(trades[key])
        performance[key] = {**diagnostics(result.balances, prices), **counts, **trip_totals(trips[key])}
        if key in (CONFIRM2, CONFIRM2_UNCAPPED) and performance[key] != previous[key]:
            raise ArithmeticError(f"TSP-002 results differ for {key}")
    return performance, trips


def _write_bundle(output, manifest, dated, results, rows, *, chart=_charts):
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent, prefix=".tsp003-") as scratch:
        bundle = Path(scratch) / "benchmark"
        bundle.mkdir()
        for filename, data in rows.items():
            _write_csv(bundle / filename, data)
        curves = {key: drawdowns(result.balances) for key, result in results.items()}
        equity = [{"date": day} | {
            field: value for key, result in results.items() for field, value in (
                (f"{key}_value", f"{result.balances[i].value:.8f}"),
                (f"{key}_drawdown", f"{curves[key][i]:.10f}"),
            )
        } for i, day in enumerate(dated)]
        with (bundle / "daily_equity.csv.gz").open("wb") as raw:
            with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as compressed:
                with io.TextIOWrapper(compressed, encoding="utf-8", newline="") as stream:
                    _csv(stream, equity)
        chart(bundle / "equity_and_drawdown.png", dated, results)
        (bundle / "performance.json").write_text(
            json.dumps(manifest, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8",
        )
        bundle.rename(output)


def run(cg_raw: bytes, spx_raw: bytes, output: Path) -> dict:
    if output.exists():
        raise ValueError(f"Output directory already exists: {output}")
    if sha256(cg_raw).hexdigest() != MIRROR_SHA256:
        raise ValueError("C/G source bytes must match the TSP-001 snapshot")
    prices = parse_prices(cg_raw).prices
    spx = spx_closes(spx_raw)
    market = exchange_sessions(WARMUP, END)
    if {day for day in market if day <= END} != {day for day in spx if WARMUP <= day <= END}:
        raise ValueError("Unreconciled SPX observations")
    calendar = fund_calendar(market, prices, START, END)
    dates = calendar.valuations
    as_of = datetime.combine(END, time.max, EASTERN)
    weekly = weekly_targets(market, spx, as_of)
    two_week = weekly_targets(market, spx, as_of, exit_confirmations=2)
    daily = daily_reentry_targets(market, spx, as_of)
    rules = {
        CONSTRAINED: (weekly, True), UNCAPPED: (weekly, False),
        CONFIRM2: (two_week, True), CONFIRM2_UNCAPPED: (two_week, False),
        DAILY: (daily, True), DAILY_UNCAPPED: (daily, False),
    }
    targets = dict(STATIC)
    results = {key: backtest(prices, dates, initial_value=INITIAL, initial_c_percent=value)
               for key, value in targets.items()}
    trades = {key: [] for key in STATIC}
    for key, (rows, limited) in rules.items():
        targets[key] = next(row.target for row in reversed(rows) if row.calculated_at <= market[START])
        replay = replay_fabian(rows, prices, dates, calendar.processing, market, BLACKOUT,
                              initial_value=INITIAL, enforce_monthly_limit=limited)
        results[key] = replay.result
        trades[key] = _transaction_rows(key, replay.result, replay.request_kinds, dates, market, prices)
    _baseline_check(results, trades, prices, weekly)
    matched_exposure = diagnostics(results[DAILY].balances, prices)["average_c_exposure"]
    target = int((Decimal(str(matched_exposure)) * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    targets[MATCHED] = target
    requests = [Reallocation(target, when, when, when)
                for when in _matched_requests(calendar.processing)]
    results[MATCHED] = backtest(prices, dates, requests, initial_value=INITIAL, initial_c_percent=target,
                                processing_sessions=calendar.processing, unavailable_request_dates=BLACKOUT)
    trades[MATCHED] = _matched_ledger(results[MATCHED], trades[CONSTRAINED][0].keys())
    daily_action = {row.close_session: row.action for row in daily}
    for key, orders in trades.items():
        for row in orders:
            if key in (DAILY, DAILY_UNCAPPED):
                row["signal_rule"] = daily_action[row["signal_session"]]
            elif key == MATCHED:
                row["signal_rule"] = "calendar_rebalance"
            else:
                row["signal_rule"] = f"weekly_{row['signal_direction']}"

    metrics, trips = _verify_and_summarize(results, trades, prices, targets, rules)
    events, event_actions = _events(results, prices, dates, trades, trips)
    starts = start_sensitivity(results, dates, prices)
    uncertainty = paired_bootstrap(results[CONSTRAINED], results[DAILY])
    entries, runs, contributions = [], [], []
    reentries, effects, attribution = {}, {}, {}
    fields = (
        "terminal_value", "cagr", "max_drawdown", "longest_drawdown_calendar_days", "average_c_exposure",
        "executed", "rejected", "whipsaws", "whipsaw_cost", "gross_defensive_losses_avoided",
        "gross_defensive_gains_missed",
    )
    for name, old, new in PAIRS:
        attributed_entries = reentry_attribution(name, weekly, daily, results[old], results[new], dates, market)
        entries.extend(attributed_entries)
        reentries[name] = reentry_totals(attributed_entries)
        segments, sections, concentration = exposure_attribution(name, results[old], results[new], dates)
        runs.extend(segments)
        contributions.extend(sections)
        attribution[name] = concentration
        effects[name] = {field: metrics[new][field] - metrics[old][field] for field in fields}
        effects[name]["relative_terminal_wealth"] = metrics[new]["terminal_value"] / metrics[old]["terminal_value"] - 1
    manifest = {
        "experiment": "TSP-003", "status": "provisional_retrospective",
        "protocol_commit": PROTOCOL, "baseline_commit": BASELINE,
        "start": START.isoformat(), "end": END.isoformat(), "initial_value": str(INITIAL),
        "valuation_sessions": len(dates), "processing_sessions": len(calendar.processing),
        "cg_sha256": MIRROR_SHA256, "spx_sha256": SPX_SHA256,
        "market_calendar": f"XNYS exchange-calendars {CALENDAR_VERSION}",
        "market_calendar_sha256": sha256(
            "".join(f"{day},{close.isoformat()}\n" for day, close in market.items()).encode()
        ).hexdigest(),
        "initial_c_percent": targets,
        "matched_target_c_percent": target,
        "matched_realized_minus_experimental_exposure": metrics[MATCHED]["average_c_exposure"] - matched_exposure,
        "strategy_metrics": metrics, "experimental_minus_original": effects,
        "reentry_attribution": reentries, "wealth_attribution": attribution,
        "paired_bootstrap": uncertainty,
        "decision": _decision(metrics, starts, events, uncertainty, attribution["constrained"]),
        "prospective": {
            "first_close_on_or_after": "2027-01-01", "last_close_on_or_before": "2030-12-31",
            "weekly_sma_length": 39, "weekly_exit_confirmation": 1,
            "daily_entry": "fresh_cross_of_observation_time_weekly_sma_while_defensive",
            "weekly_priority": True, "weekly_reentry_fallback": True,
        },
    }
    _write_bundle(output, manifest, dates, results, {
        "signals.csv": _signals(daily),
        "transactions.csv": [row for orders in trades.values() for row in orders],
        "whipsaw_round_trips.csv": [row for series in trips.values() for row in series],
        "reentry_attribution.csv": entries, "exposure_attribution.csv": runs,
        "event_wealth_attribution.csv": contributions,
        "event_metrics.csv": events, "event_actions.csv": event_actions,
        "start_date_sensitivity.csv": starts,
        "calendar_year_returns.csv": [
            {"strategy": key, **row} for key, result in results.items()
            for row in annual_returns(result.balances)
        ],
    })
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New benchmark directory")
    parser.add_argument("--cg-source", type=Path, help="Exact pinned local C/G CSV")
    parser.add_argument("--spx", type=Path, default=Path("spx-long-ohlc.js"))
    args = parser.parse_args()
    try:
        report = run(args.cg_source.read_bytes() if args.cg_source else download(MIRROR_CSV),
                     args.spx.read_bytes(), args.output)
    except (ImportError, OSError, ArithmeticError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    print(f"TSP-003 complete: {report['valuation_sessions']} closes, "
          f"{report['decision']['classification']}, {args.output}")


if __name__ == "__main__":
    main()
