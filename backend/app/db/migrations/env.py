"""How Alembic reaches the database.

A caller (the tests) may pass a connection in config.attributes["connection"]; otherwise the address
comes from load_settings(). The address is never turned into text, which would hide the password.
"""

import logging
from typing import Literal

from alembic import context
from alembic.autogenerate.api import AutogenContext
from sqlalchemy import Connection

from app.db.models import Base, UtcDateTime
from app.db.session import make_engine
from app.settings import load_settings


def render_item(
    kind: str, item: object, autogen_context: AutogenContext
) -> str | Literal[False]:
    """A migration must not import app code, which changes later: write the plain column type."""
    if kind == "type" and isinstance(item, UtcDateTime):
        return "sa.DateTime(timezone=True)"
    return False  # Alembic's own way.


def run(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        render_item=render_item,
        compare_server_default=True,  # off by default; M4 must notice a changed default too
    )
    with context.begin_transaction():
        context.run_migrations()


passed: Connection | None = context.config.attributes.get("connection")
if passed is not None:
    run(passed)
else:
    # So that a person at the command line sees which migration ran.
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    engine = make_engine(load_settings().database_url)
    with engine.connect() as connection:
        run(connection)
    engine.dispose()
