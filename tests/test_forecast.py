import unittest
from datetime import date, timedelta
from decimal import Decimal

from kopilka.forecast import suggest_date
from kopilka.goal import Goal
from kopilka.validation import InputError

START = date(2026, 9, 1)


def goal(*deposits, target="10000", balance="0"):
    """Цель с пополнениями вида (день от начала, сумма)."""
    result = Goal("Отпуск", Decimal(target), "Путешествия", Decimal(balance), START)
    for day, amount in deposits:
        result.deposit(Decimal(amount), START + timedelta(days=day))
    return result


class ForecastTest(unittest.TestCase):
    def test_regular_payments(self):
        # Осталось 7000, это 7 взносов по 1000 раз в 10 дней
        forecast = suggest_date(
            goal((0, "1000"), (10, "1000"), (20, "1000")), START + timedelta(days=20)
        )
        self.assertEqual((forecast.payment, forecast.interval), (1000, 10))
        self.assertEqual(forecast.payments_left, 7)
        self.assertEqual(forecast.day, START + timedelta(days=20 + 7 * 10))

    def test_initial_balance_is_not_a_payment(self):
        forecast = suggest_date(
            goal((10, "1000"), (20, "1000"), balance="5000"), START + timedelta(days=20)
        )
        self.assertEqual(forecast.payments_left, 3)
        self.assertEqual(forecast.day, START + timedelta(days=50))

    def test_missed_payment_moves_date(self):
        today = START + timedelta(days=60)
        forecast = suggest_date(goal((0, "4000"), (10, "4000")), today)
        self.assertEqual((forecast.payments_left, forecast.day), (1, today))

    def test_withdrawals_reduce_payment(self):
        item = goal((0, "2000"), (10, "2000"))
        item.withdraw(Decimal("2000"), START + timedelta(days=10))
        forecast = suggest_date(item, START + timedelta(days=10))
        self.assertEqual((forecast.payment, forecast.payments_left), (1000, 8))

    def test_not_enough_data(self):
        for item in (goal(), goal((0, "100")), goal((0, "100"), (0, "100"))):
            with self.subTest(history=item.history), self.assertRaises(InputError):
                suggest_date(item)

    def test_impossible_forecast(self):
        item = goal((0, "100"), (1, "100"))
        item.withdraw(Decimal("200"), START + timedelta(days=1))
        with self.assertRaises(InputError):
            suggest_date(item)
        with self.assertRaises(InputError):
            suggest_date(goal((0, "0.01"), (30, "0.01"), target="1000000000000"))
        with self.assertRaises(InputError):
            suggest_date(goal((0, "5000"), (1, "5000")))


if __name__ == "__main__":
    unittest.main()
