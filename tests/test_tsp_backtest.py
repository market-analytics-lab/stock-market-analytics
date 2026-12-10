from datetime import date, datetime
from decimal import Decimal, localcontext
import json
from pathlib import Path
import subprocess
import sys
import unittest

from tsp_backtest import Reallocation, SharePrices, backtest


def day(value: str) -> date:
    return date.fromisoformat(value)


def order(target: int, timestamp: str, close: str | None = None) -> Reallocation:
    instant = datetime.fromisoformat(timestamp)
    return Reallocation(target, instant, instant, instant, day(close) if close else None)


def quotes(rows: dict[str, tuple[str, str]]) -> dict[date, SharePrices]:
    return {day(key): SharePrices(Decimal(c), Decimal(g)) for key, (c, g) in rows.items()}


def flat_prices(*dates: str) -> dict[date, SharePrices]:
    return quotes({key: ("10", "10") for key in dates})


class PortfolioTests(unittest.TestCase):
    def test_cli_compounds_binary_and_graduated_allocations(self):
        fixture = Path(__file__).parent / "fixtures" / "tsp"
        completed = subprocess.run(
            [sys.executable, "-m", "tsp_backtest", "replay",
             "--prices", str(fixture / "prices.csv"),
             "--calendar", str(fixture / "sessions.csv"),
             "--requests", str(fixture / "requests.csv"), "--initial-value", "1000"],
            check=True, capture_output=True, text=True,
        )
        result = json.loads(completed.stdout)
        # Start 100 C shares. Jan 29: 100 * 12 = 1200, then buy 25 C and 90 G.
        # Jan 30: 25 * 8 + 90 * 11 = 1190. Feb 2: 25 * 10 + 90 * 10 = 1150.
        # Feb 2 posts 100% G (115 shares). Feb 3: 115 * 11 = 1265.
        self.assertEqual([Decimal(row["value"]) for row in result["balances"]],
                         [1000, 1200, 1190, 1150, 1265])
        self.assertEqual([row["posting_date"] for row in result["postings"]],
                         ["2026-01-29", "2026-02-02"])
        self.assertEqual(Decimal(result["total_return"]), Decimal("0.265"))
        self.assertIsNone(result["balances"][0]["daily_return"])
        self.assertEqual(Decimal(result["balances"][1]["daily_return"]), Decimal("0.2"))
        self.assertEqual(Decimal(result["balances"][-1]["daily_return"]), Decimal("0.1"))

    def test_binary_reentry_earns_c_returns_only_after_posting(self):
        prices = quotes({
            "2026-03-02": ("10", "10"), "2026-03-03": ("9", "11"),
            "2026-03-04": ("12", "15"), "2026-03-05": ("6", "16"),
        })
        requests = [
            order(0, "2026-03-02T16:00:00-05:00", "2026-03-02"),
            order(100, "2026-03-03T16:00:00-05:00", "2026-03-03"),
        ]
        result = backtest(prices, prices, requests, initial_value=Decimal("1100"))
        # 110 C -> $990 -> 90 G -> $1350 -> 112.5 C -> $675.
        self.assertEqual([row.value for row in result.balances], [1100, 990, 1350, 675])
        self.assertEqual([row.c_shares for row in result.balances],
                         [110, 0, Decimal("112.5"), Decimal("112.5")])

    def test_future_price_mutations_leave_prior_decisions_and_values_unchanged(self):
        prices = quotes({
            "2026-04-01": ("10", "10"), "2026-04-02": ("12", "10"),
            "2026-04-06": ("6", "11"), "2026-04-07": ("9", "12"),
        })
        requests = [
            order(50, "2026-04-01T16:00:00-04:00", "2026-04-01"),
            order(100, "2026-04-02T16:00:00-04:00", "2026-04-02"),
        ]
        original = backtest(prices, prices, requests)
        changed = prices | {day("2026-04-06"): SharePrices(Decimal(99), Decimal(20))}
        mutated = backtest(changed, prices, requests)
        self.assertEqual(original.balances[:2], mutated.balances[:2])
        self.assertEqual(original.postings[0], mutated.postings[0])
        self.assertEqual(original.postings[1].scheduled_date, mutated.postings[1].scheduled_date)
        self.assertNotEqual(original.balances[-1].value, mutated.balances[-1].value)

    def test_decimal_context_does_not_change_replay(self):
        prices = quotes({"2026-01-02": ("7", "11"), "2026-01-05": ("13", "17")})
        normal = backtest(prices, prices, initial_c_percent=50)
        with localcontext() as context:
            context.prec = 3
            self.assertEqual(normal, backtest(prices, prices, initial_c_percent=50))
            self.assertEqual(normal.total_return, backtest(prices, prices, initial_c_percent=50).total_return)


