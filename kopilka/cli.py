"""Консольное меню приложения."""

from decimal import Decimal

from .bank import PiggyBank
from .forecast import suggest_date
from .goal import MILESTONES, Goal
from .reminders import all_reminders, format_days
from .storage import BrokenFileError
from .validation import (
    InputError,
    format_amount,
    format_date,
    format_percent,
    parse_amount,
    parse_date,
)

BAR_LENGTH = 20


class Cancelled(Exception):
    """Пользователь оставил обязательное поле пустым и вернулся в меню."""


def ask(prompt, parse=str, optional=False):
    """Спрашивать, пока не введут правильное значение.

    Пустой ввод в обязательном поле отменяет действие, в необязательном даёт None.
    """
    while True:
        text = input(prompt).strip()
        if not text:
            if optional:
                return None
            raise Cancelled
        try:
            return parse(text)
        except InputError as error:
            print(f"  {error}")


def ask_yes_no(prompt):
    return input(f"{prompt} (д/н): ").strip().lower() in ("д", "да", "y", "yes")


def parse_number(limit):
    """Проверка номера пункта: целое число от 1 до limit."""

    def parse(text):
        if not text.isdecimal() or not 1 <= int(text) <= limit:
            raise InputError(f"Введите номер от 1 до {limit}.")
        return int(text)

    return parse


def parse_up_to(limit):
    """Проверка суммы, которая не должна превышать limit."""

    def parse(text):
        amount = parse_amount(text)
        if amount > limit:
            raise InputError(f"Сумма не может быть больше {format_amount(limit)}")
        return amount

    return parse


def progress_bar(percent):
    filled = int(percent * BAR_LENGTH / 100)
    return "[" + "#" * filled + "-" * (BAR_LENGTH - filled) + "] " + format_percent(percent)


