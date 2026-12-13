import unittest
from datetime import date
from decimal import Decimal

from kopilka.validation import (
    InputError,
    format_amount,
    format_percent,
    parse_amount,
    parse_date,
)


class ParseAmountTest(unittest.TestCase):
    def test_accepts_usual_notation(self):
        self.assertEqual(parse_amount("1500"), Decimal("1500.00"))
        self.assertEqual(parse_amount("1 500,50"), Decimal("1500.50"))
        self.assertEqual(parse_amount(" 0.01 "), Decimal("0.01"))

    def test_rejects_wrong_values(self):
        for text in ("", "сто", "0", "-5", "nan", "inf", "1e5", "10,123", "5 руб", "9" * 20):
            with self.subTest(text=text), self.assertRaises(InputError):
                parse_amount(text)


class ParseDateTest(unittest.TestCase):
    def test_accepts_date(self):
        self.assertEqual(parse_date("01.09.2027"), date(2027, 9, 1))

    def test_rejects_wrong_dates(self):
        for text in ("31.02.2027", "2027-09-01", "завтра", "01.09.27"):
            with self.subTest(text=text), self.assertRaises(InputError):
                parse_date(text)


class FormatTest(unittest.TestCase):
    def test_percent(self):
        self.assertEqual(format_percent(Decimal("33.3")), "33,3 %")
        self.assertEqual(format_percent(Decimal("50.0")), "50 %")
        self.assertEqual(format_percent(0), "0 %")

    def test_groups_thousands(self):
        self.assertEqual(format_amount(Decimal("1234567.5")), "1 234 567,50 руб.")


if __name__ == "__main__":
    unittest.main()
