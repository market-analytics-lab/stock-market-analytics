"""Paired reentry, exposure and transfer-slot diagnostics for TSP-003."""

from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from datetime import date
from itertools import groupby
from math import expm1, isclose, log, log1p
from statistics import median

from .tsp001 import EVENTS


def _by_signal(result):
    postings = defaultdict(list)
    for posting in result.postings:
        postings[posting.request.close_session].append(posting)
    return postings


def _fill(attempts):
    return next((p for p in attempts if p.posting_date is not None), None)


def _next(dates, after):
    index = bisect_right(dates, after)
    return dates[index] if index < len(dates) else None


def _event(day):
    if day is None:
        return None
    return next((key for key, begin, end in EVENTS if begin <= day.isoformat() <= end), None)


def _relative(first, last, old, new):
    a = old[last].value / old[first].value
    b = new[last].value / new[first].value
    return float(a - 1), float(b - 1), float(b / a - 1)


def _row(pair, kind, source, original_source, original_post, experimental_post, attempts):
    return {
        "pair": pair,
        "row_kind": kind,
        "source_event": _event(source),
        "source_signal": source,
        "original_weekly_reentry_signal": original_source,
        "original_post": original_post,
        "experimental_post": experimental_post,
        "experimental_attempts": len(attempts),
        "monthly_blocks": sum(p.status == "rejected_monthly_limit" for p in attempts),
        "blackout_blocks": sum(p.status == "blocked_unavailable" for p in attempts),
        "superseded": sum(p.status == "superseded" for p in attempts),
        "disposition": None,
        "accelerated": False,
        "unsuccessful": False,
        "extra_weekly_exit_signal": None,
        "extra_weekly_exit_post": None,
        "lead_through": None,
        "lead_right_censored": False,
        "calendar_days_gained": None,
        "xnys_sessions_gained": None,
        "tsp_valuations_gained": None,
        "extra_exposure_through": None,
        "original_extra_window_return": None,
        "experimental_extra_window_return": None,
        "incremental_extra_window_return": None,
        "uses_unrestricted_slot": False,
        "later_same_month_cap_conflicts": None,
        "linked_early_signals": None,
    }


