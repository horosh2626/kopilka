import unittest
from datetime import date, timedelta
from decimal import Decimal

from kopilka.goal import DEPOSIT, DONE, IN_PROGRESS, INITIAL, WITHDRAWAL, Goal
from kopilka.validation import InputError


def make_goal(target="1000", balance="0", **kwargs):
    return Goal("Отпуск", Decimal(target), "Путешествия", Decimal(balance), **kwargs)


class GoalTest(unittest.TestCase):
    def test_new_goal(self):
        goal = make_goal()
        self.assertEqual(goal.balance, 0)
        self.assertEqual(goal.progress, 0)
        self.assertEqual(goal.status, IN_PROGRESS)
        self.assertEqual(goal.history, [])

    def test_deposit_and_withdraw_change_balance(self):
        goal = make_goal(balance="100")
        goal.deposit(Decimal("300"))
        goal.withdraw(Decimal("150"))
        self.assertEqual(goal.balance, 250)
        self.assertEqual(goal.progress, 25)
        self.assertEqual([op.kind for op in goal.history], [INITIAL, DEPOSIT, WITHDRAWAL])
        self.assertEqual([op.balance for op in goal.history], [100, 400, 250])

    def test_balance_cannot_exceed_target(self):
        goal = make_goal(balance="900")
        with self.assertRaises(InputError):
            goal.deposit(Decimal("100.01"))
        self.assertEqual(goal.balance, 900)
        with self.assertRaises(InputError):
            make_goal(balance="1001")

    def test_cannot_withdraw_more_than_balance(self):
        goal = make_goal(balance="100")
        with self.assertRaises(InputError):
            goal.withdraw(Decimal("100.01"))
        self.assertEqual(goal.balance, 100)

    def test_status_follows_balance(self):
        goal = make_goal()
        goal.deposit(Decimal("1000"))
        self.assertEqual(goal.status, DONE)
        with self.assertRaises(InputError):
            goal.deposit(Decimal("1"))
        goal.withdraw(Decimal("1"))
        self.assertEqual(goal.status, IN_PROGRESS)

    def test_goal_can_be_created_already_done(self):
        self.assertEqual(make_goal(balance="1000").status, DONE)

    def test_progress_is_rounded_down(self):
        self.assertEqual(make_goal(balance="999.99").progress, Decimal("99.9"))

    def test_operation_dates_go_forward(self):
        today = date.today()
        goal = make_goal(created=today - timedelta(days=10))
        goal.deposit(Decimal("10"), today - timedelta(days=5))
        with self.assertRaises(InputError):
            goal.deposit(Decimal("10"), today - timedelta(days=6))
        with self.assertRaises(InputError):
            goal.deposit(Decimal("10"), today + timedelta(days=1))
        self.assertEqual(goal.balance, 10)


if __name__ == "__main__":
    unittest.main()
