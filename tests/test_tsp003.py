from datetime import date, datetime, time, timedelta
from decimal import Decimal
import unittest

from tsp_backtest import SharePrices
from tsp_backtest.daily_fabian import DailyFabian, daily_reentry_targets
from tsp_backtest.engine import EASTERN
from tsp_backtest.fabian import FabianWeek, replay_fabian, weekly_targets
from tsp_backtest.tsp003_analysis import reentry_attribution, reentry_totals


def at(day, hour=16, minute=0):
    return datetime.combine(day, time(hour, minute), EASTERN)


def fixture(tail, *, first_close=100, early_day=None):
    first = date(2024, 1, 5)
    prices = {first + timedelta(weeks=i): Decimal(100) for i in range(39)}
    prices[first] = Decimal(first_close)
    prices[max(prices)] = Decimal(90)
    prices.update({date.fromisoformat(day): Decimal(value) for day, value in tail})
    schedule = {day: at(day, 13 if day.isoformat() == early_day else 16) for day in prices}
    return schedule, prices


def market_signal(day, action):
    session = date.fromisoformat(day)
    target = 0 if action == "weekly_exit" else 100
    return DailyFabian(session, at(session), at(session, 16, 30), at(session, 16, 31),
                       Decimal(100), Decimal(98), session - timedelta(days=1),
                       None, False, True, True, False, target, action)


def books(*days):
    return {date.fromisoformat(day): SharePrices(Decimal(10 + i), Decimal(10))
            for i, day in enumerate(days)}


class ObservationTests(unittest.TestCase):
    def test_earlier_reentry_and_renewed_weekly_exit_after_false_recovery(self):
        market, prices = fixture([("2024-09-30", 98), ("2024-10-01", 101),
                                  ("2024-10-02", 103), ("2024-10-04", 90)])
        end = at(date(2024, 10, 4), 17)
        rows = daily_reentry_targets(market, prices, end)
        self.assertEqual([row.action for row in rows],
                         ["initialize", "hold", "daily_reentry", "hold", "weekly_exit"])
        self.assertEqual(rows[2].target, 100)
        self.assertEqual(rows[2].sma_source_session, date(2024, 9, 27))
        self.assertEqual(rows[-1].target, 0)
        self.assertFalse(weekly_targets(market, prices, end)[-1].changed)

    def test_weekly_exit_overrides_conflicting_daily_cross_and_blocks_stale_followup(self):
        market, prices = fixture(
            [("2024-09-30", 98), ("2024-10-01", 101), ("2024-10-03", 98),
             ("2024-10-04", 99), ("2024-10-07", 101), ("2024-10-11", 102)],
            first_close=50,
        )
        rows = daily_reentry_targets(market, prices, at(date(2024, 10, 11), 17))
        exit_day, next_day, fallback = rows[-3:]
        self.assertTrue(exit_day.fresh_cross)
        self.assertTrue(exit_day.weekly_veto)
        self.assertLess(exit_day.observation_sma, exit_day.close)
        self.assertGreater(exit_day.completed_week_sma, exit_day.close)
        self.assertEqual(exit_day.action, "weekly_exit")
        self.assertEqual(next_day.observation_sma, exit_day.completed_week_sma)
        self.assertEqual(next_day.sma_source_session, exit_day.close_session)
        self.assertTrue(next_day.above_observation_sma)
        self.assertFalse(next_day.fresh_cross)
        self.assertEqual(next_day.target, 0)
        self.assertEqual(fallback.action, "weekly_reentry")

    def test_below_weekly_close_vetoes_cross_even_when_already_defensive(self):
        market, prices = fixture([("2024-09-30", 98), ("2024-10-04", 99)], first_close=50)
        decision = daily_reentry_targets(market, prices, at(date(2024, 10, 4), 17))[-1]
        self.assertTrue(decision.fresh_cross)
        self.assertTrue(decision.weekly_veto)
        self.assertFalse(decision.changed)
        self.assertEqual(decision.target, 0)

    def test_equality_is_a_valid_crossing_anchor_but_is_not_a_buy(self):
        market, prices = fixture([("2024-09-30", 100), ("2024-10-01", 101), ("2024-10-04", 102)],
                                 first_close=110)
        rows = daily_reentry_targets(market, prices, at(date(2024, 10, 4), 17))
        self.assertEqual(rows[1].close, rows[1].observation_sma)
        self.assertFalse(rows[1].above_observation_sma)
        self.assertEqual(rows[1].action, "hold")
        self.assertEqual(rows[2].action, "daily_reentry")

    def test_holiday_shortened_week_uses_early_close_and_weekly_fallback_first(self):
        market, prices = fixture([("2025-07-02", 98), ("2025-07-03", 103),
                                  ("2025-07-07", 100)], early_day="2025-07-03")
        # July 4 was a Friday exchange holiday after an early Thursday close.
        thursday = date(2025, 7, 3)
        before = daily_reentry_targets(market, prices, at(thursday, 13, 30))
        after = daily_reentry_targets(market, prices, at(thursday, 13, 31))
        self.assertLess(before[-1].close_session, thursday)
        self.assertEqual(after[-1].close_session, thursday)
        self.assertEqual(after[-1].observed_at, at(thursday, 13, 30))
        self.assertTrue(after[-1].fresh_cross)
        self.assertEqual(after[-1].action, "weekly_reentry")

    def test_daily_observation_cannot_be_skipped_during_an_incomplete_week(self):
        market, prices = fixture([("2024-09-30", 98), ("2024-10-01", 101), ("2024-10-04", 102)])
        missing = date(2024, 9, 30)
        del prices[missing]
        with self.assertRaisesRegex(ValueError, f"daily SPX observation: {missing}"):
            daily_reentry_targets(market, prices, at(date(2024, 10, 1), 17))

    def test_withheld_or_perturbed_later_data_cannot_change_the_prefix(self):
        market, prices = fixture([("2024-09-30", 98), ("2024-10-01", 101),
                                  ("2024-10-04", 101), ("2024-10-07", 100)])
        friday = date(2024, 10, 4)
        monday = date(2024, 10, 7)
        prefix = daily_reentry_targets(market, prices, at(friday, 17))
        amended = prices | {monday: Decimal(500)}
        self.assertEqual(prefix, daily_reentry_targets(market, amended, at(monday, 17))[:-1])
        del amended[monday]
        self.assertEqual(prefix, daily_reentry_targets(market, amended, at(friday, 17)))
        changed = prices | {friday: Decimal(40)}
        self.assertEqual(prefix[:-1], daily_reentry_targets(market, changed, at(friday, 17))[:-1])


