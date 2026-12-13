"""Цель накопления: баланс, прогресс, статус и операции."""

from datetime import date
from decimal import ROUND_DOWN, Decimal
from typing import NamedTuple

from .validation import InputError, format_amount, format_date

IN_PROGRESS = "в процессе"
DONE = "выполнена"

INITIAL = "начальный баланс"
DEPOSIT = "пополнение"
WITHDRAWAL = "снятие"


class Operation(NamedTuple):
    """Запись в истории цели. balance хранит баланс после операции."""

    day: date
    kind: str
    amount: Decimal
    balance: Decimal


class Goal:
    """Одна цель: название, итоговая сумма, текущий баланс, категория, статус."""

    def __init__(self, name, target, category, balance=Decimal("0"), created=None):
        if balance > target:
            raise InputError("Начальный баланс не может быть больше итоговой суммы.")
        self.name = name
        self.target = target
        self.category = category
        self.balance = balance
        self.created = created or date.today()
        self.status = IN_PROGRESS
        self.history = []
        if balance > 0:
            self.history.append(Operation(self.created, INITIAL, balance, balance))
        self._update_status()

    @property
    def remaining(self):
        """Сколько осталось накопить."""
        return self.target - self.balance

    @property
    def progress(self):
        """Процент выполнения. Округляется вниз, чтобы 99,99 % не стали 100 %."""
        percent = self.balance * 100 / self.target
        return percent.quantize(Decimal("0.1"), rounding=ROUND_DOWN)

    @property
    def last_operation_day(self):
        """День последнего изменения баланса, а если его не было, день создания."""
        return self.history[-1].day if self.history else self.created

    def deposit(self, amount, day=None):
        """Пополнить баланс. Больше итоговой суммы накопить нельзя."""
        if self.status == DONE:
            raise InputError("Цель уже выполнена, пополнение не требуется.")
        if amount > self.remaining:
            raise InputError(
                f"Сумма больше остатка: до цели не хватает {format_amount(self.remaining)}"
            )
        self._change_balance(DEPOSIT, amount, self.balance + amount, day)

    def withdraw(self, amount, day=None):
        """Снять деньги с баланса."""
        if amount > self.balance:
            raise InputError(f"Недостаточно средств: на балансе {format_amount(self.balance)}")
        self._change_balance(WITHDRAWAL, amount, self.balance - amount, day)

    def _change_balance(self, kind, amount, new_balance, day):
        day = day or date.today()
        if day > date.today():
            raise InputError("Дата операции не может быть в будущем.")
        if day < self.last_operation_day:
            raise InputError(
                f"Дата операции не может быть раньше {format_date(self.last_operation_day)}"
            )
        self.balance = new_balance
        self.history.append(Operation(day, kind, amount, new_balance))
        self._update_status()

    def _update_status(self):
        self.status = DONE if self.balance >= self.target else IN_PROGRESS

    def to_dict(self):
        """Подготовить цель к записи в JSON. Суммы хранятся строками без потери копеек."""
        return {
            "name": self.name,
            "target": str(self.target),
            "category": self.category,
            "balance": str(self.balance),
            "created": self.created.isoformat(),
            "history": [
                {
                    "day": op.day.isoformat(),
                    "kind": op.kind,
                    "amount": str(op.amount),
                    "balance": str(op.balance),
                }
                for op in self.history
            ],
        }

    @classmethod
    def from_dict(cls, data):
        """Восстановить цель из словаря, прочитанного из JSON."""
        goal = cls(
            data["name"],
            Decimal(data["target"]),
            data["category"],
            created=date.fromisoformat(data["created"]),
        )
        goal.balance = Decimal(data["balance"])
        goal.history = [
            Operation(
                date.fromisoformat(op["day"]),
                op["kind"],
                Decimal(op["amount"]),
                Decimal(op["balance"]),
            )
            for op in data["history"]
        ]
        goal._update_status()
        return goal