class App:
    def __init__(self, storage):
        self.storage = storage
        self.bank = PiggyBank()
        self.menu = [
            ("Список целей", self.show_goals),
            ("Добавить цель", self.add_goal),
            ("Пополнить баланс", self.deposit),
            ("Снять с баланса", self.withdraw),
            ("Прогресс по цели", self.show_goal),
            ("Общий прогресс", self.show_total),
            ("Напоминания", self.show_reminders),
            ("Предложить дату завершения", self.show_forecast),
            ("Изменить цель", self.edit_goal),
            ("История изменений", self.show_history),
            ("Отменить последнюю операцию", self.undo_operation),
            ("Удалить цель", self.delete_goal),
        ]

    def run(self):
        print("=== КОПИЛКА ===")
        print("Пустой ввод в обязательном поле возвращает в меню.")
        self.load()
        for reminder in all_reminders(self.bank.goals):
            print(f"! {reminder}")
        try:
            while True:
                self.print_menu()
                choice = input("Выберите пункт: ").strip()
                if choice == "0":
                    break
                self.run_action(choice)
        except (EOFError, KeyboardInterrupt):
            print()
        print("До встречи!")

    def load(self):
        try:
            self.bank = self.storage.load()
        except BrokenFileError as error:
            print(f"{error}. Копия сохранена в {self.storage.set_aside()}, начинаем заново.")

    def print_menu(self):
        print()
        for number, (title, _) in enumerate(self.menu, start=1):
            print(f"{number:>2}. {title}")
        print(" 0. Выход")

    def run_action(self, choice):
        try:
            number = parse_number(len(self.menu))(choice)
            print()
            self.menu[number - 1][1]()
        except Cancelled:
            print("Действие отменено.")
        except InputError as error:
            print(error)

    def save(self):
        self.storage.save(self.bank)

    # Действия меню

    def show_goals(self):
        if not self.bank.goals:
            print("Целей пока нет.")
        for category, goals in self.bank.by_category().items():
            print(f"{category}:")
            for goal in goals:
                print(
                    f"  {goal.name}: {format_amount(goal.balance)} "
                    f"из {format_amount(goal.target)} ({goal.status})"
                )
                print(f"    {progress_bar(goal.progress)}")

    def add_goal(self):
        name = ask("Название цели: ", self.parse_new_name)
        target = ask("Итоговая сумма: ", parse_amount)
        category = self.ask_category()
        balance = ask("Уже накоплено (Enter, если ничего): ", parse_up_to(target), optional=True)
        created = ask("Дата начала ДД.ММ.ГГГГ (Enter - сегодня): ", self.parse_past_date, True)
        deadline = ask("Срок ДД.ММ.ГГГГ (Enter - без срока): ", self.parse_deadline, True)
        goal = Goal(name, target, category, balance or Decimal("0"), created, deadline)
        self.bank.add(goal)
        self.save()
        print(f"Цель «{goal.name}» добавлена.")

    def deposit(self):
        goal = self.choose_goal()
        print(f"До цели не хватает {format_amount(goal.remaining)}")
        amount = ask("Сумма пополнения: ", parse_amount)
        milestone = goal.deposit(amount, self.ask_operation_day())
        self.save()
        self.print_balance(goal)
        self.notify(goal, milestone)

    def withdraw(self):
        goal = self.choose_goal()
        print(f"На балансе {format_amount(goal.balance)}")
        amount = ask("Сумма снятия: ", parse_amount)
        goal.withdraw(amount, self.ask_operation_day())
        self.save()
        self.print_balance(goal)

    def show_goal(self):
        goal = self.choose_goal()
        print(f"Цель:      {goal.name}")
        print(f"Категория: {goal.category}")
        print(f"Статус:    {goal.status}")
        print(f"Начата:    {format_date(goal.created)}")
        if goal.deadline:
            print(f"Срок:      {format_date(goal.deadline)}")
        print(f"Накоплено: {format_amount(goal.balance)} из {format_amount(goal.target)}")
        print(f"Осталось:  {format_amount(goal.remaining)}")
        print(f"Прогресс:  {progress_bar(goal.progress)}")

    def show_total(self):
        if not self.bank.goals:
            print("Целей пока нет.")
            return
        print(
            f"Накоплено {format_amount(self.bank.total_balance)} "
            f"из {format_amount(self.bank.total_target)}"
        )
        print(progress_bar(self.bank.total_progress))
        print(f"Выполнено целей: {self.bank.done_count} из {len(self.bank.goals)}")

    def show_reminders(self):
        reminders = all_reminders(self.bank.goals)
        for reminder in reminders:
            print(f"! {reminder}")
        if not reminders:
            print("Срочных напоминаний нет.")

    def show_forecast(self):
        goal = self.choose_goal()
        forecast = suggest_date(goal)
        print(f"Средний взнос: {format_amount(forecast.payment)}")
        print(f"Средний промежуток между взносами: {format_days(forecast.interval)}")
        print(f"Осталось взносов: {forecast.payments_left}")
        print(f"Предполагаемая дата завершения: {format_date(forecast.day)}")
        if goal.deadline == forecast.day:
            return
        if goal.deadline and goal.deadline < forecast.day:
            print(f"В этом темпе вы не успеете к сроку {format_date(goal.deadline)}")
        if ask_yes_no("Назначить эту дату сроком цели?"):
            goal.change_deadline(forecast.day)
            self.save()
            print("Срок сохранён.")

    def edit_goal(self):
        goal = self.choose_goal()
        print("Enter оставляет прежнее значение.")
        name = ask(f"Название [{goal.name}]: ", self.parse_renaming(goal), optional=True)
        target = ask(
            f"Итоговая сумма [{format_amount(goal.target)}]: ",
            self.parse_new_target(goal),
            optional=True,
        )
        category = self.ask_category(f"Категория [{goal.category}]: ", optional=True)
        deadline = ask(
            f"Срок [{format_date(goal.deadline) if goal.deadline else 'нет'}] (0 - убрать): ",
            lambda text: text if text == "0" else self.parse_deadline(text),
            optional=True,
        )
        if name:
            goal.rename(name)
        if target:
            goal.change_target(target)
        if category:
            goal.change_category(category)
        if deadline:
            goal.change_deadline(None if deadline == "0" else deadline)
        self.save()
        print(f"Цель «{goal.name}» сохранена. Статус: {goal.status}")

    def show_history(self):
        goal = self.choose_goal()
        if not goal.history:
            print("Изменений пока не было.")
            return
        print(f"История цели «{goal.name}»:")
        for op in sorted(goal.history, key=lambda op: op.day):
            if op.is_money:
                details = f"{format_amount(op.amount)}, баланс {format_amount(op.balance)}"
            else:
                details = op.comment
            print(f"  {format_date(op.day)}  {op.kind:<16}  {details}")

    def undo_operation(self):
        goal = self.choose_goal()
        operation = goal.undo_last()
        self.save()
        print(f"Отменено: {operation.kind} на {format_amount(operation.amount)}")
        self.print_balance(goal)

    def delete_goal(self):
        goal = self.choose_goal()
        if ask_yes_no(f"Удалить цель «{goal.name}»?"):
            self.bank.remove(goal)
            self.save()
            print("Цель удалена.")
        else:
            print("Цель осталась в списке.")

    # Вспомогательные вопросы

    def choose_goal(self):
        if not self.bank.goals:
            raise InputError("Целей пока нет. Сначала добавьте цель.")
        for number, goal in enumerate(self.bank.goals, start=1):
            print(f"{number:>2}. {goal.name} ({format_percent(goal.progress)})")
        return self.bank.goals[ask("Номер цели: ", parse_number(len(self.bank.goals))) - 1]

    def ask_category(self, prompt="Номер категории или новое название: ", optional=False):
        for number, category in enumerate(self.bank.categories, start=1):
            print(f"{number:>2}. {category}")
        return ask(prompt, self.parse_category, optional)

    def ask_operation_day(self):
        return ask("Дата ДД.ММ.ГГГГ (Enter - сегодня): ", self.parse_past_date, optional=True)

    def parse_new_name(self, text):
        self.bank.check_name(text)
        return text

    def parse_renaming(self, goal):
        """Проверка нового названия: менять регистр букв у своего названия можно."""
        return lambda text: text if text.lower() == goal.name.lower() else self.parse_new_name(text)

    @staticmethod
    def parse_new_target(goal):
        """Проверка новой итоговой суммы: она не меньше накопленного."""

        def parse(text):
            target = parse_amount(text)
            if target < goal.balance:
                raise InputError(f"Уже накоплено больше: {format_amount(goal.balance)}")
            return target

        return parse

    def parse_category(self, text):
        if text.isdecimal():
            return self.bank.categories[parse_number(len(self.bank.categories))(text) - 1]
        return self.bank.add_category(text)

    @staticmethod
    def parse_past_date(text):
        day = parse_date(text)
        if day > day.today():
            raise InputError("Дата не может быть в будущем.")
        return day

    @staticmethod
    def parse_deadline(text):
        day = parse_date(text)
        if day < day.today():
            raise InputError("Срок не может быть в прошлом.")
        return day

    @staticmethod
    def notify(goal, milestone):
        if milestone == MILESTONES[-1]:
            print(f"*** Поздравляем! Цель «{goal.name}» достигнута! ***")
        elif milestone:
            print(f"*** По цели «{goal.name}» накоплено уже {milestone} %! ***")

    @staticmethod
    def print_balance(goal):
        print(f"Баланс цели «{goal.name}»: {format_amount(goal.balance)}")
        print(progress_bar(goal.progress))
        print(f"Статус: {goal.status}")
