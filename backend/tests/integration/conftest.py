"""Every integration test that uses the database starts with empty tables."""

import pytest
from sqlalchemy import text

from app.db.models import Base


@pytest.fixture(autouse=True)
def empty_tables(request: pytest.FixtureRequest) -> None:
    # A test that asks for no database must run without Postgres (rule T1).
    if "engine" not in request.fixturenames:
        return
    names = ", ".join(Base.metadata.tables)
    with request.getfixturevalue("engine").begin() as db:
        db.execute(text(f"TRUNCATE {names} CASCADE"))
