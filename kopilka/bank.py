"""Копилка: список целей и список категорий."""

from .goal import DONE, percent_of
from .validation import InputError

DEFAULT_CATEGORIES = ("Работа", "Здоровье", "Путешествия", "Образование", "Покупки")


class PiggyBank:
    """Хранит все цели пользователя."""

    def __init__(self, goals=None, categories=DEFAULT_CATEGORIES):
        self.goals = list(goals or [])
        self.categories = list(categories)

    def add(self, goal):
        self.check_name(goal.name)
        self.goals.append(goal)

    def remove(self, goal):
        self.goals.remove(goal)

    def check_name(self, name):
        """Названия целей не должны повторяться, иначе их не различить в меню."""
        if any(goal.name.lower() == name.lower() for goal in self.goals):
            raise InputError(f"Цель «{name}» уже есть.")

    def add_category(self, name):
        """Добавить категорию или вернуть уже существующую с таким названием."""
        for category in self.categories:
            if category.lower() == name.lower():
                return category
        self.categories.append(name)
        return name

    @property
    def total_balance(self):
        return sum(goal.balance for goal in self.goals)

    @property
    def total_target(self):
        return sum(goal.target for goal in self.goals)

    @property
    def total_progress(self):
        """Общий процент: сколько накоплено по всем целям от суммы всех целей."""
        return percent_of(self.total_balance, self.total_target) if self.goals else 0

    @property
    def done_count(self):
        return sum(goal.status == DONE for goal in self.goals)

    def by_category(self):
        """Сгруппировать цели: {категория: [цели]}. Пустых категорий в ответе нет."""
        groups = {}
        for category in self.categories:
            goals = [goal for goal in self.goals if goal.category == category]
            if goals:
                groups[category] = goals
        return groups
