"""Прогноз даты завершения цели по истории пополнений."""

import math
from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction
from typing import NamedTuple

from .goal import DEPOSIT, DONE, WITHDRAWAL
from .validation import InputError

MAX_FORECAST_DAYS = 100 * 365


class Forecast(NamedTuple):
    day: date  # предполагаемая дата завершения
    payment: Decimal  # средний взнос с учётом снятий
    interval: int  # средний промежуток между пополнениями в днях
    payments_left: int  # сколько взносов осталось


def suggest_date(goal, today=None):
    """Предложить дату завершения по среднему взносу и частоте пополнений.

    Средний взнос = (пополнения - снятия) / число пополнений.
    Средний промежуток = дни между первым и последним пополнением / (число - 1).
    Начальный баланс в расчёт не входит: он ничего не говорит о частоте взносов.
    """
    today = today or date.today()
    if goal.status == DONE:
        raise InputError("Цель уже выполнена.")
    deposits = [op for op in goal.history if op.kind == DEPOSIT]
    if len({op.day for op in deposits}) < 2:
        raise InputError("Для прогноза нужны хотя бы два пополнения в разные дни.")

    first, last = deposits[0].day, deposits[-1].day
    withdrawn = sum(op.amount for op in goal.history if op.kind == WITHDRAWAL)
    payment = Fraction(sum(op.amount for op in deposits) - withdrawn) / len(deposits)
    if payment <= 0:
        raise InputError("Снятий не меньше, чем пополнений: в таком темпе цель не достичь.")

    interval = Fraction((last - first).days, len(deposits) - 1)
    payments_left = math.ceil(Fraction(goal.remaining) / payment)
    # Если очередной взнос уже пропущен, считаем, что он будет сделан сегодня
    next_payment = max(last + timedelta(days=math.ceil(interval)), today)
    days = math.ceil(interval * (payments_left - 1))
    if days > MAX_FORECAST_DAYS:
        raise InputError("В таком темпе на цель уйдёт больше ста лет.")
    return Forecast(
        day=next_payment + timedelta(days=days),
        payment=Decimal(round(payment * 100)) / 100,
        interval=max(1, round(interval)),
        payments_left=payments_left,
    )
