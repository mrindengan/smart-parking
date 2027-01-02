"""Rule S: the seed (examples S1 to S5)."""

import pytest
from sqlalchemy import Engine, func, insert, select, update
from sqlalchemy.engine import make_url

from app.db.local import require_local
from app.db.models import (
    AppUser,
    Base,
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
from tools.seed import seed

LOCAL_HOSTS = ["127.0.0.1", "localhost", "[::1]", "postgres"]
REMOTE = "postgresql+psycopg://u:p@db.example.com:5432/smart_parking"

# docs/test-plan.md section 4.
EXPECTED_ROWS = {
    "tenant": 1,
    "lot": 1,
    "bay": 4,
    "device": 2,
    "device_bay": 8,
    "app_user": 4,
    "tenant_operator": 2,
    "vehicle": 2,
    "bay_state": 4,
}
EXPECTED_CHANNELS = [(0, "B1"), (1, "B2"), (2, "B3"), (3, "B4")]


def rows_per_table(engine: Engine) -> dict[str, int]:
    """Every table that holds at least one row."""
    with engine.connect() as db:
        counts = {
            name: db.execute(select(func.count()).select_from(table)).scalar_one()
            for name, table in Base.metadata.tables.items()
        }
    return {name: count for name, count in counts.items() if count}


def test_s1_the_seed_fills_the_test_lot(engine: Engine) -> None:
    seed(engine)

    assert rows_per_table(engine) == EXPECTED_ROWS
    with engine.connect() as db:
        assert db.execute(select(Lot.name)).scalar_one() == "Bench"
        devices = db.execute(select(Device.id).order_by(Device.id))
        assert list(devices.scalars()) == ["nd-0001", "nd-0002"]
        channels = db.execute(
            select(DeviceBay.channel, Bay.label)
            .join(Bay, Bay.id == DeviceBay.bay_id)
            .where(DeviceBay.function == "sense")
            .order_by(DeviceBay.channel)
        )
        assert [tuple(row) for row in channels] == EXPECTED_CHANNELS
        roles = db.execute(select(TenantOperator.role).order_by(TenantOperator.role))
        assert list(roles.scalars()) == ["owner", "staff"]
        owners = db.execute(select(Vehicle.owner_user_id))
        assert len(set(owners.scalars())) == 2  # two drivers, one vehicle each


def test_s2_a_second_run_repairs_the_fixtures_and_touches_nothing_else(
    engine: Engine,
) -> None:
    seed(engine)
    with unit_of_work(engine) as db:
        db.add(Tenant(name="not a fixture"))
        db.execute(update(Lot).values(name="renamed by hand"))
        db.execute(update(BayState).values(state="free", sv=7))

    seed(engine)

    assert rows_per_table(engine) == {**EXPECTED_ROWS, "tenant": 2}
    with engine.connect() as db:
        lot = db.execute(select(Lot.name, Lot.created_at, Lot.updated_at)).one()
        assert lot.name == "Bench"
        assert lot.updated_at > lot.created_at
        states = db.execute(select(BayState.state, BayState.sv)).all()
        assert [tuple(row) for row in states] == [("free", 7)] * 4


def test_s2_a_second_run_brings_back_what_was_switched_off_or_deleted(
    engine: Engine,
) -> None:
    seed(engine)
    with unit_of_work(engine) as db:
        db.execute(update(Tenant).values(settings={"booking_gap_min": 1}))
        db.execute(update(Bay).values(is_active=False))
        db.execute(
            update(AppUser).values(is_platform_admin=True, deleted_at=func.now())
        )
        db.execute(update(Vehicle).values(deleted_at=func.now()))

    seed(engine)

    with engine.connect() as db:
        assert db.execute(select(Tenant.settings)).scalar_one() == {}
        assert db.execute(select(Bay.is_active)).scalars().all() == [True] * 4
        users = db.execute(select(AppUser.is_platform_admin, AppUser.deleted_at))
        assert [tuple(row) for row in users] == [(False, None)] * 4
        assert db.execute(select(Vehicle.deleted_at)).scalars().all() == [None] * 2


@pytest.mark.parametrize("variable", ["PGHOSTADDR", "PGSERVICE"])
def test_s3_a_machine_setting_that_can_redirect_is_refused(
    variable: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(variable, "203.0.113.1")

    with pytest.raises(SystemExit) as stopped:
        require_local(make_url("postgresql+psycopg://u:p@127.0.0.1:5433/smart_parking"))

    assert variable in str(stopped.value)


@pytest.mark.parametrize("host", LOCAL_HOSTS)
def test_s3_a_local_database_is_accepted(host: str) -> None:
    require_local(make_url(f"postgresql+psycopg://u:p@{host}:5433/smart_parking"))


def test_s3_the_seed_refuses_any_other_host_and_names_it() -> None:
    with pytest.raises(SystemExit) as stopped:
        seed(make_engine(REMOTE))

    assert "db.example.com" in str(stopped.value)


@pytest.mark.parametrize("setting", ["host", "hostaddr", "service"])
def test_s3_the_seed_refuses_a_setting_that_can_overrule_the_host(setting: str) -> None:
    # 203.0.113.1 is reserved for examples: nothing answers there.
    url = f"postgresql+psycopg://u:p@127.0.0.1:5433/smart_parking?{setting}=203.0.113.1"

    with pytest.raises(SystemExit) as stopped:
        seed(make_engine(url))

    assert setting in str(stopped.value)
    assert "203.0.113.1" not in str(stopped.value)


def test_s4_a_new_bay_starts_as_unknown_with_nothing_filled_in(engine: Engine) -> None:
    seed(engine)

    with engine.connect() as db:
        states = db.execute(
            select(
                BayState.state,
                BayState.occupied,
                BayState.source,
                BayState.confidence,
                BayState.sv,
            )
        ).all()

    assert [tuple(row) for row in states] == [("unknown", None, None, None, 0)] * 4


@pytest.mark.parametrize(
    ("email", "plate", "named"),
    [
        ("someone@example.test", "D1001TST", "D1001TST"),
        ("driver1@example.test", "D9999ZZZ", "driver1@example.test"),
    ],
    ids=["a plate is taken", "an email is taken"],
)
def test_s5_a_taken_plate_or_email_stops_the_seed_before_it_writes(
    engine: Engine, email: str, plate: str, named: str
) -> None:
    with unit_of_work(engine) as db:
        db.execute(
            insert(AppUser).values(id="not-a-fixture", email=email, display_name="X")
        )
        db.execute(
            insert(Vehicle).values(
                owner_user_id="not-a-fixture",
                plate=plate,
                plate_display=plate,
                kind="car",
            )
        )

    with pytest.raises(SystemExit) as stopped:
        seed(engine)

    assert named in str(stopped.value)
    assert rows_per_table(engine) == {"app_user": 1, "vehicle": 1}


def test_s5_an_email_taken_in_other_capitals_also_stops_the_seed(
    engine: Engine,
) -> None:
    taken = "Driver1@Example.test"
    with unit_of_work(engine) as db:
        db.execute(
            insert(AppUser).values(id="not-a-fixture", email=taken, display_name="X")
        )

    with pytest.raises(SystemExit) as stopped:
        seed(engine)

    assert taken in str(stopped.value)
    assert rows_per_table(engine) == {"app_user": 1}
