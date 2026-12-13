"""Цель накопления: баланс, прогресс, статус и операции."""

from datetime import date
from decimal import ROUND_DOWN, Decimal
from typing import NamedTuple, Optional

from .validation import InputError, format_amount, format_date

IN_PROGRESS = "в процессе"
DONE = "выполнена"

INITIAL = "начальный баланс"
DEPOSIT = "пополнение"
WITHDRAWAL = "снятие"
EDIT = "изменение"

# Проценты, при достижении которых пользователь получает уведомление
MILESTONES = (25, 50, 75, 100)


class Operation(NamedTuple):
    """Запись в истории цели. balance хранит баланс после операции.

    У записей об изменении названия, суммы или категории вместо денег заполнен comment.
    """

    day: date
    kind: str
    amount: Optional[Decimal] = None
    balance: Optional[Decimal] = None
    comment: str = ""

    @property
    def is_money(self):
        return self.kind != EDIT


def percent_of(balance, target):
    """Процент накопленного. Округляется вниз, чтобы 99,99 % не стали 100 %."""
    return (balance * 100 / target).quantize(Decimal("0.1"), rounding=ROUND_DOWN)


class Goal:
    """Одна цель: название, итоговая сумма, текущий баланс, категория, статус, срок."""

    def __init__(
        self, name, target, category, balance=Decimal("0"), created=None, deadline=None
    ):
        if balance > target:
            raise InputError("Начальный баланс не может быть больше итоговой суммы.")
        self.name = name
        self.target = target
        self.category = category
        self.balance = balance
        self.created = created or date.today()
        self.deadline = deadline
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
        """Процент выполнения цели."""
        return percent_of(self.balance, self.target)

    @property
    def last_operation_day(self):
        """День последнего изменения баланса, а если его не было, день создания."""
        money = [op for op in self.history if op.is_money]
        return money[-1].day if money else self.created

    def deposit(self, amount, day=None):
        """Пополнить баланс. Больше итоговой суммы накопить нельзя.

        Возвращает достигнутый этим пополнением процент из MILESTONES или None.
        """
        if self.status == DONE:
            raise InputError("Цель уже выполнена, пополнение не требуется.")
        if amount > self.remaining:
            raise InputError(
                f"Сумма больше остатка: до цели не хватает {format_amount(self.remaining)}"
            )
        before = self.progress
        self._change_balance(DEPOSIT, amount, self.balance + amount, day)
        reached = [percent for percent in MILESTONES if before < percent <= self.progress]
        return max(reached, default=None)

    def withdraw(self, amount, day=None):
        """Снять деньги с баланса."""
        if amount > self.balance:
            raise InputError(f"Недостаточно средств: на балансе {format_amount(self.balance)}")
        self._change_balance(WITHDRAWAL, amount, self.balance - amount, day)

    def undo_last(self):
        """Отменить последнее пополнение или снятие и вернуть отменённую запись."""
        numbers = [i for i, op in enumerate(self.history) if op.kind in (DEPOSIT, WITHDRAWAL)]
        if not numbers:
            raise InputError("Нет операций, которые можно отменить.")
        last = self.history[numbers[-1]]
        sign = 1 if last.kind == DEPOSIT else -1
        balance = self.balance - sign * last.amount
        if balance > self.target:
            raise InputError("Отмена невозможна: баланс станет больше итоговой суммы.")
        self.balance = balance
        del self.history[numbers[-1]]
        self._update_status()
        return last

    def rename(self, name):
        self._record_edit("название", self.name, name)
        self.name = name

    def change_category(self, category):
        self._record_edit("категория", self.category, category)
        self.category = category

    def change_target(self, target):
        """Изменить итоговую сумму. Она не может стать меньше накопленного."""
        if target < self.balance:
            raise InputError(f"Уже накоплено больше: {format_amount(self.balance)}")
        self._record_edit("сумма", format_amount(self.target), format_amount(target))
        self.target = target
        self._update_status()

    def change_deadline(self, deadline):
        """Назначить срок. None убирает срок."""
        old, new = (format_date(day) if day else "нет" for day in (self.deadline, deadline))
        self._record_edit("срок", old, new)
        self.deadline = deadline

    def _record_edit(self, field, old, new):
        if old != new:
            comment = f"{field}: {old} -> {new}"
            self.history.append(Operation(date.today(), EDIT, comment=comment))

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
            "deadline": self.deadline.isoformat() if self.deadline else None,
            "history": [
                {
                    "day": op.day.isoformat(),
                    "kind": op.kind,
                    "amount": str(op.amount) if op.is_money else None,
                    "balance": str(op.balance) if op.is_money else None,
                    "comment": op.comment,
                }
                for op in self.history
            ],
        }

    @classmethod
    def from_dict(cls, data):
        """Восстановить цель из словаря, прочитанного из JSON."""
        deadline = data.get("deadline")
        goal = cls(
            data["name"],
            Decimal(data["target"]),
            data["category"],
            created=date.fromisoformat(data["created"]),
            deadline=date.fromisoformat(deadline) if deadline else None,
        )
        goal.balance = Decimal(data["balance"])
        goal.history = [
            Operation(
                date.fromisoformat(op["day"]),
                op["kind"],
                Decimal(op["amount"]) if op["amount"] else None,
                Decimal(op["balance"]) if op["balance"] else None,
                op.get("comment", ""),
            )
            for op in data["history"]
        ]
        goal._update_status()
        return goal
