"""Разбор и проверка данных, которые вводит пользователь."""

import re
from datetime import datetime
from decimal import Decimal

MAX_AMOUNT = Decimal("1000000000000")
DATE_FORMAT = "%d.%m.%Y"


class InputError(ValueError):
    """Ошибка в данных. Её текст можно показать пользователю как есть."""


def parse_amount(text):
    """Превратить строку вида «1 500,50» в сумму с точностью до копейки."""
    cleaned = "".join(text.split()).replace(",", ".")
    if not re.fullmatch(r"-?[0-9]+(\.[0-9]+)?", cleaned):
        raise InputError("Введите сумму числом, например 1500 или 1500,50.")
    if not re.fullmatch(r"-?[0-9]+(\.[0-9]{1,2})?", cleaned):
        raise InputError("Сумму можно указать с точностью до копейки.")
    amount = Decimal(cleaned)
    if amount <= 0:
        raise InputError("Сумма должна быть больше нуля.")
    if amount > MAX_AMOUNT:
        raise InputError("Слишком большая сумма.")
    return amount.quantize(Decimal("0.01"))


def parse_date(text):
    """Превратить строку ДД.ММ.ГГГГ в дату."""
    try:
        return datetime.strptime(text.strip(), DATE_FORMAT).date()
    except ValueError:
        raise InputError("Введите дату в формате ДД.ММ.ГГГГ, например 01.09.2027.") from None


def format_amount(amount):
    """Показать сумму в привычном виде: 1 500,50 руб."""
    return f"{amount:,.2f}".replace(",", " ").replace(".", ",") + " руб."


def format_percent(percent):
    """Показать процент с запятой и без лишнего нуля: 33,3 %, 50 %."""
    text = f"{percent:.1f}"
    return (text[:-2] if text.endswith(".0") else text).replace(".", ",") + " %"


def format_date(day):
    return day.strftime(DATE_FORMAT)
