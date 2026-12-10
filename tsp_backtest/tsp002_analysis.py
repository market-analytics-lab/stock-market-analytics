"""Paired diagnostics defined by the frozen TSP-002 protocol."""

from bisect import bisect_left, bisect_right
from dataclasses import replace
from datetime import date
from decimal import localcontext
from itertools import accumulate
from math import isclose, log
from random import Random

from .engine import ARITHMETIC, Backtest
from .historical import INITIAL
from .metrics import DAYS_IN_YEAR, diagnostics

WHIPSAW_DAYS = 35
BLOCK_SIZE = 63
BOOTSTRAP_RUNS = 10000
BOOTSTRAP_SEED = 22002


def defensive_trips(key, result, prices) -> list[dict]:
    """Measure durations and signed C-versus-G opportunity costs from actual posting marks."""
    marks = {mark.date: mark.value for mark in result.balances}
    start = None
    rows = []
    for posting in result.postings:
        day = posting.posting_date
        if day is None:
            continue
        if posting.request.target_c_percent == 0:
            start = day
        elif start is not None:
            rows.append(_trip(key, start, day, day, marks, prices))
            start = None
    if start is not None:
        rows.append(_trip(key, start, None, result.balances[-1].date, marks, prices))
    return rows


def _trip(key, start, fill, end, marks, prices):
    c = prices[end].c / prices[start].c - 1
    g = prices[end].g / prices[start].g - 1
    elapsed = (end - start).days
    short = fill is not None and elapsed <= WHIPSAW_DAYS
    return {
        "strategy": key,
        "exit_post_date": start,
        "reentry_post_date": fill,
        "measurement_end": end,
        "calendar_days": elapsed,
        "exit_value": float(marks[start]),
        "c_return": float(c),
        "g_return": float(g),
        "c_minus_g": float(c - g),
        "opportunity_cost": float(marks[start] * (c - g)),
        "short_round_trip": short,
        "whipsaw": short and c > g,
        "right_censored": fill is None,
    }


def trip_totals(rows: list[dict]) -> dict:
    short = [row for row in rows if row["short_round_trip"]]
    adverse = [row for row in rows if row["whipsaw"]]
    return {
        "completed_defensive_trips": sum(not row["right_censored"] for row in rows),
        "short_round_trips": len(short),
        "short_trip_signed_cost": sum(row["opportunity_cost"] for row in short),
        "whipsaws": len(adverse),
        "whipsaw_cost": sum(row["opportunity_cost"] for row in adverse),
        "open_defensive_trips": sum(row["right_censored"] for row in rows),
    }


def _quantile(ordered, probability):
    position = (len(ordered) - 1) * probability
    index = int(position)
    fraction = position - index
    return ordered[index] + fraction * (ordered[index + 1] - ordered[index])


def paired_bootstrap(original: Backtest, experimental: Backtest) -> dict:
    first = original.balances
    second = experimental.balances
    if [row.date for row in first] != [row.date for row in second] or len(first) <= BLOCK_SIZE:
        raise ValueError("Bootstrap requires paired marks and at least one full block")
    cumulative = [log(float(b.value / a.value)) for a, b in zip(first, second)]
    paired = [b - a for a, b in zip(cumulative, cumulative[1:])]
    n = len(paired)
    years = (first[-1].date - first[0].date).days / DAYS_IN_YEAR
    prefix = list(accumulate(paired + paired, initial=0.0))
    full_blocks, tail = divmod(n, BLOCK_SIZE)
    sizes = [BLOCK_SIZE] * full_blocks + ([tail] if tail else [])
    random = Random(BOOTSTRAP_SEED)
    draws = []
    for _ in range(BOOTSTRAP_RUNS):
        starts = [random.randrange(n) for _ in sizes]
        draws.append(sum(prefix[i + size] - prefix[i] for i, size in zip(starts, sizes)) / years)
    draws.sort()
    return {
        "method": "paired_circular_block_percentile",
        "block_valuation_intervals": BLOCK_SIZE,
        "replicates": BOOTSTRAP_RUNS,
        "seed": BOOTSTRAP_SEED,
        "annualized_log_difference": (cumulative[-1] - cumulative[0]) / years,
        "percentile_2_5": _quantile(draws, 0.025),
        "percentile_97_5": _quantile(draws, 0.975),
        "fraction_above_zero": sum(draw > 0 for draw in draws) / len(draws),
    }


