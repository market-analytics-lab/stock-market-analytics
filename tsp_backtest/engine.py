"""Deterministic, single-account TSP C/G fund reallocation replay."""

from bisect import bisect_left, bisect_right
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, time, timezone
from decimal import Context, Decimal, localcontext
from typing import Iterable, Literal, Mapping
from zoneinfo import ZoneInfo

EASTERN = ZoneInfo("America/New_York")
NOON = time(12)
UNRESTRICTED_LIMIT = 2
ARITHMETIC = Context(prec=34)
# Compare target weights to this tolerance only to absorb decimal roundoff.
WEIGHT_TOLERANCE = Decimal("1e-28")

Status = Literal[
    "posted", "g_only", "rejected_monthly_limit", "no_change",
    "superseded", "outside_window", "blocked_unavailable",
]


@dataclass(frozen=True)
class SharePrices:
    c: Decimal
    g: Decimal

    def __post_init__(self) -> None:
        if any(not value.is_finite() or value <= 0 for value in (self.c, self.g)):
            raise ValueError("C and G share prices must be finite and positive")


@dataclass(frozen=True)
class Reallocation:
    """A frozen target and its point-in-time provenance."""

    target_c_percent: int
    observed_at: datetime
    calculated_at: datetime
    requested_at: datetime
    close_session: date | None = None

    def __post_init__(self) -> None:
        timestamps = (self.observed_at, self.calculated_at, self.requested_at)
        if any(ts.utcoffset() is None for ts in timestamps):
            raise ValueError("Signal and request timestamps must include a time zone")
        observed, calculated, requested = (ts.astimezone(timezone.utc) for ts in timestamps)
        if not observed <= calculated <= requested:
            raise ValueError("Require observation <= calculation <= request")
        if type(self.target_c_percent) is not int or not 0 <= self.target_c_percent <= 100:
            raise ValueError("Target C percent must be a whole number from 0 to 100")
        if self.close_session is not None:
            local_observation = self.observed_at.astimezone(EASTERN)
            if self.close_session.weekday() >= 5:
                raise ValueError("Closing input must identify a market session")
            if local_observation < datetime.combine(self.close_session, NOON, EASTERN):
                raise ValueError("Closing input cannot be available before noon on its source session")


@dataclass(frozen=True)
class Posting:
    request: Reallocation
    scheduled_date: date | None
    status: Status
    unrestricted_used: int | None = None

    @property
    def posting_date(self) -> date | None:
        if self.status in ("posted", "g_only"):
            return self.scheduled_date
        return None


@dataclass(frozen=True)
class DailyBalance:
    date: date
    value: Decimal
    daily_return: Decimal | None
    c_shares: Decimal
    g_shares: Decimal


@dataclass(frozen=True)
class Backtest:
    balances: tuple[DailyBalance, ...]
    postings: tuple[Posting, ...]

    @property
    def total_return(self) -> Decimal:
        with localcontext(ARITHMETIC):
            return self.balances[-1].value / self.balances[0].value - 1


def _sessions(days: Iterable[date]) -> tuple[date, ...]:
    result = tuple(days)
    if not result or any(a >= b for a, b in zip(result, result[1:])):
        raise ValueError("Business sessions must be nonempty, unique and increasing")
    if any(day.weekday() >= 5 for day in result):
        raise ValueError("Business sessions cannot include weekends")
    return result


def _posting_date(request: Reallocation, sessions: tuple[date, ...], lag: int = 0) -> date | None:
    local_request = request.requested_at.astimezone(EASTERN)
    if local_request.time() < NOON:
        index = bisect_left(sessions, local_request.date())
    else:
        index = bisect_right(sessions, local_request.date())
    if request.close_session is not None:
        index = max(index, bisect_right(sessions, request.close_session))
    index += lag
    return sessions[index] if index < len(sessions) else None


