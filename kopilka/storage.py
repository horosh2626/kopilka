"""Чтение и запись копилки в файл JSON."""

import json
import os
from decimal import InvalidOperation

from .bank import PiggyBank
from .goal import Goal


class StorageError(Exception):
    """Файл с данными не удалось прочитать или записать."""


class BrokenFileError(StorageError):
    """Файл читается, но его содержимое повреждено."""


class JsonStorage:
    def __init__(self, path):
        self.path = path

    def load(self):
        """Прочитать копилку. Если файла ещё нет, вернуть пустую."""
        try:
            with open(self.path, encoding="utf-8") as file:
                data = json.load(file)
            goals = [Goal.from_dict(item) for item in data["goals"]]
            return PiggyBank(goals, data["categories"])
        except FileNotFoundError:
            return PiggyBank()
        except OSError as error:
            raise StorageError(f"Не удалось прочитать {self.path}: {error.strerror}") from error
        except (ValueError, KeyError, TypeError, AttributeError, InvalidOperation) as error:
            raise BrokenFileError(f"Файл {self.path} повреждён") from error

    def save(self, bank):
        """Записать копилку. Сначала во временный файл, чтобы сбой не испортил данные."""
        data = {
            "categories": bank.categories,
            "goals": [goal.to_dict() for goal in bank.goals],
        }
        temporary = f"{self.path}.tmp"
        try:
            with open(temporary, "w", encoding="utf-8") as file:
                json.dump(data, file, ensure_ascii=False, indent=2)
            os.replace(temporary, self.path)
        except OSError as error:
            raise StorageError(f"Не удалось записать {self.path}: {error.strerror}") from error

    def set_aside(self):
        """Переименовать повреждённый файл, чтобы не затереть его при сохранении."""
        backup = f"{self.path}.broken"
        os.replace(self.path, backup)
        return backup
