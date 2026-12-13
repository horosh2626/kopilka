import os
import tempfile
import unittest
from datetime import date
from decimal import Decimal

from kopilka.bank import PiggyBank
from kopilka.goal import DONE, Goal
from kopilka.storage import BrokenFileError, JsonStorage


class JsonStorageTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "goals.json")
        self.storage = JsonStorage(self.path)

    def test_missing_file_means_empty_bank(self):
        self.assertEqual(self.storage.load().goals, [])

    def test_round_trip(self):
        bank = PiggyBank()
        bank.add_category("Подарки")
        goal = Goal("Часы", Decimal("100.10"), "Подарки", Decimal("50"), date(2026, 9, 1))
        goal.deposit(Decimal("50.10"), date(2026, 10, 1))
        bank.add(goal)
        self.storage.save(bank)

        loaded = self.storage.load()
        self.assertIn("Подарки", loaded.categories)
        self.assertEqual(loaded.goals[0].to_dict(), goal.to_dict())
        self.assertEqual(loaded.goals[0].status, DONE)
        self.assertEqual(os.listdir(os.path.dirname(self.path)), ["goals.json"])

    def test_broken_file(self):
        for text in ("", "{", "[]", '{"goals": [{}], "categories": []}'):
            with self.subTest(text=text):
                with open(self.path, "w", encoding="utf-8") as file:
                    file.write(text)
                with self.assertRaises(BrokenFileError):
                    self.storage.load()

    def test_broken_file_is_kept(self):
        with open(self.path, "w", encoding="utf-8") as file:
            file.write("{")
        backup = self.storage.set_aside()
        self.assertTrue(os.path.exists(backup))
        self.assertEqual(self.storage.load().goals, [])


if __name__ == "__main__":
    unittest.main()
