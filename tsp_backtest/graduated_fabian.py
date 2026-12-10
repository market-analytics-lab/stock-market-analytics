"""Sizing and posted-holdings attribution for the frozen 100/25 policy."""

from dataclasses import replace
from decimal import Decimal, localcontext

from .engine import ARITHMETIC

DEFENSIVE_C = 25


def graduated_targets(weeks):
    return tuple(replace(week, target=DEFENSIVE_C) if week.target == 0 else week
                 for week in weeks)


def allocation_marks(result, prices, initial_target):
    """Post-close holdings and pre-transfer weights, marked at the same close."""
    fills = {p.posting_date: p.request.target_c_percent for p in result.postings if p.posting_date}
    previous = result.balances[0]
    target = initial_target
    rows = []
    with localcontext(ARITHMETIC):
        for mark in result.balances:
            quote = prices[mark.date]
            if mark.date in fills:
                target = fills[mark.date]
            rows.append({
                "date": mark.date, "value": mark.value,
                "c_shares": mark.c_shares, "g_shares": mark.g_shares,
                "pre_posting_c_weight": previous.c_shares * quote.c / mark.value,
                "post_close_c_weight": mark.c_shares * quote.c / mark.value,
                "posted_target_c_percent": target,
            })
            previous = mark
    return rows


def defensive_details(key, marks, prices):
    """Group held intervals by posted state and value each sleeve against all-G."""
    rows, total_days = [], 0
    weighted, interval_gains, interval_losses = Decimal(0), Decimal(0), Decimal(0)
    first = None
    for i, (a, b) in enumerate(zip(marks, marks[1:])):
        if a["posted_target_c_percent"] == 100:
            continue
        if first is None:
            first = i
        start, end = a["date"], b["date"]
        span = (end - start).days
        total_days += span
        weighted += span * a["post_close_c_weight"]
        equity_effect = a["value"] * a["post_close_c_weight"] * (
            prices[end].c / prices[start].c - prices[end].g / prices[start].g
        )
        interval_gains += max(equity_effect, 0)
        interval_losses += max(-equity_effect, 0)
        complete = b["posted_target_c_percent"] == 100
        if not complete and i < len(marks) - 2:
            continue
        opening = marks[first]
        first_day = opening["date"]
        c = prices[end].c / prices[first_day].c
        g = prices[end].g / prices[first_day].g
        weight = opening["post_close_c_weight"]
        held = (end - first_day).days
        short = complete and first > 0 and held <= 35
        rows.append({
            "strategy": key, "exit_post_date": first_day, "reentry_post_date": end if complete else None,
            "measurement_end": end, "calendar_days": held,
            "initial_defensive": first == 0, "right_censored": not complete,
            "opening_c_weight": float(weight), "c_return": float(c - 1), "g_return": float(g - 1),
            "portfolio_return": float((b["value"] / opening["value"]) - 1),
            "equity_effect_vs_g": float(opening["value"] * weight * (c - g)),
            "opportunity_cost": float(opening["value"] * (1 - weight) * (c - g)),
            "short_round_trip": short, "whipsaw": short and c > g,
        })
        first = None
    effects = [row["equity_effect_vs_g"] for row in rows]
    return rows, {
        "defensive_calendar_days": total_days,
        "defensive_average_c_exposure": float(weighted / total_days) if total_days else None,
        "defensive_stint_equity_gains": sum(max(value, 0) for value in effects),
        "defensive_stint_equity_losses": sum(max(-value, 0) for value in effects),
        "defensive_interval_equity_gains": float(interval_gains),
        "defensive_interval_equity_losses": float(interval_losses),
    }
