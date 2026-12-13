import unittest
from decimal import Decimal

from kopilka.bank import PiggyBank
from kopilka.goal import Goal
from kopilka.validation import InputError


def goal(name, category="Работа"):
    return Goal(name, Decimal("100"), category)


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


if __name__ == "__main__":
    unittest.main()
