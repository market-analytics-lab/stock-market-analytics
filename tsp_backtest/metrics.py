"""Common portfolio diagnostics for all TSP-001 strategies."""

from datetime import date
from decimal import Decimal, localcontext
from math import sqrt
from statistics import fmean, stdev
from typing import Mapping, Sequence

from .engine import ARITHMETIC, Backtest, DailyBalance, SharePrices

PER_YEAR = 252
DAYS_IN_YEAR = 365.2425


def drawdowns(balances: Sequence[DailyBalance]) -> list[float]:
    peak = balances[0].value
    output = []
    for mark in balances:
        peak = max(peak, mark.value)
        output.append(float(mark.value / peak - 1))
    return output


def diagnostics(
    balances: Sequence[DailyBalance], prices: Mapping[date, SharePrices],
) -> dict:
    first, last = balances[0], balances[-1]
    span = (last.date - first.date).days
    if span <= 0:
        raise ValueError("Diagnostics require two or more closing marks")
    peak = first
    max_duration = 0
    underwater_since_peak = False
    returns: list[float] = []
    excess: list[float] = []
    exposure_days = Decimal(0)
    active_days = 0
    avoided = Decimal(0)
    missed = Decimal(0)
    with localcontext(ARITHMETIC):
        for prior, current in zip(balances, balances[1:]):
            old, new = prices[prior.date], prices[current.date]
            days = (current.date - prior.date).days
            r = current.value / prior.value - 1
            g_return = new.g / old.g - 1
            c_return = new.c / old.c - 1
            c_weight = prior.c_shares * old.c / prior.value
            returns.append(float(r))
            # Algebraically r - g_return, with exact zero for all-G intervals.
            excess.append(float(c_weight * (c_return - g_return)))
            exposure_days += days * c_weight
            active_days += days if prior.c_shares else 0
            defense = prior.g_shares * old.g * (g_return - c_return)
            avoided += max(defense, Decimal(0))
            missed += max(-defense, Decimal(0))
            if current.value < peak.value:
                underwater_since_peak = True
                max_duration = max(max_duration, (current.date - peak.date).days)
            else:
                if underwater_since_peak:
                    max_duration = max(max_duration, (current.date - peak.date).days)
                peak = current
                underwater_since_peak = False
        total = float(last.value / first.value - 1)
    excess_sd = stdev(excess) if len(excess) > 1 else 0
    downside = sqrt(fmean(min(0, move) ** 2 for move in excess))
    return {
        "first_close": first.date.isoformat(),
        "last_close": last.date.isoformat(),
        "valuation_intervals": len(returns),
        "terminal_value": float(last.value),
        "total_return": total,
        "cagr": (1 + total) ** (DAYS_IN_YEAR / span) - 1,
        "max_drawdown": min(drawdowns(balances)),
        "longest_drawdown_calendar_days": max_duration,
        "annualized_volatility": stdev(returns) * sqrt(PER_YEAR) if len(returns) > 1 else None,
        "sharpe_vs_g": sqrt(PER_YEAR) * fmean(excess) / excess_sd if excess_sd else None,
        "sortino_vs_g": sqrt(PER_YEAR) * fmean(excess) / downside if downside else None,
        "time_with_c": active_days / span,
        "average_c_exposure": float(exposure_days / span),
        "gross_defensive_losses_avoided": float(avoided),
        "gross_defensive_gains_missed": float(missed),
    }


def annual_returns(balances: Sequence[DailyBalance]) -> list[dict]:
    last_close = {mark.date.year: mark for mark in balances}
    prior = balances[0]
    rows = []
    for year, mark in last_close.items():
        rows.append({
            "year": year,
            "first_mark": prior.date.isoformat(),
            "last_mark": mark.date.isoformat(),
            "partial": year in (balances[0].date.year, balances[-1].date.year),
            "return": float(mark.value / prior.value - 1),
        })
        prior = mark
    return rows


def verify_terminal_value(
    result: Backtest, prices: Mapping[date, SharePrices], initial_c_percent: int,
) -> None:
    """Revalue from price ratios between fills, independently of daily share accounting."""
    anchor = result.balances[0].date
    value = result.balances[0].value
    weight = Decimal(initial_c_percent) / 100
    trades = [(p.posting_date, Decimal(p.request.target_c_percent) / 100)
              for p in result.postings if p.posting_date is not None]
    end = result.balances[-1].date
    trades.append((end, weight))
    with localcontext(ARITHMETIC):
        for day, target in trades:
            first, last = prices[anchor], prices[day]
            value *= weight * (last.c / first.c) + (1 - weight) * (last.g / first.g)
            anchor, weight = day, target
        if abs(value / result.balances[-1].value - 1) > Decimal("1e-27"):
            raise ArithmeticError("Daily ledger differs from independent price-ratio calculation")
