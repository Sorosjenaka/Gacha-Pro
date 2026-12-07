import unittest
from datetime import date

from trialguard.core import (
    Account,
    add_months,
    parse_date,
    parse_warn_days,
    sort_accounts,
)


class AddMonthsTest(unittest.TestCase):
    def test_simple(self):
        self.assertEqual(add_months(date(2026, 12, 7), 6), date(2027, 6, 7))

    def test_clamps_day(self):
        self.assertEqual(add_months(date(2026, 1, 31), 1), date(2026, 2, 28))
        self.assertEqual(add_months(date(2024, 1, 31), 1), date(2024, 2, 29))

    def test_cross_year(self):
        self.assertEqual(add_months(date(2026, 11, 30), 3), date(2027, 2, 28))

    def test_zero(self):
        self.assertEqual(add_months(date(2026, 5, 5), 0), date(2026, 5, 5))

    def test_negative_rejected(self):
        with self.assertRaises(ValueError):
            add_months(date(2026, 5, 5), -1)


class WarnDaysTest(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(parse_warn_days("7,3,1"), (7, 3, 1))

    def test_dedup_and_sort(self):
        self.assertEqual(parse_warn_days("1,7,7,3"), (7, 3, 1))

    def test_empty_rejected(self):
        with self.assertRaises(ValueError):
            parse_warn_days("")


class AccountTest(unittest.TestCase):
    def make(self, **kw):
        base = dict(email="a@example.com", start="2026-12-07", months=6)
        base.update(kw)
        return Account(**base)

    def test_end_date(self):
        self.assertEqual(self.make().end_date, date(2027, 6, 7))

    def test_days_left(self):
        a = self.make()
        self.assertEqual(a.days_left(date(2027, 6, 1)), 6)

    def test_status_active(self):
        a = self.make()
        self.assertEqual(a.status(date(2027, 1, 1)), "active")

    def test_status_ending(self):
        a = self.make()
        self.assertEqual(a.status(date(2027, 6, 3)), "ending")

    def test_status_expired(self):
        a = self.make()
        self.assertEqual(a.status(date(2027, 6, 8)), "expired")

    def test_status_canceled(self):
        a = self.make(canceled=True)
        self.assertEqual(a.status(date(2027, 1, 1)), "canceled")

    def test_due_only_on_warn_day(self):
        a = self.make()
        self.assertTrue(a.is_due(date(2027, 5, 31), (7, 3, 1)))
        self.assertFalse(a.is_due(date(2027, 5, 30), (7, 3, 1)))

    def test_canceled_never_due(self):
        a = self.make(canceled=True)
        self.assertFalse(a.is_due(date(2027, 5, 31), (7, 3, 1)))

    def test_invalid_email(self):
        with self.assertRaises(ValueError):
            self.make(email="nope")

    def test_invalid_months(self):
        with self.assertRaises(ValueError):
            self.make(months=0)

    def test_roundtrip(self):
        a = self.make(price=309000, notes="x")
        b = Account.from_dict(a.to_dict())
        self.assertEqual(b.to_dict(), a.to_dict())

    def test_sort(self):
        a = self.make(email="b@example.com", months=3)
        b = self.make(email="a@example.com", months=12)
        # sorted by end date: 3 months ends before 12 months
        self.assertEqual([x.email for x in sort_accounts([a, b])],
                         ["b@example.com", "a@example.com"])


class ParseDateTest(unittest.TestCase):
    def test_iso(self):
        self.assertEqual(parse_date(" 2026-12-07 "), date(2026, 12, 7))

    def test_bad(self):
        with self.assertRaises(ValueError):
            parse_date("07-12-2026")


if __name__ == "__main__":
    unittest.main()
