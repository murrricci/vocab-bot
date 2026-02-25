"""
Shared fixtures for component tests against a real PostgreSQL database.

The database must be running (docker compose up -d postgres flyway).
Tests use a dedicated 'vocabbot_test' database that is created/dropped
automatically so that production data is never touched.

NOTE: pytest-bdd does not support async step definitions.  All async
operations are wrapped with ``loop.run_until_complete`` via the ``run``
helper exposed as a fixture.
"""

import asyncio
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.db.models import Base

# ---------------------------------------------------------------------------
# Connection settings -- matches docker-compose .env defaults
# ---------------------------------------------------------------------------
PG_USER = "vocabbot"
PG_PASS = "changeme"
PG_HOST = "127.0.0.1"
PG_PORT = 5432
PG_DB = "vocabbot"
TEST_DB = "vocabbot_test"

ADMIN_URL = f"postgresql+asyncpg://{PG_USER}:{PG_PASS}@{PG_HOST}:{PG_PORT}/{PG_DB}"
TEST_URL = f"postgresql+asyncpg://{PG_USER}:{PG_PASS}@{PG_HOST}:{PG_PORT}/{TEST_DB}"


# ---------------------------------------------------------------------------
# Event loop -- one loop for entire session
# ---------------------------------------------------------------------------
@pytest.fixture(scope="session")
def loop():
    _loop = asyncio.new_event_loop()
    yield _loop
    _loop.close()


@pytest.fixture(scope="session")
def run(loop):
    """Convenience wrapper: ``run(coroutine)`` executes it synchronously."""
    return loop.run_until_complete


# ---------------------------------------------------------------------------
# Create / drop the test database once per session
# ---------------------------------------------------------------------------
@pytest.fixture(scope="session", autouse=True)
def _create_test_database(run):
    """Create a fresh test database, run DDL, then drop after session."""

    async def _setup():
        engine = create_async_engine(ADMIN_URL, isolation_level="AUTOCOMMIT")
        async with engine.connect() as conn:
            await conn.execute(text(f"DROP DATABASE IF EXISTS {TEST_DB}"))
            await conn.execute(text(f"CREATE DATABASE {TEST_DB}"))
        await engine.dispose()

        test_engine = create_async_engine(TEST_URL)
        async with test_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        await test_engine.dispose()

    async def _teardown():
        engine = create_async_engine(ADMIN_URL, isolation_level="AUTOCOMMIT")
        async with engine.connect() as conn:
            await conn.execute(
                text(
                    f"SELECT pg_terminate_backend(pid) "
                    f"FROM pg_stat_activity WHERE datname = '{TEST_DB}'"
                )
            )
            await conn.execute(text(f"DROP DATABASE IF EXISTS {TEST_DB}"))
        await engine.dispose()

    run(_setup())
    yield
    run(_teardown())


# ---------------------------------------------------------------------------
# Per-test async session (sync fixture, but yields an AsyncSession)
# ---------------------------------------------------------------------------
@pytest.fixture()
def session(run):
    """Provide a clean AsyncSession per test.  Truncate all tables after."""
    engine = create_async_engine(TEST_URL)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    sess = run(factory().__aenter__())
    yield sess
    run(sess.close())

    async def _truncate():
        async with engine.begin() as conn:
            for table in reversed(Base.metadata.sorted_tables):
                await conn.execute(text(f'TRUNCATE TABLE "{table.name}" CASCADE'))
        await engine.dispose()

    run(_truncate())


# ---------------------------------------------------------------------------
# Telegram mock helpers
# ---------------------------------------------------------------------------
def _make_user(user_id: int = 111, first_name: str = "Test", username: str = "testuser"):
    user = MagicMock()
    user.id = user_id
    user.first_name = first_name
    user.full_name = first_name
    user.username = username
    user.is_bot = False
    return user


def make_message(
    text_: str,
    user_id: int = 111,
    first_name: str = "Test",
    username: str = "testuser",
):
    msg = AsyncMock()
    msg.text = text_
    msg.from_user = _make_user(user_id, first_name, username)
    msg.answer = AsyncMock()
    msg.chat = MagicMock()
    msg.chat.id = user_id
    return msg


def make_callback_query(
    data: str,
    user_id: int = 111,
    first_name: str = "Test",
    username: str = "testuser",
):
    cb = AsyncMock()
    cb.data = data
    cb.from_user = _make_user(user_id, first_name, username)
    cb.answer = AsyncMock()
    cb.message = AsyncMock()
    cb.message.edit_text = AsyncMock()
    return cb
