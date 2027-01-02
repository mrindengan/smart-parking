"""Rule K: the database itself refuses bad rows (examples K1 to K17).

Pattern file for every database rule: one table of cases. Each case prepares some rows, tries one
statement, and names the rule that must refuse it (None: it must be accepted). Naming the rule
matters: a row refused for another reason does not count.
"""

import uuid
from collections.abc import Callable
from datetime import UTC, datetime

import psycopg
import pytest
from _pytest.mark.structures import ParameterSet
from sqlalchemy import Engine, Executable, delete, insert, update
from sqlalchemy.exc import IntegrityError, StatementError

from app.db import models as m

# A building A with two bays, and a building B to point across.
TENANT_A, TENANT_B = uuid.UUID(int=1), uuid.UUID(int=2)
LOT_A, LOT_B = uuid.UUID(int=11), uuid.UUID(int=12)
BAY_A, BAY_A2, BAY_B = uuid.UUID(int=21), uuid.UUID(int=22), uuid.UUID(int=23)
NEW_ID = uuid.UUID(int=99)
DEVICE_A, DEVICE_B = "nd-a", "nd-b"
DRIVER, OTHER_DRIVER = "driver-1", "driver-2"
CAR_1, CAR_2 = uuid.UUID(int=31), uuid.UUID(int=32)
BOOKING = uuid.UUID(int=41)


def at(hour: int, minute: int = 0) -> datetime:
    return datetime(2027, 1, 4, hour, minute, tzinfo=UTC)


# The first booking runs 10:00 to 11:00 and blocks its bay until 11:15 (a 15 minute gap).
NINE, NINE_45, TEN, ELEVEN = at(9), at(9, 45), at(10), at(11)
ELEVEN_15, TWELVE, TWELVE_15 = at(11, 15), at(12), at(12, 15)


def user(key: str, email: str) -> Executable:
    return insert(m.AppUser).values(id=key, email=email, display_name=key)


def bay(
    key: uuid.UUID,
    label: str,
    *,
    lot: uuid.UUID = LOT_A,
    tenant: uuid.UUID = TENANT_A,
    kind: str = "car",
) -> Executable:
    return insert(m.Bay).values(
        id=key, tenant_id=tenant, lot_id=lot, label=label, kind=kind
    )


def device(
    key: str,
    *,
    lot: uuid.UUID = LOT_A,
    tenant: uuid.UUID = TENANT_A,
    role: str = "sensor",
    status: str = "provisioned",
) -> Executable:
    return insert(m.Device).values(
        id=key, tenant_id=tenant, lot_id=lot, role=role, status=status
    )


def mapping(
    *,
    device_id: str = DEVICE_A,
    bay_id: uuid.UUID = BAY_A,
    tenant: uuid.UUID = TENANT_A,
    channel: int = 0,
    function: str = "sense",
) -> Executable:
    return insert(m.DeviceBay).values(
        device_id=device_id,
        bay_id=bay_id,
        tenant_id=tenant,
        channel=channel,
        function=function,
    )


def vehicle(
    key: uuid.UUID, plate: str, *, owner: str = DRIVER, kind: str = "car"
) -> Executable:
    return insert(m.Vehicle).values(
        id=key, owner_user_id=owner, plate=plate, plate_display=plate, kind=kind
    )


def operator(*, role: str) -> Executable:
    return insert(m.TenantOperator).values(
        user_id=DRIVER, tenant_id=TENANT_A, role=role
    )


def booking(
    *,
    key: uuid.UUID | None = None,
    bay_id: uuid.UUID = BAY_A,
    tenant: uuid.UUID = TENANT_A,
    car: uuid.UUID = CAR_1,
    starts: datetime = TEN,
    ends: datetime = ELEVEN,
    blocked: datetime = ELEVEN_15,
    status: str = "pending",
) -> Executable:
    return insert(m.Reservation).values(
        id=key or uuid.uuid7(),
        tenant_id=tenant,
        bay_id=bay_id,
        vehicle_id=car,
        user_id=DRIVER,
        starts_at=starts,
        ends_at=ends,
        blocked_until=blocked,
        status=status,
    )


def over_booking(status: str) -> Executable:
    """A booking with a time at which it was over."""
    return insert(m.Reservation).values(
        tenant_id=TENANT_A,
        bay_id=BAY_A,
        vehicle_id=CAR_1,
        user_id=DRIVER,
        starts_at=TEN,
        ends_at=ELEVEN,
        blocked_until=ELEVEN_15,
        status=status,
        over_at=at(10, 30),
    )


