from datetime import date, datetime, time, timedelta
from decimal import Decimal
import unittest

from tsp_backtest import Reallocation, SharePrices, backtest
from tsp_backtest.engine import EASTERN
from tsp_backtest.fabian import FabianWeek, replay_fabian, weekly_targets
from tsp_backtest.historical import fund_calendar
from tsp_backtest.metrics import diagnostics, verify_terminal_value


def dt(day: date, hour: int = 16, minute: int = 0) -> datetime:
    return datetime.combine(day, time(hour, minute), EASTERN)


def quote_days(*days: str) -> dict[date, SharePrices]:
    return {date.fromisoformat(day): SharePrices(Decimal(10), Decimal(10)) for day in days}


def signal(day: str, target: int, changed: bool = True) -> FabianWeek:
    day = date.fromisoformat(day)
    return FabianWeek(day, dt(day), dt(day, 16, 30), dt(day, 16, 31),
                      Decimal(110 if target else 90), Decimal(100), target, changed)


class FabianCalculationTests(unittest.TestCase):
    def test_default_sma_includes_current_close_and_equality_carries_state(self):
        first = date(2025, 1, 3)
        days = [first + timedelta(weeks=n) for n in range(42)]
        market = {day: dt(day) for day in days}
        closes = dict(zip(days, map(Decimal, [100] * 38 + [90, 110, 100, 90])))
        rows = weekly_targets(market, closes, dt(days[-1], 17))
        self.assertEqual(len(rows), 4)
        self.assertAlmostEqual(rows[0].sma, Decimal(3890) / 39, places=25)
        self.assertEqual([row.changed for row in rows], [False, True, False, True])
        self.assertEqual([row.target for row in rows], [0, 100, 100, 0])

    def test_holiday_thursday_prefix_and_early_close(self):
        first = date(2024, 7, 5)
        through_march = [first + timedelta(weeks=n) for n in range(38)]
        good_friday_week = date(2025, 4, 17)
        early_close = date(2025, 11, 28)
        market = {day: dt(day) for day in through_march} | {
            good_friday_week: dt(good_friday_week), early_close: dt(early_close, 13),
        }
        closes = {day: Decimal(100) for day in through_march} | {
            good_friday_week: Decimal(90), early_close: Decimal(120),
        }
        first_result = weekly_targets(market, closes, dt(good_friday_week, 16, 31))
        self.assertEqual(first_result[-1].close_session, good_friday_week)
        self.assertEqual(first_result, weekly_targets(
            market, closes | {early_close: Decimal(50)}, dt(good_friday_week, 16, 31),
        ))
        self.assertEqual(first_result, weekly_targets(
            market, closes, dt(early_close, 13, 30),
        ))
        completed = weekly_targets(market, closes, dt(early_close, 13, 31))
        self.assertTrue(completed[-1].changed)
        self.assertEqual(completed[-1].observed_at, dt(early_close, 13, 30))
        self.assertEqual(completed[-1].target, 100)

    def test_month_end_midweek_and_missing_last_observation(self):
        first = date(2025, 8, 1) - timedelta(weeks=41)
        trailing = [first + timedelta(weeks=n) for n in range(42)]
        friday, thursday = trailing[-1], trailing[-1] - timedelta(days=1)
        market = {day: dt(day) for day in trailing} | {thursday: dt(thursday)}
        closes = {day: Decimal(100) for day in market if day != friday}
        self.assertEqual(thursday, date(2025, 7, 31))
        prefix = weekly_targets(market, closes, dt(thursday, 18))
        self.assertLess(prefix[-1].close_session, thursday)
        with self.assertRaisesRegex(ValueError, str(friday)):
            weekly_targets(market, closes, dt(friday, 18))