def backtest(
    prices: Mapping[date, SharePrices],
    business_sessions: Iterable[date],
    requests: Iterable[Reallocation] = (),
    *,
    initial_value: Decimal = Decimal("10000"),
    initial_c_percent: int = 100,
    initial_unrestricted_used: int = 0,
    processing_sessions: Iterable[date] | None = None,
    unavailable_request_dates: Iterable[date] = (),
    enforce_monthly_limit: bool = True,
    extra_posting_sessions: int = 0,
) -> Backtest:
    """Value old holdings at each posting close, then buy target holdings.

    Supply a complete TSP business-session calendar for the valuation window.
    The first close initializes holdings and may have prior monthly usage.
    Processing sessions may be a subset of valuation sessions.
    """
    sessions = _sessions(business_sessions)
    missing = [day.isoformat() for day in sessions if day not in prices]
    if missing:
        raise ValueError("Missing paired C/G prices for business sessions: " + ", ".join(missing))
    session_set = set(sessions)
    extra = sorted(day.isoformat() for day in prices
                   if sessions[0] <= day <= sessions[-1] and day not in session_set)
    if extra:
        raise ValueError("Price dates absent from business sessions: " + ", ".join(extra))
    processing = sessions if processing_sessions is None else tuple(processing_sessions)
    if processing and not set(_sessions(processing)) <= session_set:
        raise ValueError("Processing sessions must also be valuation sessions")
    unavailable = set(unavailable_request_dates)
    if unavailable.intersection(processing):
        raise ValueError("Unavailable request dates cannot be processing sessions")
    if not initial_value.is_finite() or initial_value <= 0:
        raise ValueError("Initial value must be finite and positive")
    if type(initial_c_percent) is not int or not 0 <= initial_c_percent <= 100:
        raise ValueError("Initial C percent must be a whole number from 0 to 100")
    if type(initial_unrestricted_used) is not int or not 0 <= initial_unrestricted_used <= 2:
        raise ValueError("Initial unrestricted transfers used must be 0, 1 or 2")
    if type(extra_posting_sessions) is not int or extra_posting_sessions < 0:
        raise ValueError("Extra posting sessions must be a nonnegative whole number")

    ordered = sorted(requests, key=lambda request: request.requested_at.astimezone(timezone.utc))
    times = [request.requested_at.astimezone(timezone.utc) for request in ordered]
    if len(set(times)) != len(times):
        raise ValueError("Request timestamps must be distinct for a single account")
    pending: dict[date, int] = {}
    postings: dict[int, Posting] = {}
    for index, request in enumerate(ordered):
        requested_day = request.requested_at.astimezone(EASTERN).date()
        if sessions[0] <= requested_day <= sessions[-1] and requested_day in unavailable:
            postings[index] = Posting(request, None, "blocked_unavailable")
            continue
        day = _posting_date(request, processing, extra_posting_sessions)
        if day is None or day == sessions[0] or requested_day < sessions[0]:
            postings[index] = Posting(request, day, "outside_window")
            continue
        if day in pending:
            previous = pending[day]
            postings[previous] = Posting(ordered[previous], day, "superseded")
        pending[day] = index

    month_used: Counter[tuple[int, int]] = Counter()
    first_day = sessions[0]
    month_used[first_day.year, first_day.month] = initial_unrestricted_used
    with localcontext(ARITHMETIC):
        initial_c = initial_value * Decimal(initial_c_percent) / 100
        c_shares = initial_c / prices[first_day].c
        g_shares = (initial_value - initial_c) / prices[first_day].g
        balances = [DailyBalance(first_day, initial_value, None, c_shares, g_shares)]
        for day in sessions[1:]:
            quote = prices[day]
            c_value = c_shares * quote.c
            value = c_value + g_shares * quote.g
            daily_return = value / balances[-1].value - 1
            if day in pending:
                index = pending[day]
                request = ordered[index]
                month = (day.year, day.month)
                used = month_used[month]
                target = Decimal(request.target_c_percent) / 100
                change = target - c_value / value
                status: Status
                if abs(change) <= WEIGHT_TOLERANCE:
                    status = "no_change"
                elif not enforce_monthly_limit or used < UNRESTRICTED_LIMIT:
                    status = "posted"
                    month_used[month] += 1
                elif change < 0:
                    status = "g_only"
                else:
                    status = "rejected_monthly_limit"
                if status in ("posted", "g_only"):
                    target_c = value * target
                    c_shares = target_c / quote.c
                    g_shares = (value - target_c) / quote.g
                postings[index] = Posting(request, day, status, month_used[month])
            balances.append(DailyBalance(day, value, daily_return, c_shares, g_shares))
    return Backtest(tuple(balances), tuple(postings[i] for i in range(len(ordered))))