def check_in(
    *,
    bay_id: uuid.UUID = BAY_A,
    tenant: uuid.UUID = TENANT_A,
    kind: str = "in",
    method: str = "app",
) -> Executable:
    return insert(m.CheckIn).values(
        tenant_id=tenant,
        reservation_id=BOOKING,
        bay_id=bay_id,
        kind=kind,
        method=method,
    )


def event(
    *,
    bay_id: uuid.UUID = BAY_A,
    tenant: uuid.UUID = TENANT_A,
    source: str = "sensor",
    device_id: str | None = None,
) -> Executable:
    return insert(m.OccupancyEvent).values(
        tenant_id=tenant,
        bay_id=bay_id,
        occupied=True,
        source=source,
        device_id=device_id,
    )


def change(
    *,
    boot_id: str | None = "boot-1",
    seq: int | None = 1,
    device_id: str | None = DEVICE_A,
    ts: datetime | None = TEN,
    origin: str = "change",
) -> Executable:
    """A line in the diary that came from a message of a sensor."""
    return insert(m.OccupancyEvent).values(
        tenant_id=TENANT_A,
        bay_id=BAY_A,
        occupied=True,
        source="sensor",
        device_id=device_id,
        boot_id=boot_id,
        device_seq=seq,
        device_ts=ts,
        origin=origin,
    )


def device_message(
    *, tenant: uuid.UUID = TENANT_A, kind: str = "heartbeat"
) -> Executable:
    return insert(m.DeviceMessage).values(
        tenant_id=tenant,
        device_id=DEVICE_A,
        kind=kind,
        boot_id="boot-1",
        counts=True,
        device_ts=TEN,
        received_at=TEN,
    )


def alert(
    *,
    bay_id: uuid.UUID = BAY_A,
    tenant: uuid.UUID = TENANT_A,
    kind: str = "unverified",
    began: datetime = TEN,
    ended: datetime | None = None,
) -> Executable:
    return insert(m.Alert).values(
        tenant_id=tenant,
        bay_id=bay_id,
        kind=kind,
        reservation_id=BOOKING,
        began_at=began,
        ended_at=ended,
    )


def bay_state(
    *,
    bay_id: uuid.UUID = BAY_A,
    tenant: uuid.UUID = TENANT_A,
    state: str = "free",
    source: str | None = None,
    confidence: float | None = None,
    reservation_id: uuid.UUID | None = None,
) -> Executable:
    return insert(m.BayState).values(
        bay_id=bay_id,
        tenant_id=tenant,
        state=state,
        source=source,
        confidence=confidence,
        reservation_id=reservation_id,
    )


DELETE_BAY_A = delete(m.Bay).where(m.Bay.id == BAY_A)
DELETE_CAR_1 = update(m.Vehicle).where(m.Vehicle.id == CAR_1).values(deleted_at=TEN)
DELETE_DRIVER = update(m.AppUser).where(m.AppUser.id == DRIVER).values(deleted_at=TEN)


def case(
    name: str,
    attempt: Executable,
    rule: str | None,
    *before: Executable,
) -> ParameterSet:
    return pytest.param(before, attempt, rule, id=name)


def words(
    column: str,
    row: Callable[[str], Executable],
    allowed: str,
    other: str,
    *before: Executable,
) -> list[ParameterSet]:
    """Every allowed word is accepted, and one other word is refused (K14)."""
    rule = f"ck_{column.replace('.', '_')}_words"
    accepted = [
        case(f"K14 {column}={word}", row(word), None, *before)
        for word in allowed.split()
    ]
    return [*accepted, case(f"K14 {column}={other}", row(other), rule, *before)]


OVERLAP = "ex_reservation_bay_overlap"
TWICE = "uq_reservation_active_vehicle"
LATER = booking(car=CAR_2, starts=ELEVEN, ends=TWELVE, blocked=TWELVE_15)
OTHER_BAY_LATER = booking(bay_id=BAY_A2, starts=TWELVE, ends=at(13), blocked=at(13, 15))

