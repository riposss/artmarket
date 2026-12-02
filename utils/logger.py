import logging

from pathlib import Path
from logging.handlers import RotatingFileHandler


def setup_logging():

    base_dir = Path(__file__).resolve().parent.parent

    logs_dir = base_dir / "logs"
    logs_dir.mkdir(exist_ok=True)

    file_handler = RotatingFileHandler(
        logs_dir / "artmarket.log",
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8"
    )

    console_handler = logging.StreamHandler()

    logging.basicConfig(
        level=logging.INFO,
        format=(
            "%(asctime)s | "
            "%(levelname)s | "
            "%(name)s | "
            "%(message)s"
        ),
        handlers=[
            file_handler,
            console_handler
        ]
    )