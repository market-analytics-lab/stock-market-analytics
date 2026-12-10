"""Daily reentry using the weekly Fabian SMA available at each observation."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Literal, Mapping

from .engine import Reallocation
from .fabian import RELEASE_LAG, STEP_LAG, weekly_targets

Action = Literal["initialize", "hold", "weekly_exit", "weekly_reentry", "daily_reentry"]


@dataclass(frozen=True)
class DailyFabian:
    close_session: date
    close_at: datetime
    observed_at: datetime
    calculated_at: datetime
    close: Decimal
    observation_sma: Decimal | None
    sma_source_session: date | None
    completed_week_sma: Decimal | None
    previous_above_sma: bool | None
    above_observation_sma: bool | None
    fresh_cross: bool
    weekly_veto: bool
    target: int
    action: Action

    @property
    def changed(self) -> bool:
        return self.action in ("weekly_exit", "weekly_reentry", "daily_reentry")

    def request(self, when: datetime) -> Reallocation:
        return Reallocation(
            self.target, self.observed_at, self.calculated_at, when, self.close_session,
        )


def daily_reentry_targets(
    sessions: Mapping[date, datetime],
    closes: Mapping[date, Decimal],
    as_of: datetime,
) -> tuple[DailyFabian, ...]:
    weekly = {row.close_session: row for row in weekly_targets(sessions, closes, as_of)}
    latest = None
    previously_above = None
    defensive_since = None
    target = 100
    rows = []
    for session, close_at in sorted(sessions.items()):
        observed = close_at + RELEASE_LAG
        calculated = observed + STEP_LAG
        if calculated > as_of:
            break
        if session not in closes:
            raise ValueError(f"Missing expected daily SPX observation: {session}")
        close = closes[session]
        current_week = weekly.get(session)
        if latest is None and current_week is None:
            continue

        reference = latest.sma if latest is not None else None
        now_above = close > reference if reference is not None else None
        fresh_cross = previously_above is False and now_above is True
        veto = False
        action: Action = "hold"
        if latest is None:
            assert current_week is not None
            target = current_week.target
            defensive_since = session if target == 0 else None
            action = "initialize"
        elif current_week is not None and close < current_week.sma:
            veto = fresh_cross
            if target == 100:
                target, defensive_since, action = 0, session, "weekly_exit"
        elif target == 0 and current_week is not None and close > current_week.sma:
            target, defensive_since, action = 100, None, "weekly_reentry"
        elif defensive_since is not None and fresh_cross and defensive_since < session:
            target, defensive_since, action = 100, None, "daily_reentry"

        rows.append(DailyFabian(
            session, close_at, observed, calculated, close, reference,
            latest.close_session if latest is not None else None,
            current_week.sma if current_week is not None else None,
            previously_above, now_above, fresh_cross, veto, target, action,
        ))
        # Today's weekly SMA becomes usable after today's daily observation.
        if current_week is not None:
            latest = current_week
        previously_above = now_above
    return tuple(rows)
