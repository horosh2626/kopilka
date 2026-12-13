import unittest
from decimal import Decimal

from kopilka.bank import PiggyBank
from kopilka.goal import Goal
from kopilka.validation import InputError


def goal(name, category="Работа", balance="0", target="100"):
    return Goal(name, Decimal(target), category, Decimal(balance))


class PiggyBankTest(unittest.TestCase):
    def test_add_and_remove(self):
        bank = PiggyBank()
        laptop = goal("Ноутбук")
        bank.add(laptop)
        self.assertEqual(bank.goals, [laptop])
        bank.remove(laptop)
        self.assertEqual(bank.goals, [])

    def test_names_are_unique(self):
        bank = PiggyBank([goal("Ноутбук")])
        with self.assertRaises(InputError):
            bank.add(goal("НОУТБУК"))

    def test_category_is_not_duplicated(self):
        bank = PiggyBank()
        count = len(bank.categories)
        self.assertEqual(bank.add_category("здоровье"), "Здоровье")
        self.assertEqual(len(bank.categories), count)
        self.assertEqual(bank.add_category("Подарки"), "Подарки")
        self.assertEqual(len(bank.categories), count + 1)

    def test_default_categories_are_not_shared(self):
        PiggyBank().add_category("Подарки")
        self.assertNotIn("Подарки", PiggyBank().categories)

    def test_grouping(self):
        desk, course, chair = goal("Стол"), goal("Курс", "Образование"), goal("Кресло")
        bank = PiggyBank([desk, course, chair])
        self.assertEqual(
            bank.by_category(), {"Работа": [desk, chair], "Образование": [course]}
        )

    def test_total_progress(self):
        bank = PiggyBank([goal("Стол", balance="100"), goal("Курс", balance="50", target="900")])
        self.assertEqual((bank.total_balance, bank.total_target), (150, 1000))
        self.assertEqual(bank.total_progress, 15)
        self.assertEqual(bank.done_count, 1)

    def test_total_progress_without_goals(self):
        self.assertEqual(PiggyBank().total_progress, 0)


if __name__ == "__main__":
    unittest.main()
