from dataclasses import replace
from datetime import date, datetime, time, timedelta
from decimal import Decimal
import unittest

from tsp_backtest import SharePrices, backtest
from tsp_backtest.engine import EASTERN
from tsp_backtest.fabian import FabianWeek, replay_fabian, weekly_targets
from tsp_backtest.tsp002_analysis import defensive_trips, exit_attribution, paired_bootstrap, trip_totals


def at(day, hour=16):
    return datetime.combine(day, time(hour), EASTERN)


def weekly_inputs(tail, initial_close=101):
    begin = date(2024, 1, 5)
    values = [100] * 38 + [initial_close, *tail]
    days = [begin + timedelta(weeks=i) for i in range(len(values))]
    sessions = {day: at(day) for day in days}
    closes = {day: Decimal(value) for day, value in zip(days, values)}
    return sessions, closes, days


def calc(tail, confirm=2, initial_close=101):
    sessions, closes, days = weekly_inputs(tail, initial_close)
    return weekly_targets(sessions, closes, at(days[-1], 17), exit_confirmations=confirm)


def signal(day, target, changed=True):
    session = date.fromisoformat(day)
    close = at(session)
    return FabianWeek(session, close, close + timedelta(minutes=30),
                      close + timedelta(minutes=31), Decimal(100), Decimal(100), target, changed)


def flat_quotes(days):
    return {date.fromisoformat(day): SharePrices(Decimal(10), Decimal(10)) for day in days}


class ConfirmationTests(unittest.TestCase):
    def test_one_below_then_recovery_keeps_c(self):
        rows = calc([99, 101])
        self.assertEqual([row.target for row in rows], [100, 100, 100])
        self.assertEqual([row.changed for row in rows], [False, False, False])

    def test_two_below_confirm_exit_and_one_above_reenters(self):
        rows = calc([99, 98, 103])
        self.assertEqual([row.target for row in rows], [100, 100, 0, 100])
        self.assertEqual([row.changed for row in rows], [False, False, True, True])

    def test_at_or_above_sma_resets_count_and_equality_keeps_target(self):
        rows = calc([99, 100, 99, 98, 100])
        self.assertEqual(rows[2].close, rows[2].sma)
        self.assertEqual([row.below_streak for row in rows[:5]], [0, 1, 0, 1, 2])
        self.assertEqual([row.target for row in rows[:5]], [100, 100, 100, 100, 0])
        defensive = calc([98, 98, 100], initial_close=104)
        self.assertTrue(defensive[-2].changed)
        self.assertEqual(defensive[-1].close, defensive[-1].sma)
        self.assertEqual(defensive[-1].below_streak, 0)
        self.assertEqual(defensive[-1].target, 0)
        self.assertFalse(defensive[-1].changed)

    def test_holiday_shortened_week_completes_at_thursday_early_close(self):
        sessions, closes, days = weekly_inputs([99, 98])
        friday = days[-1]
        thursday = friday - timedelta(days=1)
        sessions[thursday] = at(thursday, 13)
        del sessions[friday]
        closes[thursday] = closes.pop(friday)
        before = weekly_targets(sessions, closes, at(thursday, 13), exit_confirmations=2)
        after = weekly_targets(sessions, closes, at(thursday, 14), exit_confirmations=2)
        self.assertEqual(before[-1].target, 100)
        self.assertEqual(after[-1].target, 0)
        self.assertEqual(after[-1].close_session, thursday)

    def test_missing_expected_final_close_does_not_confirm_an_exit(self):
        sessions, closes, days = weekly_inputs([99, 98])
        del closes[days[-1]]
        with self.assertRaisesRegex(ValueError, str(days[-1])):
            weekly_targets(sessions, closes, at(days[-1], 17), exit_confirmations=2)

    def test_prefix_invariant_to_changing_or_withholding_future_closes(self):
        sessions, closes, days = weekly_inputs([99, 98, 102, 90])
        cutoff = at(days[-2], 17)
        original = weekly_targets(sessions, closes, at(days[-1], 17), exit_confirmations=2)
        prefix = {day: close for day, close in closes.items() if day <= days[-2]}
        self.assertEqual(weekly_targets(sessions, prefix, cutoff, exit_confirmations=2), original[:-1])
        changed = closes | {days[-1]: Decimal(500)}
        updated = weekly_targets(sessions, changed, at(days[-1], 17), exit_confirmations=2)
        self.assertEqual(original[:-1], updated[:-1])
        self.assertNotEqual(original[-1], updated[-1])

    def test_one_week_matches_original_default(self):
        sessions, closes, days = weekly_inputs([99, 100, 101, 98, 102])
        expected = weekly_targets(sessions, closes, at(days[-1], 17))
        self.assertEqual(expected, calc([99, 100, 101, 98, 102], confirm=1))
        self.assertEqual([row.changed for row in expected], [False, True, False, True, True, True])
        self.assertEqual([row.target for row in expected], [100, 0, 0, 100, 0, 100])