BOOKING_CASES = [
    case("K1 pending blocks: starts inside the gap", LATER, OVERLAP, booking()),
    case("K1 active blocks", LATER, OVERLAP, booking(status="active")),
    case("K1 the same hours", booking(car=CAR_2), OVERLAP, booking()),
    case(
        "K2 starts exactly when the bay is free again",
        booking(car=CAR_2, starts=ELEVEN_15, ends=TWELVE, blocked=TWELVE_15),
        None,
        booking(),
    ),
    case(
        "K2 blocks exactly until the other one starts",
        booking(car=CAR_2, starts=NINE, ends=NINE_45, blocked=TEN),
        None,
        booking(),
    ),
    *[
        case(
            f"K3 a {status} booking is out of the way",
            LATER,
            None,
            booking(status=status),
        )
        for status in ("cancelled", "missed", "completed", "expired")
    ],
    case("K4 one car, a second pending booking", OTHER_BAY_LATER, TWICE, booking()),
    case(
        "K4 one car, while one is active",
        OTHER_BAY_LATER,
        TWICE,
        booking(status="active"),
    ),
    case(
        "K4 one car, after the first is completed",
        OTHER_BAY_LATER,
        None,
        booking(status="completed"),
    ),
    case(
        "K5 two bays at the same time",
        booking(bay_id=BAY_A2, car=CAR_2),
        None,
        booking(),
    ),
    case(
        "K6 a bay that does not exist",
        booking(bay_id=NEW_ID),
        "fk_reservation_bay_id_tenant_id_bay",
    ),
    case("K7 ends when it starts", booking(ends=TEN), "ck_reservation_times"),
    case(
        "K7 free again before it ends",
        booking(blocked=at(10, 45)),
        "ck_reservation_times",
    ),
]

# K8: one case for each link between two building-owned rows.
CROSS_BUILDING_CASES = [
    case(
        "K8 bay to lot",
        bay(NEW_ID, "X1", tenant=TENANT_B),
        "fk_bay_lot_id_tenant_id_lot",
    ),
    case(
        "K8 device to lot",
        device("nd-x", tenant=TENANT_B),
        "fk_device_lot_id_tenant_id_lot",
    ),
    case(
        "K8 device_bay to device",
        mapping(bay_id=BAY_B, tenant=TENANT_B),
        "fk_device_bay_device_id_tenant_id_device",
    ),
    case(
        "K8 device_bay to bay",
        mapping(device_id=DEVICE_B, tenant=TENANT_B),
        "fk_device_bay_bay_id_tenant_id_bay",
    ),
    case(
        "K8 reservation to bay",
        booking(tenant=TENANT_B),
        "fk_reservation_bay_id_tenant_id_bay",
    ),
    case(
        "K8 check_in to reservation",
        check_in(bay_id=BAY_B, tenant=TENANT_B),
        "fk_check_in_reservation_id_tenant_id_reservation",
        booking(key=BOOKING),
    ),
    case(
        "K8 check_in to bay",
        check_in(tenant=TENANT_B),
        "fk_check_in_bay_id_tenant_id_bay",
        booking(key=BOOKING, bay_id=BAY_B, tenant=TENANT_B),
    ),
    case(
        "K8 occupancy_event to bay",
        event(tenant=TENANT_B),
        "fk_occupancy_event_bay_id_tenant_id_bay",
    ),
    case(
        "K8 occupancy_event to device",
        event(bay_id=BAY_B, tenant=TENANT_B, device_id=DEVICE_A),
        "fk_occupancy_event_device_id_tenant_id_device",
    ),
    case(
        "K8 bay_state to bay",
        bay_state(tenant=TENANT_B),
        "fk_bay_state_bay_id_tenant_id_bay",
    ),
    case(
        "K8 bay_state to reservation",
        bay_state(bay_id=BAY_B, tenant=TENANT_B, reservation_id=BOOKING),
        "fk_bay_state_reservation_id_tenant_id_reservation",
        booking(key=BOOKING),
    ),
    case(
        "K8 device_message to device",
        device_message(tenant=TENANT_B),
        "fk_device_message_device_id_tenant_id_device",
    ),
    case(
        "K8 alert to bay",
        alert(tenant=TENANT_B),
        "fk_alert_bay_id_tenant_id_bay",
        booking(key=BOOKING, bay_id=BAY_B, tenant=TENANT_B),
    ),
    case(
        "K8 alert to reservation",
        alert(bay_id=BAY_B, tenant=TENANT_B),
        "fk_alert_reservation_id_tenant_id_reservation",
        booking(key=BOOKING),
    ),
]

CHANNEL = "ck_device_bay_channel_range"
CONFIDENCE = "ck_bay_state_confidence_range"
PLATE = "ck_vehicle_plate_normalised"

