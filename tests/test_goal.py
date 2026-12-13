import unittest
from datetime import date, timedelta
from decimal import Decimal

from kopilka.goal import DEPOSIT, DONE, EDIT, IN_PROGRESS, INITIAL, WITHDRAWAL, Goal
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

    def test_milestones(self):
        goal = make_goal()
        self.assertIsNone(goal.deposit(Decimal("249.99")))
        self.assertEqual(goal.deposit(Decimal("0.01")), 25)
        self.assertIsNone(goal.deposit(Decimal("100")))
        self.assertEqual(goal.deposit(Decimal("400")), 75)
        self.assertEqual(goal.deposit(Decimal("250")), 100)

    def test_edit_is_recorded(self):
        goal = make_goal(balance="500")
        goal.rename("Море")
        goal.change_category("Покупки")
        goal.change_target(Decimal("500"))
        self.assertEqual((goal.name, goal.category, goal.status), ("Море", "Покупки", DONE))
        self.assertEqual([op.kind for op in goal.history], [INITIAL, EDIT, EDIT, EDIT])
        self.assertEqual(goal.history[1].comment, "название: Отпуск -> Море")
        goal.change_target(Decimal("600"))
        self.assertEqual(goal.status, IN_PROGRESS)

    def test_same_value_is_not_recorded(self):
        goal = make_goal()
        goal.rename("Отпуск")
        self.assertEqual(goal.history, [])

    def test_target_cannot_be_less_than_balance(self):
        goal = make_goal(balance="500")
        with self.assertRaises(InputError):
            goal.change_target(Decimal("499"))
        self.assertEqual(goal.target, 1000)

    def test_undo(self):
        goal = make_goal(balance="100")
        goal.deposit(Decimal("900"))
        goal.withdraw(Decimal("50"))
        goal.rename("Море")
        self.assertEqual(goal.undo_last().kind, WITHDRAWAL)
        self.assertEqual((goal.balance, goal.status), (1000, DONE))
        self.assertEqual(goal.undo_last().kind, DEPOSIT)
        self.assertEqual((goal.balance, goal.status), (100, IN_PROGRESS))
        with self.assertRaises(InputError):
            goal.undo_last()

    def test_undo_removes_the_last_of_equal_operations(self):
        goal = make_goal()
        goal.deposit(Decimal("100"))
        goal.withdraw(Decimal("100"))
        goal.deposit(Decimal("100"))
        goal.undo_last()
        self.assertEqual([op.kind for op in goal.history], [DEPOSIT, WITHDRAWAL])

    def test_undo_does_not_break_target(self):
        goal = make_goal(balance="800")
        goal.withdraw(Decimal("500"))
        goal.change_target(Decimal("400"))
        with self.assertRaises(InputError):
            goal.undo_last()
        self.assertEqual(goal.balance, 300)

    def test_dictionary_round_trip(self):
        goal = make_goal(balance="100")
        goal.deposit(Decimal("0.05"))
        goal.change_category("Покупки")
        self.assertEqual(Goal.from_dict(goal.to_dict()).history, goal.history)


if __name__ == "__main__":
    unittest.main()