def reentry_attribution(pair, weeks, daily, baseline, experiment, dates, market):
    original = _by_signal(baseline)
    experimental = _by_signal(experiment)
    start, end = dates[0], dates[-1]
    old = {mark.date: mark for mark in baseline.balances}
    new = {mark.date: mark for mark in experiment.balances}
    weekly_reentries = [
        row.close_session for row in weeks if row.target == 100 and row.changed
        and start <= row.close_session <= end
    ]
    weekly_exits = [row.close_session for row in daily if row.action == "weekly_exit"]
    baseline_c = sorted(p.posting_date for p in baseline.postings
                        if p.posting_date and p.request.target_c_percent == 100)
    experimental_exits = sorted(p.posting_date for p in experiment.postings
                                if p.posting_date and p.request.target_c_percent == 0)
    later_blocks = sorted(p.scheduled_date for p in experiment.postings
                          if p.status == "rejected_monthly_limit" and p.unrestricted_used == 2)
    market_days = sorted(market)
    linked = defaultdict(list)
    rows = []
    for signal in daily:
        source = signal.close_session
        if signal.action != "daily_reentry" or not start <= source <= end:
            continue
        weekly = _next(weekly_reentries, source)
        original_fill = _fill(original.get(weekly, []))
        attempts = experimental.get(source, [])
        fill = _fill(attempts)
        filled = fill.posting_date if fill else None
        row = _row(pair, "daily_signal", source, weekly,
                   original_fill.posting_date if original_fill else None, filled, attempts)
        if fill is None:
            row["disposition"] = "blocked" if row["monthly_blocks"] or row["blackout_blocks"] else "unfilled"
        else:
            exit_signal = _next(weekly_exits, source)
            unsuccessful = (
                exit_signal is not None and filled <= exit_signal
                and (weekly is None or exit_signal < weekly)
            )
            if unsuccessful:
                exit_fill = _fill(experimental.get(exit_signal, []))
                row["unsuccessful"] = True
                row["extra_weekly_exit_signal"] = exit_signal
                row["extra_weekly_exit_post"] = exit_fill.posting_date if exit_fill else None

            accelerated = not old[filled].c_shares and filled < end
            if accelerated:
                original_later = _next(baseline_c, filled)
                end_lead = original_later or end
                exposure_end = min(end_lead, _next(experimental_exits, filled) or end)
                a, b, incremental = _relative(filled, exposure_end, old, new)
                counted = pair == "constrained" and fill.status == "posted"
                conflicts = [day for day in later_blocks if counted and day > filled
                             and (day.year, day.month) == (filled.year, filled.month)]
                row.update({
                    "accelerated": True,
                    "lead_through": end_lead,
                    "lead_right_censored": original_later is None,
                    "calendar_days_gained": (end_lead - filled).days,
                    "xnys_sessions_gained": bisect_right(market_days, end_lead) - bisect_right(market_days, filled),
                    "tsp_valuations_gained": bisect_right(dates, end_lead) - bisect_right(dates, filled),
                    "extra_exposure_through": exposure_end,
                    "original_extra_window_return": a,
                    "experimental_extra_window_return": b,
                    "incremental_extra_window_return": incremental,
                    "uses_unrestricted_slot": counted,
                    "later_same_month_cap_conflicts": "|".join(map(str, conflicts)),
                })
            if unsuccessful:
                row["disposition"] = "unsuccessful"
            elif accelerated:
                row["disposition"] = "accelerated"
            else:
                row["disposition"] = "unchanged" if filled == row["original_post"] else "not_accelerated"
            linked[weekly].append(row)
        rows.append(row)

    for session in weekly_reentries:
        a = _fill(original.get(session, []))
        attempts = experimental.get(session, [])
        b = _fill(attempts)
        old_post = a.posting_date if a else None
        new_post = b.posting_date if b else None
        row = _row(pair, "original_weekly_signal", session, session, old_post, new_post, attempts)
        candidates = linked[session]
        row["linked_early_signals"] = "|".join(str(item["source_signal"]) for item in candidates)
        if old_post and old_post == new_post:
            row["disposition"] = "unchanged"
        elif new_post:
            row["disposition"] = "moved" if old_post else "experimental_only"
        elif old_post and new[old_post].c_shares and candidates:
            row["disposition"] = "covered_by_daily"
        elif row["monthly_blocks"] or row["blackout_blocks"]:
            row["disposition"] = "blocked"
        else:
            row["disposition"] = "unfilled"
        rows.append(row)
    return sorted(rows, key=lambda row: (row["source_signal"], row["row_kind"]))


def reentry_totals(rows):
    daily = [row for row in rows if row["row_kind"] == "daily_signal"]
    leads = [row for row in daily if row["accelerated"]]
    complete = [row for row in leads if not row["lead_right_censored"]]
    costs = [row for row in leads if row["uses_unrestricted_slot"]]
    conflicts = {day for row in costs for day in (row["later_same_month_cap_conflicts"] or "").split("|")
                 if day}

    def lead_median(field):
        return median(row[field] for row in complete) if complete else None

    return {
        "daily_signals": len(daily),
        "accelerated_fills": len(leads),
        "accelerated_fills_with_uncensored_lead": len(complete),
        "false_daily_fills": sum(row["unsuccessful"] for row in daily),
        "extra_weekly_exit_fills_after_false_reentry": sum(
            row["extra_weekly_exit_post"] is not None for row in daily
        ),
        "daily_signals_with_monthly_block": sum(row["monthly_blocks"] > 0 for row in daily),
        "daily_monthly_block_attempts": sum(row["monthly_blocks"] for row in daily),
        "daily_blackout_block_attempts": sum(row["blackout_blocks"] for row in daily),
        "daily_disposition_counts": dict(Counter(row["disposition"] for row in daily)),
        "weekly_disposition_counts": dict(Counter(
            row["disposition"] for row in rows if row["row_kind"] == "original_weekly_signal"
        )),
        "median_calendar_days_gained": lead_median("calendar_days_gained"),
        "median_xnys_sessions_gained": lead_median("xnys_sessions_gained"),
        "median_tsp_valuations_gained": lead_median("tsp_valuations_gained"),
        "positive_extra_exposure_windows": sum(row["incremental_extra_window_return"] > 0 for row in leads),
        "compounded_relative_return_in_early_entry_windows": expm1(sum(
            log1p(row["incremental_extra_window_return"]) for row in leads
        )),
        "counted_accelerated_reentry_slots": len(costs),
        "later_cap_conflicts": sorted(conflicts),
    }


