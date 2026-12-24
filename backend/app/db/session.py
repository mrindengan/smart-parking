"""The way into the database.

Pattern file for every write: `with unit_of_work(engine) as db:`. This is the only module that
commits, so no caller can save half an action (tests/unit/test_code_rules.py enforces it).
"""

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session


def make_engine(url: str | URL) -> Engine:
    # Without a timeout, a database that does not answer would hang the caller.
    # pool_pre_ping: a connection kept for reuse is dead after a database restart; test it first.
    return create_engine(url, connect_args={"connect_timeout": 2}, pool_pre_ping=True)


@contextmanager
def unit_of_work(engine: Engine) -> Iterator[Session]:
    """One action, one transaction: all of it is saved, or nothing."""
    # begin() commits when the block ends, and rolls back and re-raises when it fails.
    # expire_on_commit=False: what was loaded stays readable after the block.
    with Session(engine, expire_on_commit=False) as session, session.begin():
        yield session