ROW_CASES = [
    case("K9 the same label twice in a lot", bay(NEW_ID, "A1"), "uq_bay_lot_id_label"),
    case(
        "K9 the same label in another lot",
        bay(NEW_ID, "A1", lot=LOT_B, tenant=TENANT_B),
        None,
    ),
    case(
        "K10 one channel and function on two bays",
        mapping(bay_id=BAY_A2),
        "pk_device_bay",
        mapping(),
    ),
    case(
        "K10 one channel, the other function",
        mapping(bay_id=BAY_A2, function="indicate"),
        None,
        mapping(),
    ),
    case(
        "K11 delete a bay with a booking",
        DELETE_BAY_A,
        "fk_reservation_bay_id_tenant_id_bay",
        booking(),
    ),
    case(
        "K11 delete a bay with an event",
        DELETE_BAY_A,
        "fk_occupancy_event_bay_id_tenant_id_bay",
        event(),
    ),
    case(
        "K11 delete a bay with a state",
        DELETE_BAY_A,
        "fk_bay_state_bay_id_tenant_id_bay",
        bay_state(),
    ),
    case(
        "K12 a plate in use",
        vehicle(NEW_ID, "D1ABC", owner=OTHER_DRIVER),
        "uq_vehicle_plate",
    ),
    case(
        "K12 the plate of a deleted vehicle",
        vehicle(NEW_ID, "D1ABC", owner=OTHER_DRIVER),
        None,
        DELETE_CAR_1,
    ),
    case("K15 channel 0", mapping(channel=0), None),
    case("K15 channel 7", mapping(channel=7), None),
    case("K15 channel 8", mapping(channel=8), CHANNEL),
    case("K15 channel -1", mapping(channel=-1), CHANNEL),
    case("K15 confidence 0", bay_state(confidence=0.0), None),
    case("K15 confidence 1", bay_state(confidence=1.0), None),
    case("K15 confidence 1.5", bay_state(confidence=1.5), CONFIDENCE),
    case("K15 confidence -0.1", bay_state(confidence=-0.1), CONFIDENCE),
    case("K16 as typed", vehicle(NEW_ID, "d 1234-abc"), PLATE),
    case("K16 lowercase", vehicle(NEW_ID, "d1234abc"), PLATE),
    case("K16 a space", vehicle(NEW_ID, "D 1234ABC"), PLATE),
    case("K16 a hyphen", vehicle(NEW_ID, "D1234-ABC"), PLATE),
    case("K16 empty", vehicle(NEW_ID, ""), PLATE),
    case("K16 a tab", vehicle(NEW_ID, "D1234\tABC"), PLATE),
    case(
        "K17 the same email in other capitals",
        user("driver-3", "One@Example.test"),
        "uq_app_user_email",
    ),
    case(
        "K17 the email of a living account",
        user("driver-3", "one@example.test"),
        "uq_app_user_email",
    ),
    case(
        "K17 the email of a deleted account",
        user("driver-3", "one@example.test"),
        None,
        DELETE_DRIVER,
    ),
]

COMPLETE = "ck_occupancy_event_change_complete"
COUNTED_ONCE = "uq_occupancy_event_change"
OPEN_ONCE = "uq_alert_open"
OVER = "ck_reservation_over_at"

# Migration 002 (SPEC m1-04, section 4.4).
ROW_CASES += [
    case("K18 the same change message twice", change(), COUNTED_ONCE, change()),
    case("K18 the same number of another start", change(boot_id="2"), None, change()),
    case("K18 the next number", change(seq=2), None, change()),
    case("K18 a repair with that number", change(origin="repair"), None, change()),
    case("K19 a change without a start number", change(boot_id=None), COMPLETE),
    case("K19 a change without a number", change(seq=None), COMPLETE),
    case("K19 a change without a sensor", change(device_id=None), COMPLETE),
    case("K19 a change without the sensor's time", change(ts=None), COMPLETE),
    case("K19 a repair without a number", change(seq=None, origin="repair"), None),
    case(
        "K20 two open alerts of one kind",
        alert(began=ELEVEN),
        OPEN_ONCE,
        *(booking(key=BOOKING), alert()),
    ),
    case(
        "K20 again after the first one ended",
        alert(began=ELEVEN),
        None,
        *(booking(key=BOOKING), alert(ended=at(10, 30))),
    ),
    case(
        "K20 another kind",
        alert(kind="overstay"),
        None,
        *(booking(key=BOOKING), alert()),
    ),
    case(
        "K20 ends before it began",
        alert(ended=NINE),
        "ck_alert_times",
        booking(key=BOOKING),
    ),
    case("K20 ends when it began", alert(ended=TEN), None, booking(key=BOOKING)),
    case(
        "K21 a second sensing channel for a bay",
        mapping(channel=1),
        "uq_device_bay_sensing",
        mapping(),
    ),
    case(
        "K21 a sign for a bay that has a sensor",
        mapping(channel=1, function="indicate"),
        None,
        mapping(),
    ),
    *[
        case(f"K22 a {status} booking that is over", over_booking(status), rule)
        for status, rule in [
            *(("pending", OVER), ("active", OVER)),
            *(("completed", None), ("cancelled", None), ("missed", None)),
        ]
    ],
]

