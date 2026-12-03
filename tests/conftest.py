import pytest_asyncio

from database import db


@pytest_asyncio.fixture(autouse=True)
async def test_database(tmp_path, monkeypatch):

    test_db = tmp_path / "test_artmarket.db"

    monkeypatch.setattr(
        db,
        "DB_NAME",
        test_db
    )

    await db.init_db()

    yield