def start_sensitivity(results, days, prices) -> list[dict]:
    starts = [0] + [bisect_left(days, date(year, 1, 1)) for year in range(2009, 2026)]
    rows = []
    for index in starts:
        for key, result in results.items():
            window = result.balances[index:]
            first = window[0]
            with localcontext(ARITHMETIC):
                scale = INITIAL / first.value
                marks = [replace(row, value=row.value * scale, c_shares=row.c_shares * scale,
                                 g_shares=row.g_shares * scale) for row in window]
                initial_weight = float(first.c_shares * prices[first.date].c / first.value)
            # Keep the actual close holdings, posting history and pending/blocked sequence.
            marks[0] = replace(marks[0], value=INITIAL, daily_return=None)
            rows.append({"strategy": key, "initial_c_weight": initial_weight,
                         **diagnostics(marks, prices)})
    return rows


def _fill_map(result: Backtest) -> dict:
    return {posting.request.close_session: posting.posting_date
            for posting in result.postings if posting.posting_date is not None}


def _paired_metrics(start, end, original, experimental):
    a = original[end] / original[start]
    b = experimental[end] / experimental[start]
    return float(a - 1), float(b - 1), log(float(b / a))


def exit_attribution(pair, weeks, modified, original, experimental, days) -> tuple[list[dict], dict]:
    """Decompose realized paired return through nonoverlapping original-exit intervals."""
    exits = [row.close_session for row in weeks
             if row.changed and row.target == 0 and days[0] <= row.close_session <= days[-1]]
    reentries = [row.close_session for row in weeks if row.changed and row.target == 100]
    alt_exits = [row.close_session for row in modified if row.changed and row.target == 0]
    old_fills, new_fills = _fill_map(original), _fill_map(experimental)
    old = {mark.date: mark.value for mark in original.balances}
    new = {mark.date: mark.value for mark in experimental.balances}

    def anchor(session):
        return days[bisect_right(days, session) - 1]

    rows = []
    for i, source in enumerate(exits):
        r_index = bisect_right(reentries, source)
        recovery = reentries[r_index] if r_index < len(reentries) else None
        e_index = bisect_left(alt_exits, source)
        retained = alt_exits[e_index] if e_index < len(alt_exits) else None
        if retained and recovery and retained >= recovery:
            retained = None
        if retained:
            classification = "unchanged" if retained == source else "delayed"
        else:
            classification = "prevented" if recovery else "unconfirmed_at_end"

        start = anchor(source)
        end = anchor(exits[i + 1]) if i + 1 < len(exits) else days[-1]
        a_return, b_return, paired = _paired_metrics(start, end, old, new)
        old_exit = old_fills.get(source)
        new_exit = new_fills.get(retained)
        old_reentry = old_fills.get(recovery)
        direct_start = direct_end = None
        direct_a = direct_b = direct_log = None
        if old_exit is not None and start <= old_exit <= end:
            boundary = min(day for day in (new_exit, old_reentry, end) if day is not None)
            if boundary >= old_exit:
                direct_start, direct_end = old_exit, boundary
                direct_a, direct_b, direct_log = _paired_metrics(direct_start, direct_end, old, new)
        rows.append({
            "pair": pair,
            "original_exit_signal": source,
            "original_exit_post": old_exit,
            "original_reentry_signal": recovery,
            "original_reentry_post": old_reentry,
            "experimental_exit_signal": retained,
            "experimental_exit_post": new_exit,
            "classification": classification,
            "signal_delay_calendar_days": (retained - source).days if retained else None,
            "posting_delay_calendar_days": (new_exit - old_exit).days if new_exit and old_exit else None,
            "direct_start": direct_start,
            "direct_end": direct_end,
            "original_direct_return": direct_a,
            "experimental_direct_return": direct_b,
            "direct_paired_log_difference": direct_log,
            "episode_start": start,
            "episode_end": end,
            "original_episode_return": a_return,
            "experimental_episode_return": b_return,
            "episode_paired_log_difference": paired,
        })
    stub_end = anchor(exits[0]) if exits else days[-1]
    _, _, stub = _paired_metrics(days[0], stub_end, old, new)
    _, _, overall = _paired_metrics(days[0], days[-1], old, new)
    decomposed = stub + sum(row["episode_paired_log_difference"] for row in rows)
    if not isclose(decomposed, overall, rel_tol=0.0, abs_tol=1e-12):
        raise ArithmeticError("Exit attribution does not reconcile to paired terminal wealth")
    return rows, {
        "pre_first_exit_paired_log_difference": stub,
        "paired_log_difference": overall,
        "classification_counts": {kind: sum(row["classification"] == kind for row in rows) for kind in
                                  ("prevented", "delayed", "unchanged", "unconfirmed_at_end")},
    }
