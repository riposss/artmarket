import sqlite3
import os

from pathlib import Path
from datetime import datetime, timedelta


BASE_DIR = Path(__file__).resolve().parent

DB_PATH = BASE_DIR / "artmarket.db"

BACKUP_DIR = BASE_DIR / "backups"

BACKUP_RETENTION_DAYS = 30


def cleanup_old_backups():

    cutoff = (
        datetime.now()
        - timedelta(days=BACKUP_RETENTION_DAYS)
    ).timestamp()

    for file in BACKUP_DIR.glob("artmarket_*.db"):

        if file.stat().st_mtime < cutoff:

            file.unlink()

            print(f"Удалена старая копия: {file.name}")


def create_backup():

    BACKUP_DIR.mkdir(
        exist_ok=True,
        mode=0o700
    )

    if not DB_PATH.exists():

        raise FileNotFoundError(
            "База данных не найдена."
        )

    date = datetime.now().strftime(
        "%Y-%m-%d_%H-%M-%S_%f"
    )

    backup_path = (
        BACKUP_DIR / f"artmarket_{date}.db"
    )

    temporary_path = backup_path.with_suffix(".tmp")

    try:

        with sqlite3.connect(DB_PATH) as source:

            destination = sqlite3.connect(
                temporary_path
            )

            try:

                source.backup(destination)

                result = destination.execute(
                    "PRAGMA integrity_check"
                ).fetchone()

                if result[0] != "ok":

                    raise RuntimeError(
                        "Резервная копия повреждена."
                    )

            finally:

                destination.close()

        os.chmod(temporary_path, 0o600)

        temporary_path.replace(backup_path)

        print("Резервная копия создана:")
        print(backup_path)

        cleanup_old_backups()

    finally:

        temporary_path.unlink(missing_ok=True)


if __name__ == "__main__":

    create_backup()