class PostingTests(unittest.TestCase):
    def test_daily_cap_rejection_is_reconsidered_and_earlier_slot_is_traced(self):
        prices = books("2026-04-06", "2026-04-08", "2026-04-15", "2026-04-22",
                       "2026-04-27", "2026-05-01", "2026-05-04")
        dates = tuple(prices)
        market = {day: at(day) for day in dates}
        seed = market_signal("2026-04-03", "weekly_exit")
        daily = (seed, market_signal("2026-04-07", "daily_reentry"),
                 market_signal("2026-04-14", "weekly_exit"),
                 market_signal("2026-04-21", "daily_reentry"))
        weekly_reentry = market_signal("2026-04-24", "weekly_reentry")
        weekly = tuple(
            FabianWeek(item.close_session, item.close_at, item.observed_at, item.calculated_at,
                       item.close, Decimal(99), item.target, item.changed)
            for item in (seed, weekly_reentry)
        )

        def replay(series, cap):
            return replay_fabian(series, prices, dates, dates, market, frozenset(),
                                 initial_value=Decimal(100), enforce_monthly_limit=cap).result

        base = replay(weekly, True)
        capped = replay(daily, True)
        self.assertEqual([p.status for p in capped.postings],
                         ["posted", "posted", "rejected_monthly_limit", "posted"])
        self.assertEqual(capped.postings[-1].posting_date, date(2026, 5, 1))
        self.assertEqual(replay(daily, False).postings[-1].posting_date, date(2026, 4, 22))
        rows = reentry_attribution("constrained", weekly, daily, base, capped, dates, market)
        first = rows[0]
        self.assertTrue(first["accelerated"])
        self.assertTrue(first["unsuccessful"])
        self.assertTrue(first["uses_unrestricted_slot"])
        self.assertEqual(first["later_same_month_cap_conflicts"], "2026-04-22")
        self.assertEqual(first["extra_exposure_through"], date(2026, 4, 15))
        self.assertGreater(first["incremental_extra_window_return"], 0)
        self.assertEqual(reentry_totals(rows)["later_cap_conflicts"], ["2026-04-22"])

    def test_blackout_retry_is_reconsidered_and_new_exit_invalidates_it(self):
        prices = books("2022-05-25", "2022-05-26", "2022-06-01", "2022-06-02")
        dates = tuple(prices)
        processing = tuple(d for d in dates if d.day != 26)
        market = {day: at(day) for day in dates}
        seed = market_signal("2022-05-20", "weekly_exit")
        entry = market_signal("2022-05-26", "daily_reentry")
        unavailable = frozenset(date(2022, 5, d) for d in range(26, 32))

        def replay(series):
            return replay_fabian(series, prices, dates, processing, market, unavailable,
                                 initial_value=Decimal(100), enforce_monthly_limit=True)

        fresh = replay((seed, entry))
        self.assertEqual([p.status for p in fresh.result.postings], ["blocked_unavailable", "posted"])
        self.assertEqual(fresh.result.postings[-1].posting_date, date(2022, 6, 1))
        canceled = replay((seed, entry, market_signal("2022-05-27", "weekly_exit")))
        self.assertEqual([p.status for p in canceled.result.postings],
                         ["blocked_unavailable", "blocked_unavailable", "no_change"])
        self.assertEqual(canceled.result.postings[-1].request.target_c_percent, 0)

    def test_new_weekly_exit_supersedes_an_earlier_daily_entry_for_the_same_posting(self):
        prices = books("2022-11-09", "2022-11-10", "2022-11-14")
        dates = tuple(prices)
        market = {day: at(day) for day in dates}
        rows = (market_signal("2022-11-04", "weekly_exit"),
                market_signal("2022-11-10", "daily_reentry"),
                market_signal("2022-11-11", "weekly_exit"))
        result = replay_fabian(rows, prices, dates, dates, market, frozenset(),
                               initial_value=Decimal(100), enforce_monthly_limit=True).result
        self.assertEqual([p.status for p in result.postings], ["superseded", "no_change"])
        self.assertTrue(all(mark.c_shares == 0 for mark in result.balances))


if __name__ == "__main__":
    unittest.main()
