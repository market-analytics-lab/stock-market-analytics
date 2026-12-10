from datetime import date, datetime, time
from decimal import Decimal
import unittest

from tsp_backtest.engine import EASTERN, Reallocation, SharePrices, backtest
from tsp_backtest.fabian import FabianWeek, replay_fabian
from tsp_backtest.graduated_fabian import allocation_marks, defensive_details, graduated_targets


def day(value):
    return date.fromisoformat(value)


def at(value):
    return datetime.combine(day(value), time(16, 31), EASTERN)


def signal(value, target, changed=True):
    when = at(value)
    return FabianWeek(day(value), when, when, when, Decimal(100), Decimal(100), target, changed)


def prices(rows):
    return {day(d): SharePrices(Decimal(c), Decimal(g)) for d, c, g in rows}


class GraduatedTests(unittest.TestCase):
    def test_preserves_original_signal_dates_directions_and_release_times(self):
        weekly = (signal("2025-12-26", 0, False), signal("2026-01-02", 100),
                  signal("2026-01-09", 0), signal("2026-01-16", 0, False))
        mapped = graduated_targets(weekly)
        self.assertEqual([w.target for w in mapped], [25, 100, 25, 25])
        self.assertEqual([(w.close_session, w.calculated_at, w.changed) for w in weekly],
                         [(w.close_session, w.calculated_at, w.changed) for w in mapped])

    def test_partial_initialization_drift_and_g_only_eligibility_at_posting(self):
        quotes = prices((("2026-01-05", 10, 10), ("2026-01-06", 20, 10),
                         ("2026-01-07", 5, 10), ("2026-01-08", 10, 10)))
        requests = [Reallocation(25, at(d), at(d), at(d), day(d))
                    for d in ("2026-01-05", "2026-01-06")]
        result = backtest(quotes, quotes, requests, initial_value=Decimal(100),
                          initial_c_percent=25, initial_unrestricted_used=2)
        self.assertEqual([p.status for p in result.postings], ["g_only", "rejected_monthly_limit"])
        marks = allocation_marks(result, quotes, 25)
        self.assertEqual(marks[0]["c_shares"], Decimal("2.5"))
        self.assertEqual(marks[0]["g_shares"], Decimal("7.5"))
        self.assertEqual(marks[1]["value"], 125)
        self.assertEqual(marks[1]["pre_posting_c_weight"], Decimal("0.4"))
        self.assertEqual(marks[1]["post_close_c_weight"], Decimal("0.25"))
        self.assertLess(marks[2]["pre_posting_c_weight"], Decimal("0.25"))
        self.assertEqual(marks[2]["c_shares"], marks[1]["c_shares"])

    def test_defensive_stint_uses_drift_and_measures_foregone_g_sleeve(self):
        quotes = prices((("2026-01-05", 10, 10), ("2026-01-06", 20, 10), ("2026-01-07", 30, 10)))
        order = Reallocation(100, at("2026-01-06"), at("2026-01-06"), at("2026-01-06"))
        result = backtest(quotes, quotes, [order], initial_value=Decimal(100), initial_c_percent=25)
        stints, stats = defensive_details("g", allocation_marks(result, quotes, 25), quotes)
        self.assertEqual(stints[0]["equity_effect_vs_g"], 50)
        self.assertEqual(stints[0]["opportunity_cost"], 150)
        self.assertTrue(stints[0]["initial_defensive"])
        self.assertFalse(stints[0]["whipsaw"])
        self.assertAlmostEqual(stats["defensive_average_c_exposure"], 0.325)

    def test_reconsideration_and_prefix_invariance(self):
        quotes = prices((("2026-01-05", 10, 10), ("2026-01-09", 10, 10), ("2026-01-12", 20, 10),
                         ("2026-01-16", 15, 10), ("2026-01-20", 18, 10), ("2026-01-23", 20, 10),
                         ("2026-01-26", 25, 10), ("2026-02-02", 30, 10)))
        weekly = graduated_targets((signal("2026-01-02", 0), signal("2026-01-09", 100),
                                    signal("2026-01-16", 0), signal("2026-01-23", 100)))

        def run(quote_set):
            dates = tuple(quote_set)
            return replay_fabian(weekly, quote_set, dates, dates, {d: datetime.combine(d, time(16), EASTERN)
                                                                 for d in dates}, frozenset(),
                                 initial_value=Decimal(100), enforce_monthly_limit=True).result

        full = run(quotes)
        self.assertEqual([p.status for p in full.postings],
                         ["posted", "posted", "rejected_monthly_limit", "posted"])
        self.assertEqual(full.postings[-1].posting_date, day("2026-02-02"))
        before = {d: q for d, q in quotes.items() if d < day("2026-02-02")}
        self.assertEqual(run(before).balances, full.balances[:-1])
        changed = quotes | {day("2026-02-02"): SharePrices(Decimal(90), Decimal(10))}
        self.assertEqual(run(changed).balances[:-1], full.balances[:-1])

    def test_extra_processing_lag_moves_eligibility_to_next_month(self):
        quotes = prices((("2026-01-28", 10, 10), ("2026-01-29", 11, 10), ("2026-01-30", 12, 10),
                         ("2026-02-02", 13, 10), ("2026-02-03", 14, 10)))
        when = at("2026-01-29")
        request = Reallocation(100, when, when, when, day("2026-01-29"))
        kwargs = {"initial_c_percent": 25, "initial_unrestricted_used": 2}
        ordinary = backtest(quotes, quotes, [request], **kwargs)
        delayed = backtest(quotes, quotes, [request], extra_posting_sessions=1, **kwargs)
        self.assertEqual(ordinary.postings[0].status, "rejected_monthly_limit")
        self.assertEqual(delayed.postings[0].posting_date, day("2026-02-02"))
        self.assertEqual(delayed.postings[0].unrestricted_used, 1)
