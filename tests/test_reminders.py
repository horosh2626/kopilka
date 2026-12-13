import unittest
from datetime import date, timedelta
from decimal import Decimal

from kopilka.goal import Goal
from kopilka.reminders import all_reminders, format_days, reminder_for

TODAY = date(2026, 12, 1)


def goal(days_left, name="Отпуск", balance="0"):
    deadline = None if days_left is None else TODAY + timedelta(days=days_left)
    return Goal(name, Decimal("1000"), "Работа", Decimal(balance), TODAY, deadline)


class ReminderTest(unittest.TestCase):
    def test_soon(self):
        text = reminder_for(goal(3), TODAY)
        self.assertIn("3 дня", text)
        self.assertIn("по 333,34 руб. в день", text)
        self.assertIsNotNone(reminder_for(goal(7), TODAY))

    def test_today_and_overdue(self):
        self.assertIn("истекает сегодня", reminder_for(goal(0), TODAY))
        self.assertIn("истёк 30.11.2026", reminder_for(goal(-1), TODAY))

    def test_nothing_to_remind(self):
        self.assertIsNone(reminder_for(goal(None), TODAY))
        self.assertIsNone(reminder_for(goal(8), TODAY))
        self.assertIsNone(reminder_for(goal(-1, balance="1000"), TODAY))

    def test_urgent_goals_go_first(self):
        texts = all_reminders([goal(5, "А"), goal(None, "Б"), goal(1, "В")], TODAY)
        self.assertEqual(len(texts), 2)
        self.assertIn("«В»", texts[0])

    def test_days_wording(self):
        self.assertEqual(
            [format_days(n) for n in (1, 2, 5, 11, 12, 21, 111)],
            ["1 день", "2 дня", "5 дней", "11 дней", "12 дней", "21 день", "111 дней"],
        )


if __name__ == "__main__":
    unittest.main()