class TransferTests(unittest.TestCase):
    def test_two_unrestricted_slots_then_repeat_g_only_and_reset(self):
        prices = flat_prices(
            "2026-01-26", "2026-01-27", "2026-01-28", "2026-01-29", "2026-01-30",
            "2026-02-02", "2026-02-03", "2026-02-04",
        )
        requests = [
            order(70, "2026-01-27T11:00:00-05:00"),  # A move into G still consumes slot one.
            order(90, "2026-01-28T11:00:00-05:00"),
            order(95, "2026-01-29T11:00:00-05:00"),
            order(50, "2026-01-30T11:00:00-05:00"),
            order(90, "2026-01-30T12:00:00-05:00"),  # Rolls to February.
            order(65, "2026-02-03T11:00:00-05:00"),
            order(0, "2026-02-04T11:00:00-05:00"),
        ]
        result = backtest(prices, prices, reversed(requests))
        self.assertEqual([p.status for p in result.postings],
                         ["posted", "posted", "rejected_monthly_limit", "g_only",
                          "posted", "posted", "g_only"])
        self.assertEqual([p.unrestricted_used for p in result.postings], [1, 2, 2, 2, 1, 2, 2])
        self.assertEqual(result.postings[4].posting_date, day("2026-02-02"))
        self.assertIsNone(result.postings[2].posting_date)
        self.assertEqual(result.total_return, 0)

    def test_g_only_compares_to_drifted_holdings_at_posting(self):
        prices = quotes({
            "2026-01-05": ("10", "10"), "2026-01-06": ("5", "10"),
            "2026-01-07": ("20", "10"), "2026-01-08": ("20", "10"),
        })
        requests = [
            order(40, "2026-01-06T11:00:00-05:00"),
            order(50, "2026-01-07T11:00:00-05:00"),
            order(0, "2026-01-08T11:00:00-05:00"),
        ]
        result = backtest(prices, prices, requests, initial_c_percent=50, initial_unrestricted_used=2)
        self.assertEqual([p.status for p in result.postings],
                         ["rejected_monthly_limit", "g_only", "g_only"])
        self.assertEqual([p.unrestricted_used for p in result.postings], [2, 2, 2])

    def test_cutoff_dst_exact_noon_and_holiday_weekend(self):
        prices = flat_prices("2026-07-01", "2026-07-02", "2026-07-06", "2026-07-07")
        cases = {
            "2026-07-02T15:59:59+00:00": "2026-07-02",
            "2026-07-02T16:00:00+00:00": "2026-07-06",
            "2026-07-03T10:00:00-04:00": "2026-07-06",
            "2026-07-04T10:00:00-04:00": "2026-07-06",
            "2026-07-06T12:00:01-04:00": "2026-07-07",
        }
        for timestamp, expected in cases.items():
            with self.subTest(timestamp=timestamp):
                single = backtest(prices, prices, [order(0, timestamp)])
                self.assertEqual(single.postings[0].posting_date, day(expected))
        winter = flat_prices("2026-01-06", "2026-01-07", "2026-01-08")
        for timestamp, expected in [
            ("2026-01-07T16:59:59Z", "2026-01-07"), ("2026-01-07T17:00:00Z", "2026-01-08")
        ]:
            single = backtest(winter, winter, [order(0, timestamp)])
            self.assertEqual(single.postings[0].posting_date, day(expected))

    def test_year_end_count_is_by_posting_month_in_eastern_time(self):
        prices = flat_prices("2026-12-30", "2026-12-31", "2027-01-04")
        requests = [
            order(100, "2026-12-31T16:59:59Z"),  # Before noon Eastern in December.
            order(100, "2027-01-01T00:59:00Z"),  # Still December Eastern, after cutoff.
        ]
        result = backtest(prices, prices, requests, initial_c_percent=50, initial_unrestricted_used=2)
        self.assertEqual([p.status for p in result.postings], ["rejected_monthly_limit", "posted"])
        self.assertEqual([p.unrestricted_used for p in result.postings], [2, 1])
        self.assertEqual(result.postings[1].posting_date, day("2027-01-04"))

    def test_no_op_replacement_and_end_of_window_do_not_consume_slots(self):
        prices = flat_prices("2026-02-02", "2026-02-03", "2026-02-04")
        requests = [
            order(0, "2026-02-02T17:00:00-05:00"),
            order(100, "2026-02-03T11:00:00-05:00"),
            order(20, "2026-02-04T11:00:00-05:00"),
            order(0, "2026-02-04T12:00:00-05:00"),
        ]
        result = backtest(prices, prices, requests)
        self.assertEqual([p.status for p in result.postings],
                         ["superseded", "no_change", "posted", "outside_window"])
        self.assertEqual([p.unrestricted_used for p in result.postings], [None, 0, 1, None])

    def test_missing_quote_is_not_treated_as_a_holiday(self):
        prices = flat_prices("2026-02-02", "2026-02-04")
        with self.assertRaisesRegex(ValueError, "Missing paired C/G prices.*2026-02-03"):
            backtest(prices, [day("2026-02-02"), day("2026-02-03"), day("2026-02-04")])

    def test_calendar_cannot_silently_skip_a_quoted_day(self):
        prices = flat_prices("2026-02-02", "2026-02-03", "2026-02-04")
        with self.assertRaisesRegex(ValueError, "Price dates absent.*2026-02-03"):
            backtest(prices, [day("2026-02-02"), day("2026-02-04")])

    def test_rejects_invalid_timing_inputs(self):
        with self.assertRaisesRegex(ValueError, "time zone"):
            order(0, "2026-01-27T11:00:00")
        with self.assertRaisesRegex(ValueError, "Closing input"):
            order(0, "2026-01-27T11:00:00-05:00", "2026-01-27")
        with self.assertRaisesRegex(ValueError, "observation <= calculation <= request"):
            available = datetime.fromisoformat("2026-01-27T16:00:00-05:00")
            early = datetime.fromisoformat("2026-01-27T11:00:00-05:00")
            Reallocation(0, available, available, early, day("2026-01-27"))
        with self.assertRaisesRegex(ValueError, "whole number"):
            order(25.5, "2026-01-27T16:00:00-05:00")

    def test_rejects_ambiguous_calendar_and_duplicate_requests(self):
        prices = flat_prices("2026-02-02", "2026-02-03")
        for sessions in [[], list(reversed(prices)), [day("2026-02-02")] * 2]:
            with self.assertRaisesRegex(ValueError, "unique and increasing"):
                backtest(prices, sessions)
        with self.assertRaisesRegex(ValueError, "weekends"):
            backtest(prices, [day("2026-02-07")])
        with self.assertRaisesRegex(ValueError, "timestamps must be distinct"):
            backtest(prices, prices, [
                order(0, "2026-02-03T11:00:00-05:00"),
                order(60, "2026-02-03T16:00:00Z"),
            ])


if __name__ == "__main__":
    unittest.main()
