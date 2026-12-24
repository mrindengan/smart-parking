"""Fill the test lot. From backend/:  uv run python -m tools.seed

Pattern file for every helper script: it runs as `python -m tools.<name>`, refuses a database that
is not local, and can run twice.
"""

from sqlalchemy import Engine, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.local import require_local
from app.db.models import (
    AppUser,
    Bay,
    BayState,
    Device,
    DeviceBay,
    Lot,
    Tenant,
    TenantOperator,
    Vehicle,
)
from app.db.session import make_engine, unit_of_work
from app.settings import load_settings
from tests.fixtures import bench

# Parents before children. The last part names the columns that identify a row already there.
FIXTURES = (
    (Tenant, bench.TENANTS, ["id"]),
    (Lot, bench.LOTS, ["id"]),
    (Bay, bench.BAYS, ["id"]),
    (Device, bench.DEVICES, ["id"]),
    (DeviceBay, bench.DEVICE_BAYS, ["device_id", "channel", "function"]),
    (AppUser, bench.USERS, ["id"]),
    (TenantOperator, bench.OPERATORS, ["user_id", "tenant_id"]),
    (Vehicle, bench.VEHICLES, ["id"]),
)


def _refuse_if_taken(db: Session) -> None:
    """A plate or email of a fixture must not belong to a living row that is not a fixture."""
    taken: list[str] = []
    for model, column, rows in (
        (Vehicle, Vehicle.plate, bench.VEHICLES),
        (AppUser, AppUser.email, bench.USERS),
    ):
        # Capitals do not count: the database treats both spellings of an email as one.
        query = select(column).where(
            func.lower(column).in_([str(row[column.key]).lower() for row in rows]),
            model.id.not_in([row["id"] for row in rows]),
            model.deleted_at.is_(None),
        )
        taken += db.scalars(query)
    if taken:
        raise SystemExit(
            "Nothing was seeded. Already used by a row that is not part of the test lot: "
            + ", ".join(taken)
        )


def seed(engine: Engine) -> None:
    require_local(engine.url)
    with unit_of_work(engine) as db:
        _refuse_if_taken(db)
        for model, rows, key in FIXTURES:
            statement = insert(model).values(rows)
            changes = {
                name: statement.excluded[name] for name in rows[0] if name not in key
            }
            # A row that is already there is put back to the fixture's values.
            db.execute(
                statement.on_conflict_do_update(
                    index_elements=key, set_={**changes, "updated_at": func.now()}
                )
            )
        # A bay's state is only created, never overwritten: its version (sv) must not go back.
        states = [
            {"bay_id": bay["id"], "tenant_id": bay["tenant_id"], "state": "unknown"}
            for bay in bench.BAYS
        ]
        db.execute(insert(BayState).values(states).on_conflict_do_nothing())


if __name__ == "__main__":
    engine = make_engine(load_settings().database_url)
    seed(engine)
    engine.dispose()
    print(f"Seeded the test lot: {len(bench.BAYS)} bays.")
