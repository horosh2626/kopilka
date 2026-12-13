"""Напоминания о сроках целей."""

from datetime import date
from decimal import ROUND_UP, Decimal

from .goal import DONE
from .validation import format_amount, format_date

# За сколько дней до срока начинать напоминать
REMIND_BEFORE_DAYS = 7


def format_days(count):
    """Согласовать слово с числом: 1 день, 2 дня, 5 дней."""
    if count % 10 == 1 and count % 100 != 11:
        word = "день"
    elif count % 10 in (2, 3, 4) and count % 100 not in (12, 13, 14):
        word = "дня"
    else:
        word = "дней"
    return f"{count} {word}"


def reminder_for(goal, today=None):
    """Текст напоминания или None, если напоминать не о чем."""
    if goal.deadline is None or goal.status == DONE:
        return None
    days = (goal.deadline - (today or date.today())).days
    missing = f"не хватает {format_amount(goal.remaining)}"
    if days < 0:
        return f"Срок цели «{goal.name}» истёк {format_date(goal.deadline)}, {missing}"
    if days == 0:
        return f"Срок цели «{goal.name}» истекает сегодня, {missing}"
    if days > REMIND_BEFORE_DAYS:
        return None
    per_day = (goal.remaining / days).quantize(Decimal("0.01"), rounding=ROUND_UP)
    return (
        f"До срока цели «{goal.name}» {format_days(days)}, {missing} "
        f"Нужно откладывать по {format_amount(per_day)} в день."
    )


def all_reminders(goals, today=None):
    """Напоминания по всем целям, сначала самые срочные."""
    dated = sorted((g for g in goals if g.deadline), key=lambda goal: goal.deadline)
    return [text for text in (reminder_for(goal, today) for goal in dated) if text]