class ExecutionAndAnalysisTests(unittest.TestCase):
    def test_unconfirmed_below_week_does_not_invalidate_rejected_reentry(self):
        prices = flat_quotes(("2026-01-02", "2026-01-12", "2026-01-20", "2026-01-26", "2026-02-02"))
        dates = tuple(prices)
        market = {day: at(day) for day in dates}
        rows = (
            signal("2025-12-26", 0, False), signal("2026-01-09", 100),
            signal("2026-01-16", 0), signal("2026-01-23", 100),
            replace(signal("2026-01-30", 100, False), below_streak=1),
        )

        def replay(weeks):
            return replay_fabian(weeks, prices, dates, dates, market, frozenset(),
                                 initial_value=Decimal(100), enforce_monthly_limit=True)

        result = replay(rows)
        self.assertEqual([p.status for p in result.result.postings],
                         ["posted", "posted", "rejected_monthly_limit", "posted"])
        self.assertEqual(result.request_kinds[result.result.postings[-1].request.requested_at],
                         "monthly_reset_retry")
        self.assertEqual(result.result.postings[-1].posting_date, date(2026, 2, 2))
        confirmed = replay(rows[:-1] + (replace(rows[-1], target=0, changed=True, below_streak=2),))
        self.assertEqual(confirmed.result.postings[-1].status, "no_change")
        self.assertNotIn("monthly_reset_retry", confirmed.request_kinds.values())

    def test_posting_based_whipsaw_cost_and_exit_attribution(self):
        days = tuple(date.fromisoformat(d) for d in (
            "2026-01-02", "2026-01-09", "2026-01-12", "2026-01-16", "2026-01-20", "2026-01-23",
        ))
        prices = {day: SharePrices(Decimal(c), Decimal(10))
                  for day, c in zip(days, (10, 10, 10, 11, 12, 12))}
        old_weeks = (signal("2026-01-09", 0), signal("2026-01-16", 100))
        originals = [row.request(at(row.close_session, 17)) for row in old_weeks]
        orig = backtest(prices, days, originals, initial_value=Decimal(100))
        alt = backtest(prices, days, initial_value=Decimal(100))
        trips = defensive_trips("original", orig, prices)
        self.assertEqual(trips[0]["calendar_days"], 8)
        self.assertEqual(trip_totals(trips)["whipsaw_cost"], 20)
        rows, total = exit_attribution("capped", old_weeks, (), orig, alt, days)
        self.assertEqual(rows[0]["classification"], "prevented")
        self.assertEqual(rows[0]["experimental_direct_return"], 0.2)
        self.assertEqual(rows[0]["original_direct_return"], 0)
        self.assertAlmostEqual(rows[0]["episode_paired_log_difference"], total["paired_log_difference"])

    def test_paired_bootstrap_has_zero_interval_for_identical_paths(self):
        prices = {date(2025, 1, 1) + timedelta(days=i): SharePrices(Decimal(10 + i), Decimal(10))
                  for i in range(100)
                  if (date(2025, 1, 1) + timedelta(days=i)).weekday() < 5}
        baseline = backtest(prices, prices)
        bootstrap = paired_bootstrap(baseline, baseline)
        self.assertEqual(bootstrap["percentile_2_5"], 0)
        self.assertEqual(bootstrap["percentile_97_5"], 0)
        self.assertEqual(bootstrap["fraction_above_zero"], 0)


if __name__ == "__main__":
    unittest.main()
