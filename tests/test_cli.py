import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date, timedelta
from unittest.mock import patch

from kopilka.cli import App, progress_bar
from kopilka.goal import DONE
from kopilka.storage import JsonStorage
from kopilka.validation import format_date


class CliTestCase(unittest.TestCase):
    """Прогоняет приложение так, как будто ответы вводит пользователь."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.storage = JsonStorage(os.path.join(folder.name, "goals.json"))

    def run_app(self, *answers):
        """Ввести ответы по порядку. Когда они кончатся, приложение закроется."""
        output = io.StringIO()
        with patch("builtins.input", side_effect=[*answers, EOFError]), redirect_stdout(output):
            App(self.storage).run()
        return output.getvalue()

    def goals(self):
        return self.storage.load().goals

    def choice(self, title):
        """Номер пункта меню по его названию."""
        titles = [name for name, _ in App(self.storage).menu]
        return str(titles.index(title) + 1)

    def add_goal(self, name="Отпуск", target="1000", balance="", created="", deadline=""):
        self.run_app(
            self.choice("Добавить цель"), name, target, "3", balance, created, deadline
        )


class BasicActionsTest(CliTestCase):
    def test_add_goal(self):
        self.add_goal(balance="250")
        goal = self.goals()[0]
        self.assertEqual((goal.name, goal.target, goal.balance), ("Отпуск", 1000, 250))
        self.assertEqual(goal.category, "Путешествия")

    def test_wrong_values_are_asked_again(self):
        output = self.run_app(
            self.choice("Добавить цель"), "Отпуск", "много", "-1", "1000", "3", "", "", ""
        )
        self.assertIn("Введите сумму числом", output)
        self.assertIn("больше нуля", output)
        self.assertEqual(self.goals()[0].target, 1000)

    def test_category_by_number_or_name(self):
        output = self.run_app(
            self.choice("Добавить цель"), "Часы", "1000", "77", "Подарки", "2000", "", "", ""
        )
        self.assertIn("Введите номер от 1 до 5", output)
        self.assertIn("Сумма не может быть больше 1 000,00 руб.", output)
        self.assertEqual(self.goals()[0].category, "Подарки")

    def test_goal_gets_done(self):
        self.add_goal()
        output = self.run_app(self.choice("Пополнить баланс"), "1", "1000", "")
        self.assertIn("Статус: выполнена", output)
        self.assertEqual(self.goals()[0].status, DONE)

    def test_withdraw(self):
        self.add_goal(balance="500")
        self.run_app(self.choice("Снять с баланса"), "1", "200", "")
        self.assertEqual(self.goals()[0].balance, 300)

    def test_list_and_details(self):
        self.add_goal(balance="333")
        output = self.run_app(self.choice("Список целей"), self.choice("Прогресс по цели"), "1")
        self.assertIn("Путешествия:", output)
        self.assertIn("33,3 %", output)
        self.assertIn("667,00 руб.", output)

    def test_delete_needs_confirmation(self):
        self.add_goal()
        self.run_app(self.choice("Удалить цель"), "1", "н")
        self.assertEqual(len(self.goals()), 1)
        self.run_app(self.choice("Удалить цель"), "1", "д")
        self.assertEqual(self.goals(), [])

    def test_empty_answer_cancels_action(self):
        output = self.run_app(self.choice("Добавить цель"), "Отпуск", "")
        self.assertIn("Действие отменено", output)
        self.assertEqual(self.goals(), [])

    def test_wrong_menu_item(self):
        output = self.run_app("99", "abc", "", self.choice("Пополнить баланс"))
        self.assertEqual(output.count("Введите номер от 1"), 3)
        self.assertIn("Целей пока нет", output)

    def test_broken_file_is_reported(self):
        with open(self.storage.path, "w", encoding="utf-8") as file:
            file.write("{")
        self.assertIn("повреждён", self.run_app())
        self.assertTrue(os.path.exists(f"{self.storage.path}.broken"))


class EditAndHistoryTest(CliTestCase):
    def test_edit(self):
        self.add_goal(balance="500")
        self.run_app(self.choice("Изменить цель"), "1", "отпуск", "400", "500", "Море", "")
        goal = self.goals()[0]
        self.assertEqual((goal.name, goal.target, goal.category), ("отпуск", 500, "Море"))
        self.assertEqual(goal.status, DONE)

    def test_edit_keeps_values_on_enter(self):
        self.add_goal()
        before = self.goals()[0].to_dict()
        self.run_app(self.choice("Изменить цель"), "1", "", "", "", "")
        self.assertEqual(self.goals()[0].to_dict(), before)

    def test_history_and_undo(self):
        self.add_goal(balance="100")
        self.run_app(self.choice("Пополнить баланс"), "1", "250", "")
        output = self.run_app(self.choice("История изменений"), "1")
        self.assertIn("начальный баланс", output)
        self.assertIn("250,00 руб., баланс 350,00 руб.", output)
        self.run_app(self.choice("Отменить последнюю операцию"), "1")
        self.assertEqual(self.goals()[0].balance, 100)


class TotalProgressTest(CliTestCase):
    def test_total(self):
        self.assertIn("Целей пока нет", self.run_app(self.choice("Общий прогресс")))
        self.add_goal("Отпуск", "1000", "1000")
        self.add_goal("Часы", "3000", "")
        output = self.run_app(self.choice("Общий прогресс"))
        self.assertIn("Накоплено 1 000,00 руб. из 4 000,00 руб.", output)
        self.assertIn("25 %", output)
        self.assertIn("Выполнено целей: 1 из 2", output)


class NotificationTest(CliTestCase):
    def test_milestones(self):
        self.add_goal()
        deposit = self.choice("Пополнить баланс")
        self.assertNotIn("***", self.run_app(deposit, "1", "100", ""))
        self.assertIn("накоплено уже 50 %", self.run_app(deposit, "1", "450", ""))
        self.assertIn("Цель «Отпуск» достигнута", self.run_app(deposit, "1", "450", ""))


class ReminderTest(CliTestCase):
    def test_reminder_is_shown_at_start(self):
        self.add_goal(deadline=format_date(date.today() + timedelta(days=4)))
        output = self.run_app()
        self.assertIn("До срока цели «Отпуск» 4 дня", output)
        self.assertIn("по 250,00 руб. в день", output)

    def test_past_deadline_is_rejected(self):
        yesterday = format_date(date.today() - timedelta(days=1))
        output = self.run_app(
            self.choice("Добавить цель"), "Отпуск", "1000", "3", "", "", yesterday, ""
        )
        self.assertIn("Срок не может быть в прошлом", output)
        self.assertIsNone(self.goals()[0].deadline)

    def test_deadline_can_be_changed_and_removed(self):
        self.add_goal()
        edit = self.choice("Изменить цель")
        tomorrow = date.today() + timedelta(days=1)
        self.run_app(edit, "1", "", "", "", format_date(tomorrow))
        self.assertEqual(self.goals()[0].deadline, tomorrow)
        self.run_app(edit, "1", "", "", "", "0")
        self.assertIsNone(self.goals()[0].deadline)
        self.assertIn("Срочных напоминаний нет", self.run_app(self.choice("Напоминания")))


class ForecastTest(CliTestCase):
    def test_suggested_date_becomes_deadline(self):
        today = date.today()
        self.add_goal(created=format_date(today - timedelta(days=30)))
        deposit = self.choice("Пополнить баланс")
        forecast = self.choice("Предложить дату завершения")
        self.run_app(deposit, "1", "200", format_date(today - timedelta(days=10)))
        self.assertIn("хотя бы два пополнения", self.run_app(forecast, "1"))
        self.run_app(deposit, "1", "200", "")
        output = self.run_app(forecast, "1", "д")
        self.assertIn("Средний взнос: 200,00 руб.", output)
        self.assertIn("между взносами: 10 дней", output)
        self.assertIn("Осталось взносов: 3", output)
        self.assertEqual(self.goals()[0].deadline, today + timedelta(days=30))


class ProgressBarTest(unittest.TestCase):
    def test_length_is_constant(self):
        self.assertEqual(progress_bar(0), "[" + "-" * 20 + "] 0 %")
        self.assertEqual(progress_bar(100), "[" + "#" * 20 + "] 100 %")


if __name__ == "__main__":
    unittest.main()