class ExecutionTests(unittest.TestCase):
    def test_may_2022_processing_and_valuation_are_separate(self):
        quotes = quote_days("2022-05-25", "2022-05-26", "2022-06-01", "2022-06-02")
        dates = sorted(set(quotes) | {date(2022, 5, 27), date(2022, 5, 31)})
        market = {day: dt(day) for day in dates}
        calendar = fund_calendar(market, quotes, dates[0], dates[-1])
        self.assertIn(date(2022, 5, 26), calendar.valuations)
        self.assertNotIn(date(2022, 5, 26), calendar.processing)
        self.assertNotIn(date(2022, 5, 31), calendar.valuations)
        blocks = frozenset(date(2022, 5, n) for n in range(26, 32))
        warm = signal("2022-05-20", 100, False)
        request = signal("2022-05-27", 0)
        result = replay_fabian((warm, request), quotes, calendar.valuations, calendar.processing,
                               market, blocks, initial_value=Decimal(100), enforce_monthly_limit=True)
        self.assertEqual([p.status for p in result.result.postings], ["blocked_unavailable", "posted"])
        posting = result.result.postings[-1]
        self.assertEqual(result.request_kinds[posting.request.requested_at], "blackout_retry")
        self.assertEqual(posting.posting_date, date(2022, 6, 1))
        self.assertEqual(posting.request.requested_at, dt(date(2022, 6, 1), 9))
        self.assertEqual(posting.request.observed_at, request.observed_at)
        self.assertEqual(result.result.balances[1].c_shares, 10)

    def test_an_existing_request_can_be_delayed_across_a_valued_day(self):
        prices = quote_days("2022-05-24", "2022-05-25", "2022-05-26", "2022-06-01")
        source = signal("2022-05-25", 0)
        result = backtest(prices, prices, [source.request(dt(source.close_session, 17))],
                          processing_sessions=[day for day in prices if day.day != 26])
        self.assertEqual(result.postings[0].posting_date, date(2022, 6, 1))
        self.assertEqual(result.balances[2].date, date(2022, 5, 26))
        self.assertGreater(result.balances[2].c_shares, 0)

    def test_monthly_reset_retries_the_still_active_signal_only(self):
        pairs = quote_days("2026-01-02", "2026-01-09", "2026-01-12", "2026-01-16",
                           "2026-01-20", "2026-01-23", "2026-01-26", "2026-01-30", "2026-02-02",
                           "2026-02-03", "2026-02-06", "2026-02-09")
        dates = tuple(pairs)
        market = {day: dt(day) for day in pairs}
        weeks = (signal("2025-12-26", 0, False), signal("2026-01-09", 100),
                 signal("2026-01-16", 0), signal("2026-01-23", 100))

        def replay(entries, cap=True):
            return replay_fabian(entries, pairs, dates, dates, market, frozenset(),
                                 initial_value=Decimal(100), enforce_monthly_limit=cap)

        capped = replay(weeks)
        self.assertEqual([p.status for p in capped.result.postings],
                         ["posted", "posted", "rejected_monthly_limit", "posted"])
        retry = capped.result.postings[-1]
        self.assertEqual(retry.posting_date, date(2026, 2, 2))
        self.assertEqual(retry.unrestricted_used, 1)
        self.assertEqual(capped.request_kinds[retry.request.requested_at], "monthly_reset_retry")
        unlimited = replay(weeks, cap=False)
        self.assertEqual(unlimited.result.postings[-1].posting_date, date(2026, 1, 26))
        self.assertEqual(unlimited.result.postings[-1].unrestricted_used, 3)

        # A contrary signal before reset cancels the retry. One after reset cannot.
        contrary_before = replay(weeks + (signal("2026-01-30", 0),))
        self.assertEqual(contrary_before.result.postings[-1].status, "no_change")
        self.assertNotIn("monthly_reset_retry", contrary_before.request_kinds.values())
        contrary_after = replay(weeks + (signal("2026-02-06", 0),))
        self.assertEqual(contrary_after.result.postings[:-1], capped.result.postings)

    def test_early_close_still_misses_noon_and_posts_after_weekend(self):
        prices = quote_days("2025-11-26", "2025-11-28", "2025-12-01")
        close = date(2025, 11, 28)
        observed = dt(close, 13, 30)
        when = observed + timedelta(minutes=2)
        order = Reallocation(0, observed, when, when, close)
        result = backtest(prices, prices, [order])
        self.assertEqual(result.postings[0].posting_date, date(2025, 12, 1))

    def test_processing_without_a_valuation_is_rejected(self):
        prices = quote_days("2022-05-26", "2022-06-01")
        with self.assertRaisesRegex(ValueError, "valuation sessions"):
            backtest(prices, prices, processing_sessions=[date(2022, 5, 27)])


class DiagnosticsTests(unittest.TestCase):
    def test_loss_avoided_gain_missed_and_drawdown_duration(self):
        days = tuple(quote_days("2026-01-05", "2026-01-06", "2026-01-07", "2026-01-08"))
        prices = {day: SharePrices(Decimal(c), Decimal(g))
                  for day, c, g in zip(days, (10, 8, 10, 10), (10, 10, 9, 10))}
        result = backtest(prices, days, initial_value=Decimal(100), initial_c_percent=0)
        summary = diagnostics(result.balances, prices)
        self.assertAlmostEqual(summary["gross_defensive_losses_avoided"], 30)
        self.assertAlmostEqual(summary["gross_defensive_gains_missed"], 35)
        self.assertAlmostEqual(summary["max_drawdown"], -0.1)
        self.assertEqual(summary["longest_drawdown_calendar_days"], 2)
        self.assertIsNone(summary["sharpe_vs_g"])
        self.assertEqual(summary["average_c_exposure"], 0)
        verify_terminal_value(result, prices, 0)
        with self.assertRaises(ArithmeticError):
            # Terminal prices coincide by construction, so use the unrecovered prefix.
            verify_terminal_value(backtest(prices, days[:-1], initial_c_percent=0), prices, 100)


if __name__ == "__main__":
    unittest.main()
