"""Запуск приложения: python main.py"""

import sys
from pathlib import Path

from kopilka.cli import App
from kopilka.storage import JsonStorage, StorageError

DATA_FILE = Path(__file__).with_name("goals.json")

if __name__ == "__main__":
    try:
        App(JsonStorage(DATA_FILE)).run()
    except StorageError as error:
        sys.exit(str(error))