# The words of docs/openapi.yaml.
SOURCES = "sensor camera manual reservation"
BAY_STATES = (
    "free reserved_empty occupied_verified occupied_unverified wrong_bay unknown"
)

WORD_CASES = [
    *words(
        "bay.kind",
        lambda w: bay(NEW_ID, "X1", kind=w),
        "car motorcycle disabled",
        "truck",
    ),
    *words(
        "device.role",
        lambda w: device("nd-x", role=w),
        "sensor indicator both",
        "camera",
    ),
    *words(
        "device.status",
        lambda w: device("nd-x", status=w),
        "provisioned online offline disabled",
        "lost",
    ),
    *words(
        "device_bay.function", lambda w: mapping(function=w), "sense indicate", "blink"
    ),
    *words("tenant_operator.role", lambda w: operator(role=w), "owner staff", "admin"),
    *words(
        "vehicle.kind",
        lambda w: vehicle(NEW_ID, "D9XYZ", kind=w),
        "car motorcycle",
        "bus",
    ),
    *words(
        "reservation.status",
        lambda w: booking(status=w),
        "pending active completed cancelled missed expired",
        "booked",
    ),
    *words(
        "check_in.kind",
        lambda w: check_in(kind=w),
        "in out",
        "back",
        booking(key=BOOKING),
    ),
    *words(
        "check_in.method",
        lambda w: check_in(method=w),
        "qr app staff",
        "card",
        booking(key=BOOKING),
    ),
    *words("occupancy_event.source", lambda w: event(source=w), SOURCES, "guess"),
    *words("bay_state.state", lambda w: bay_state(state=w), BAY_STATES, "busy"),
    *words("bay_state.source", lambda w: bay_state(source=w), SOURCES, "guess"),
    *words(
        "occupancy_event.origin",
        lambda w: change(origin=w),
        "change heartbeat repair",
        "guess",
    ),
    *words(
        "device_message.kind",
        lambda w: device_message(kind=w),
        "heartbeat status",
        "occupancy",
    ),
    *words(
        "alert.kind",
        lambda w: alert(kind=w),
        "unverified wrong_bay overstay check_sensor booked_bay_closed",
        "silent",
        booking(key=BOOKING),
    ),
]


def save(engine: Engine, *statements: Executable) -> None:
    with engine.begin() as db:
        for statement in statements:
            db.execute(statement)


def refused_by(engine: Engine, statement: Executable) -> str | None:
    """The name of the rule that refused the statement, or None when it was accepted."""
    try:
        save(engine, statement)
    except IntegrityError as error:
        assert isinstance(error.orig, psycopg.Error)
        # A missing value has no rule name; it must not look like "accepted".
        return error.orig.diag.constraint_name or type(error.orig).__name__
    return None


@pytest.fixture(autouse=True)
def buildings(engine: Engine) -> None:
    save(
        engine,
        insert(m.Tenant).values(id=TENANT_A, name="A"),
        insert(m.Tenant).values(id=TENANT_B, name="B"),
        insert(m.Lot).values(id=LOT_A, tenant_id=TENANT_A, name="A", timezone="UTC"),
        insert(m.Lot).values(id=LOT_B, tenant_id=TENANT_B, name="B", timezone="UTC"),
        bay(BAY_A, "A1"),
        bay(BAY_A2, "A2"),
        bay(BAY_B, "B1", lot=LOT_B, tenant=TENANT_B),
        device(DEVICE_A),
        device(DEVICE_B, lot=LOT_B, tenant=TENANT_B),
        user(DRIVER, "one@example.test"),
        user(OTHER_DRIVER, "two@example.test"),
        vehicle(CAR_1, "D1ABC"),
        vehicle(CAR_2, "D2ABC", owner=OTHER_DRIVER),
    )


@pytest.mark.parametrize(
    ("before", "attempt", "rule"),
    [*BOOKING_CASES, *CROSS_BUILDING_CASES, *ROW_CASES, *WORD_CASES],
)
def test_k_the_database_refuses_bad_rows(
    engine: Engine,
    before: tuple[Executable, ...],
    attempt: Executable,
    rule: str | None,
) -> None:
    save(engine, *before)

    assert refused_by(engine, attempt) == rule


def test_k13_a_time_without_a_time_zone_is_refused_before_the_database(
    engine: Engine,
) -> None:
    with pytest.raises(StatementError, match="time zone"):
        save(engine, booking(starts=TEN.replace(tzinfo=None)))
