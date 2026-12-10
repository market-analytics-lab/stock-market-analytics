"""Causal Fabian weekly targets and execution of still-current signals."""

from bisect import bisect_left, bisect_right
from collections import deque
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal, localcontext
from itertools import groupby
from typing import Mapping, Protocol

from .engine import ARITHMETIC, EASTERN, Backtest, Reallocation, SharePrices, backtest

WEEKS = 39
RELEASE_LAG = timedelta(minutes=30)
STEP_LAG = timedelta(minutes=1)


class FabianTarget(Protocol):
    @property
    def close_session(self) -> date: ...

    @property
    def calculated_at(self) -> datetime: ...

    @property
    def target(self) -> int: ...

    @property
    def changed(self) -> bool: ...

    def request(self, when: datetime) -> Reallocation: ...


@dataclass(frozen=True)
class FabianWeek:
    close_session: date
    close_at: datetime
    observed_at: datetime
    calculated_at: datetime
    close: Decimal
    sma: Decimal
    target: int
    changed: bool
    below_streak: int = 0

    def request(self, when: datetime) -> Reallocation:
        return Reallocation(
            self.target, self.observed_at, self.calculated_at, when, self.close_session,
        )


def weekly_targets(
    sessions: Mapping[date, datetime],
    closes: Mapping[date, Decimal],
    as_of: datetime,
    *,
    exit_confirmations: int = 1,
) -> tuple[FabianWeek, ...]:
    """Use expected sessions through the entire final week, including future scheduled days."""
    if as_of.utcoffset() is None:
        raise ValueError("The Fabian as-of timestamp must include a time zone")
    if type(exit_confirmations) is not int or exit_confirmations < 1:
        raise ValueError("Exit confirmations must be a positive whole number")
    history: deque[Decimal] = deque(maxlen=WEEKS)
    result: list[FabianWeek] = []
    target = 100
    last_side = 0
    below_streak = 0
    with localcontext(ARITHMETIC):
        for _, group in groupby(sorted(sessions), key=lambda day: day - timedelta(days=day.weekday())):
            week = tuple(group)
            close_session = week[-1]
            close_at = sessions[close_session]
            observed = close_at + RELEASE_LAG
            calculated = observed + STEP_LAG
            if calculated > as_of:
                break
            missing = [day.isoformat() for day in week if day not in closes]
            if missing:
                raise ValueError("Missing expected SPX observations: " + ", ".join(missing))
            close = closes[close_session]
            history.append(close)
            if len(history) < WEEKS:
                continue
            average = sum(history) / WEEKS
            side = (close > average) - (close < average)
            below_streak = below_streak + 1 if side < 0 else 0
            confirmed = side if side >= 0 or below_streak >= exit_confirmations else 0
            changed = bool(result and confirmed and confirmed != last_side)
            if confirmed:
                last_side = confirmed
                target = 100 if confirmed > 0 else 0
            result.append(FabianWeek(
                close_session, close_at, observed, calculated, close, average, target, changed,
                below_streak,
            ))
    return tuple(result)


@dataclass(frozen=True)
class FabianReplay:
    result: Backtest
    request_kinds: dict[datetime, str]


def _retry_date(status: str, when: date, processing: tuple[date, ...]) -> date | None:
    if status == "blocked_unavailable":
        index = bisect_right(processing, when)
    else:
        next_month = (when.replace(day=28) + timedelta(days=4)).replace(day=1)
        index = bisect_left(processing, next_month)
    return processing[index] if index < len(processing) else None


def replay_fabian(
    weeks: tuple[FabianTarget, ...],
    prices: Mapping[date, SharePrices],
    valuations: tuple[date, ...],
    processing: tuple[date, ...],
    market_closes: Mapping[date, datetime],
    unavailable: frozenset[date],
    *,
    initial_value: Decimal,
    enforce_monthly_limit: bool,
    extra_posting_sessions: int = 0,
) -> FabianReplay:
    start = market_closes[valuations[0]]
    warmup = [row for row in weeks if row.calculated_at <= start]
    if not warmup:
        raise ValueError("Fabian warm-up must complete before portfolio initialization")
    signals = [row for row in weeks if row.changed and row.calculated_at > start]
    changed_times = [signal.calculated_at for signal in signals]
    requests = [signal.request(signal.calculated_at + STEP_LAG) for signal in signals]
    kinds = {request.requested_at: "signal" for request in requests}
    by_session = {row.close_session: row for row in signals}
    while True:
        result = backtest(
            prices, valuations, requests, initial_value=initial_value,
            initial_c_percent=warmup[-1].target, processing_sessions=processing,
            unavailable_request_dates=unavailable, enforce_monthly_limit=enforce_monthly_limit,
            extra_posting_sessions=extra_posting_sessions,
        )
        candidates: list[tuple[datetime, FabianTarget, str]] = []
        for posting in result.postings:
            request = posting.request
            if posting.status == "blocked_unavailable":
                retry_day = _retry_date(
                    posting.status, request.requested_at.astimezone(EASTERN).date(), processing,
                )
                kind = "blackout_retry"
            elif posting.status == "rejected_monthly_limit":
                assert posting.scheduled_date is not None
                retry_day = _retry_date(posting.status, posting.scheduled_date, processing)
                kind = "monthly_reset_retry"
            else:
                continue
            if retry_day is None:
                continue
            when = datetime.combine(retry_day, time(9), EASTERN)
            # Only signals actually calculated by this timestamp may invalidate a retry.
            index = bisect_right(changed_times, when) - 1
            signal = by_session[request.close_session]
            if index >= 0 and signals[index] == signal and when not in kinds:
                candidates.append((when, signal, kind))
        if not candidates:
            return FabianReplay(result, kinds)
        # Reconcile the earliest retry first. Later outcomes can depend on this fill.
        when, signal, kind = min(candidates, key=lambda item: item[0])
        requests.append(signal.request(when))
        kinds[when] = kind
