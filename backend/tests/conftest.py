"""The databases the tests use (rule T1).

Pattern file: a test that needs Postgres asks for `database_url` or `engine`. The tests never touch
the development database: each run drops and creates two databases of its own on the same server.
Tests that ask for neither fixture run without Postgres.
"""

from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Connection, Engine, text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import OperationalError

from app.db.local import require_local
from app.db.session import make_engine
from app.settings import load_settings

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"

TEST_DATABASE = "smart_parking_test"
MIGRATIONS_DATABASE = "smart_parking_test_migrations"
# The only two databases that are ever dropped.
OWN_DATABASES = (TEST_DATABASE, MIGRATIONS_DATABASE)


@pytest.fixture(scope="session")
def server_url() -> URL:
    """The address from DATABASE_URL, after both test databases were created fresh."""
    url = make_url(load_settings().database_url)
    require_local(url)
    # "postgres" is the maintenance database: you cannot drop a database from inside it.
    admin = make_engine(url.set(database="postgres"))
    try:
        # DROP and CREATE DATABASE refuse to run inside a transaction.
        with admin.connect().execution_options(isolation_level="AUTOCOMMIT") as db:
            for name in OWN_DATABASES:
                db.execute(text(f"DROP DATABASE IF EXISTS {name} WITH (FORCE)"))
                db.execute(text(f"CREATE DATABASE {name}"))
    except OperationalError:
        # "from None": pytest prints this line only, not the driver's traceback above it.
        raise pytest.fail.Exception(
            f"Postgres is not reachable at {url.host}:{url.port}. "
            "Start it with `docker compose up -d postgres`. "
            "If it is already running, check the password in backend/.env.",
            pytrace=False,
        ) from None
    finally:
        admin.dispose()
    return url


@pytest.fixture(scope="session")
def database_url(server_url: URL) -> URL:
    return server_url.set(database=TEST_DATABASE)


@pytest.fixture(scope="session")
def migrations_url(server_url: URL) -> URL:
    return server_url.set(database=MIGRATIONS_DATABASE)


@pytest.fixture(scope="session")
def alembic_config() -> Callable[[Connection], Config]:
    """Alembic's settings, told to work on a connection the test already has."""

    def config_for(connection: Connection) -> Config:
        config = Config(str(ALEMBIC_INI))
        config.attributes["connection"] = connection
        return config

    return config_for


@pytest.fixture(scope="session")
def engine(
    database_url: URL, alembic_config: Callable[[Connection], Config]
) -> Iterator[Engine]:
    """The test database with every migration applied."""
    engine = make_engine(database_url)
    with engine.begin() as connection:
        command.upgrade(alembic_config(connection), "head")
    yield engine
    engine.dispose()