def exposure_attribution(pair, original, experimental, dates, *, posted_states=None):
    a = original.balances
    b = experimental.balances
    old = {row.date: row for row in a}
    new = {row.date: row for row in b}

    states = {
        (True, True): "both_defensive",
        (False, True): "experimental_only_defensive",
        (True, False): "original_only_defensive",
        (False, False): "both_bullish",
    }

    def exposure(i):
        if posted_states is not None:
            original_state, experimental_state = posted_states
            return states[(original_state[i] < 100, experimental_state[i] < 100)]
        if bool(a[i].c_shares) == bool(b[i].c_shares):
            return "same_exposure"
        return "experimental_c_only" if b[i].c_shares else "original_c_only"

    runs = []
    for label, group in groupby(range(len(dates) - 1), key=exposure):
        begin, *following = group
        end = (following[-1] if following else begin) + 1
        start_day, end_day = dates[begin], dates[end]
        r1, r2, delta = _relative(start_day, end_day, old, new)
        runs.append({
            "pair": pair,
            "exposure": label,
            "first_close": start_day,
            "last_close": end_day,
            "valuation_intervals": end - begin,
            "original_return": r1,
            "experimental_return": r2,
            "relative_difference": delta,
            "paired_log_difference": log(1 + delta),
        })
    total = log(1 + _relative(dates[0], dates[-1], old, new)[2])
    labels = states.values() if posted_states is not None else (
        "experimental_c_only", "original_c_only", "same_exposure"
    )
    subtotals = {
        label: sum(row["paired_log_difference"] for row in runs if row["exposure"] == label)
        for label in labels
    }
    if not isclose(sum(subtotals.values()), total, rel_tol=0, abs_tol=1e-12):
        raise ArithmeticError("Exposure attribution does not reconcile to terminal wealth")

    event_rows = []
    for name, begin, end in EVENTS:
        lo = dates[bisect_left(dates, date.fromisoformat(begin))]
        hi = dates[bisect_right(dates, date.fromisoformat(end)) - 1]
        delta = _relative(lo, hi, old, new)[2]
        event_rows.append({"pair": pair, "event": name, "first_close": lo, "last_close": hi,
                           "paired_log_difference": log(1 + delta)})
    best_window = max(event_rows, key=lambda row: row["paired_log_difference"])
    best_run = max(runs, key=lambda row: row["paired_log_difference"])
    outside = total - sum(row["paired_log_difference"] for row in event_rows)
    event_rows.append({"pair": pair, "event": "Outside the six windows", "first_close": None,
                       "last_close": None, "paired_log_difference": outside})
    return runs, event_rows, {
        "full_paired_log_difference": total,
        "log_attribution_by_exposure": subtotals,
        "best_event": best_window["event"],
        "best_event_log_difference": best_window["paired_log_difference"],
        "log_difference_after_excluding_best_positive_event": total - max(
            0, best_window["paired_log_difference"]
        ),
        "best_exposure_run_first_close": str(best_run["first_close"]),
        "best_exposure_run_last_close": str(best_run["last_close"]),
        "best_exposure_run_log_difference": best_run["paired_log_difference"],
        "log_difference_after_excluding_best_positive_run": total - max(
            0, best_run["paired_log_difference"]
        ),
    }
