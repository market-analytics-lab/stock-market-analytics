"""Frozen TSP-001 inputs and reconciliation of exchange and fund calendars."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from hashlib import sha256
import json
from typing import Mapping

from .engine import SharePrices

START = date(2008, 5, 1)
END = date(2026, 12, 3)
WARMUP = date(2007, 1, 1)
INITIAL = Decimal("100000")
SPX_SHA256 = "b49aae8012c9b808c29be29987ef4df48737fc6682a1a914ba6a9e8933e36d90"
CALENDAR_VERSION = "4.11.3"
BLACKOUT = frozenset(date(2022, 5, day) for day in range(26, 32))
OMITTED_VALUATIONS = frozenset({date(2022, 5, 27), date(2022, 5, 31)})


@dataclass(frozen=True)
class FundCalendar:
    valuations: tuple[date, ...]
    processing: tuple[date, ...]
    october_federal_holidays: tuple[date, ...]
    veterans_holidays: tuple[date, ...]


def spx_closes(raw: bytes) -> dict[date, Decimal]:
    if sha256(raw).hexdigest() != SPX_SHA256:
        raise ValueError("SPX inputs must match the preregistered archive SHA-256")
    _, separator, value = raw.decode("utf-8-sig").partition("window.SPX_LONG_OHLC = ")
    if not separator:
        raise ValueError("Unrecognized SPX archive")
    series = json.loads(value.strip().removesuffix(";"), parse_float=Decimal)
    if series["symbol"] != "SPX":
        raise ValueError("Incorrect SPX archive symbol")
    closes: dict[date, Decimal] = {}
    for timestamp, _, _, _, close in series["daily"]:
        if close <= 0 or not Decimal(close).is_finite():
            raise ValueError(f"Invalid SPX close on {timestamp}")
        day = date.fromisoformat(timestamp)
        if day in closes:
            raise ValueError(f"Duplicate SPX observation {day}")
        closes[day] = Decimal(close)
    return closes


def exchange_sessions(first: date, last: date) -> dict[date, datetime]:
    import exchange_calendars as xc

    if xc.__version__ != CALENDAR_VERSION:
        raise ValueError(f"Install exchange-calendars=={CALENDAR_VERSION}")
    # Complete the ending Monday-Sunday week without reading any later prices.
    through = last + timedelta(days=6 - last.weekday())
    exchange = xc.get_calendar("XNYS", start=first, end=through)
    return {
        session.date(): close.to_pydatetime()
        for session, close in exchange.schedule["close"].items()
    }


def _october_holiday(year: int) -> date:
    oct8 = date(year, 10, 8)
    return oct8 + timedelta(days=(-oct8.weekday()) % 7)


def _veterans_holiday(year: int) -> date:
    nov11 = date(year, 11, 11)
    # Both TSP archives have Friday valuations when November 11 is Saturday.
    return nov11 + timedelta(days=(nov11.weekday() == 6))


def fund_calendar(
    market: Mapping[date, datetime],
    prices: Mapping[date, SharePrices],
    start: date,
    end: date,
) -> FundCalendar:
    window = {day for day in market if start <= day <= end}
    years = range(start.year, end.year + 1)
    october = tuple(d for year in years if (d := _october_holiday(year)) in window)
    veterans = tuple(d for year in years if (d := _veterans_holiday(year)) in window)
    expected = window.difference(october, veterans, OMITTED_VALUATIONS)
    observed = {day for day in prices if start <= day <= end}
    if observed != expected:
        missing = ", ".join(map(str, sorted(expected - observed)))
        unexpected = ", ".join(map(str, sorted(observed - expected)))
        raise ValueError(f"Unreconciled fund calendar. Missing: {missing}. Unexpected: {unexpected}.")
    if start not in expected or end not in expected:
        raise ValueError("Benchmark endpoints must be TSP valuation sessions")
    valuations = tuple(sorted(expected))
    processing = tuple(day for day in valuations if day not in BLACKOUT)
    return FundCalendar(valuations, processing, october, veterans)
