import sqlite3

from pathlib import Path
from datetime import datetime


BASE_DIR = Path(__file__).resolve().parent

DB_PATH = BASE_DIR / "artmarket.db"
BACKUP_DIR = BASE_DIR / "backups"


def create_backup():

    BACKUP_DIR.mkdir(exist_ok=True)

    if not DB_PATH.exists():

        print("База данных не найдена.")
        return

    date = datetime.now().strftime(
        "%Y-%m-%d_%H-%M-%S"
    )

    backup_path = BACKUP_DIR / f"artmarket_{date}.db"

    source = sqlite3.connect(DB_PATH)
    destination = sqlite3.connect(backup_path)

    try:

        source.backup(destination)

        print("Резервная копия создана:")
        print(backup_path)

    finally:

        source.close()
        destination.close()


if __name__ == "__main__":
    create_backup()