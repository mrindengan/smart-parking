"""The 16 tables (docs/architecture.md section 6, ADR-008; SPEC m1-04 section 4.4).

Pattern file for every table: typed columns, fixed words checked with the exact words of
docs/openapi.yaml, and (id, tenant_id) keys so a row can never point into another building.
A change here needs a new migration.
"""

import uuid
from datetime import datetime
from typing import ClassVar

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Dialect,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    MetaData,
    SmallInteger,
    Text,
    TypeDecorator,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, ExcludeConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Fixed names for keys and rules, so a later migration and a test can point at one.
NAMES = {
    "pk": "pk_%(table_name)s",
    "fk": "fk_%(table_name)s_%(column_0_N_name)s_%(referred_table_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
}


class UtcDateTime(TypeDecorator[datetime]):
    """timestamptz that refuses a time without a time zone (EC-5).

    Postgres would accept one and guess the zone from the connection's settings.
    """

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(
        self, value: datetime | None, dialect: Dialect
    ) -> datetime | None:
        if value is not None and value.utcoffset() is None:
            raise ValueError("a time needs a time zone, for example UTC")
        return value


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMES)
    type_annotation_map: ClassVar = {
        str: Text,
        datetime: UtcDateTime,
        dict[str, object]: JSONB,
    }


def _one_of(column: str, words: str) -> CheckConstraint:
    allowed = ", ".join(f"'{word}'" for word in words.split())
    return CheckConstraint(f"{column} IN ({allowed})", name=f"{column}_words")


def _same_building(column: str, table: str) -> ForeignKeyConstraint:
    """A link that also checks the building: both rows carry the same tenant_id."""
    return ForeignKeyConstraint(
        [column, "tenant_id"], [f"{table}.id", f"{table}.tenant_id"]
    )


def _target_of_same_building() -> UniqueConstraint:
    return UniqueConstraint("id", "tenant_id")


# A booking "counts" (blocks a bay and a car) only in these states.
ACTIVE_BOOKING = text("status IN ('pending', 'active')")
NOT_DELETED = text("deleted_at IS NULL")


def _uuid_key() -> Mapped[uuid.UUID]:
    return mapped_column(primary_key=True, default=uuid.uuid7)


def _now() -> Mapped[datetime]:
    return mapped_column(server_default=func.now())


class Created:
    created_at: Mapped[datetime] = _now()


class Changing(Created):
    """For tables whose rows change after they are written."""

    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now()
    )


class Tenant(Changing, Base):
    __tablename__ = "tenant"

    id: Mapped[uuid.UUID] = _uuid_key()
    name: Mapped[str]
    # Only the building's own overrides (names as in TenantSettings in openapi.yaml).
    settings: Mapped[dict[str, object]] = mapped_column(
        server_default=text("'{}'::jsonb")
    )


class Lot(Changing, Base):
    __tablename__ = "lot"
    __table_args__ = (_target_of_same_building(),)

    id: Mapped[uuid.UUID] = _uuid_key()
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenant.id"), index=True)
    name: Mapped[str]
    timezone: Mapped[str]


class Bay(Changing, Base):
    __tablename__ = "bay"
    __table_args__ = (
        _target_of_same_building(),
        _same_building("lot_id", "lot"),
        # Also the index for the link to lot.
        UniqueConstraint("lot_id", "label"),
        _one_of("kind", "car motorcycle disabled"),
    )

    id: Mapped[uuid.UUID] = _uuid_key()
    tenant_id: Mapped[uuid.UUID]
    lot_id: Mapped[uuid.UUID]
    label: Mapped[str]
    kind: Mapped[str]
    is_active: Mapped[bool] = mapped_column(server_default=text("true"))


class Device(Changing, Base):
    __tablename__ = "device"
    __table_args__ = (
        _target_of_same_building(),
        _same_building("lot_id", "lot"),
        Index(None, "lot_id", "tenant_id"),
        _one_of("role", "sensor indicator both"),
        _one_of("status", "provisioned online offline disabled"),
    )

    id: Mapped[str] = mapped_column(primary_key=True)
    tenant_id: Mapped[uuid.UUID]
    lot_id: Mapped[uuid.UUID]
    role: Mapped[str]
    firmware_version: Mapped[str | None]
    last_heartbeat_at: Mapped[datetime | None]
    status: Mapped[str]


class DeviceBay(Changing, Base):
    __tablename__ = "device_bay"
    __table_args__ = (
        _same_building("device_id", "device"),
        _same_building("bay_id", "bay"),
        Index(None, "bay_id", "tenant_id"),
        CheckConstraint("channel BETWEEN 0 AND 7", name="channel_range"),
        _one_of("function", "sense indicate"),
        # Two sensors on one bay could contradict each other.
        Index(
            "uq_device_bay_sensing",
            "bay_id",
            unique=True,
            postgresql_where=text("function = 'sense'"),
        ),
    )

    # The primary key: one channel with one function serves one bay.
    device_id: Mapped[str] = mapped_column(primary_key=True)
    channel: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    function: Mapped[str] = mapped_column(primary_key=True)
    bay_id: Mapped[uuid.UUID]
    tenant_id: Mapped[uuid.UUID]


class AppUser(Changing, Base):
    __tablename__ = "app_user"

    # The login provider's user id.
    id: Mapped[str] = mapped_column(primary_key=True)
    email: Mapped[str]
    display_name: Mapped[str]
    is_platform_admin: Mapped[bool] = mapped_column(server_default=text("false"))
    deleted_at: Mapped[datetime | None]


# One account per email, however it is capitalised. Declared here because it uses the column.
Index(
    "uq_app_user_email",
    func.lower(AppUser.email),
    unique=True,
    postgresql_where=NOT_DELETED,
)


class TenantOperator(Changing, Base):
    __tablename__ = "tenant_operator"
    __table_args__ = (_one_of("role", "owner staff"),)

    user_id: Mapped[str] = mapped_column(ForeignKey("app_user.id"), primary_key=True)
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tenant.id"), primary_key=True, index=True
    )
    role: Mapped[str]


class Vehicle(Changing, Base):
    __tablename__ = "vehicle"
    __table_args__ = (
        Index("uq_vehicle_plate", "plate", unique=True, postgresql_where=NOT_DELETED),
        # The code normalises the plate; this is the backstop.
        CheckConstraint(
            r"plate <> '' AND plate = upper(plate) AND plate !~ '[\s-]'",
            name="plate_normalised",
        ),
        _one_of("kind", "car motorcycle"),
    )

    id: Mapped[uuid.UUID] = _uuid_key()
    owner_user_id: Mapped[str] = mapped_column(ForeignKey("app_user.id"), index=True)
    # Normalised: uppercase, no spaces or hyphens. plate_display is as typed.
    plate: Mapped[str]
    plate_display: Mapped[str]
    kind: Mapped[str]
    colour: Mapped[str | None]
    deleted_at: Mapped[datetime | None]


class Reservation(Changing, Base):
    __tablename__ = "reservation"
    __table_args__ = (
        _target_of_same_building(),
        _same_building("bay_id", "bay"),
        Index(None, "bay_id", "tenant_id"),
        CheckConstraint(
            "starts_at < ends_at AND ends_at <= blocked_until", name="times"
        ),
        _one_of("status", "pending active completed cancelled missed expired"),
        CheckConstraint(
            "over_at IS NULL OR status NOT IN ('pending', 'active')", name="over_at"
        ),
        # One car, one active booking.
        Index(
            "uq_reservation_active_vehicle",
            "vehicle_id",
            unique=True,
            postgresql_where=ACTIVE_BOOKING,
        ),
        # One bay, no overlapping active bookings, also when two arrive at the same moment.
        # "[)": a booking may start exactly when the one before it frees the bay.
        ExcludeConstraint(
            ("bay_id", "="),
            (text("tstzrange(starts_at, blocked_until, '[)')"), "&&"),
            name="ex_reservation_bay_overlap",
            using="gist",
            where=ACTIVE_BOOKING,
        ),
    )

    id: Mapped[uuid.UUID] = _uuid_key()
    tenant_id: Mapped[uuid.UUID]
    bay_id: Mapped[uuid.UUID]
    vehicle_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("vehicle.id"), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("app_user.id"), index=True)
    starts_at: Mapped[datetime]
    ends_at: Mapped[datetime]
    # The end plus the gap between bookings, saved per booking (ADR-012).
    blocked_until: Mapped[datetime]
    status: Mapped[str]
    # Checked out, cancelled or saved as missed. Filled from slice 6 on.
    over_at: Mapped[datetime | None]


class CheckIn(Created, Base):
    __tablename__ = "check_in"
    __table_args__ = (
        _same_building("reservation_id", "reservation"),
        _same_building("bay_id", "bay"),
        Index(None, "reservation_id", "tenant_id"),
        Index(None, "bay_id", "tenant_id"),
        _one_of("kind", "in out"),
        _one_of("method", "qr app staff"),
    )

    id: Mapped[uuid.UUID] = _uuid_key()
    tenant_id: Mapped[uuid.UUID]
    reservation_id: Mapped[uuid.UUID]
    bay_id: Mapped[uuid.UUID]
    kind: Mapped[str]
    method: Mapped[str]
    at: Mapped[datetime] = _now()


class OccupancyEvent(Created, Base):
    """The diary: a new row for every claim that a bay changed.

    Only occurred_at may be put right later, when the server knows the sensor's start better.
    """

    __tablename__ = "occupancy_event"
    __table_args__ = (
        _same_building("bay_id", "bay"),
        _same_building("device_id", "device"),
        # A bay's history in time order.
        Index(None, "bay_id", "occurred_at"),
        Index(None, "device_id", "tenant_id"),
        # The same message twice counts once.
        Index(
            "uq_occupancy_event_change",
            *("device_id", "boot_id", "device_seq"),
            unique=True,
            postgresql_where=text("origin = 'change'"),
        ),
        _one_of("source", "sensor camera manual reservation"),
        _one_of("origin", "change heartbeat repair"),
        # Without these the rule above could not recognise a double: empty is never equal to empty.
        CheckConstraint(
            "origin <> 'change' OR (device_id IS NOT NULL AND boot_id IS NOT NULL "
            "AND device_seq IS NOT NULL AND device_ts IS NOT NULL)",
            name="change_complete",
        ),
    )

    id: Mapped[uuid.UUID] = _uuid_key()
    tenant_id: Mapped[uuid.UUID]
    bay_id: Mapped[uuid.UUID]
    occupied: Mapped[bool]
    source: Mapped[str]
    device_id: Mapped[str | None]
    # The MQTT message's seq.
    device_seq: Mapped[int | None] = mapped_column(BigInteger)
    actor_user_id: Mapped[str | None]
    # The sensor's own clock, right or wrong.
    device_ts: Mapped[datetime | None]
    received_at: Mapped[datetime] = _now()
    payload: Mapped[dict[str, object]] = mapped_column(
        server_default=text("'{}'::jsonb")
    )
    # When it really happened, on the server's clock.
    occurred_at: Mapped[datetime] = _now()
    # False when nobody knows since when: the first reading after a restart.
    time_known: Mapped[bool] = mapped_column(server_default=text("true"))
    # The number of the sensor's start, and its stopwatch: seconds since that start.
    boot_id: Mapped[str | None]
    uptime_s: Mapped[int | None] = mapped_column(BigInteger)
    # Who said it: a change message, a heartbeat, or a heartbeat that replaces a lost message.
    origin: Mapped[str | None]


class DeviceMessage(Created, Base):
    """Every heartbeat and status message, as it came."""

    __tablename__ = "device_message"
    __table_args__ = (
        _same_building("device_id", "device"),
        # Also the index for the link to device.
        Index(None, "device_id", "received_at"),
        _one_of("kind", "heartbeat status"),
    )

    id: Mapped[uuid.UUID] = _uuid_key()
    tenant_id: Mapped[uuid.UUID]
    device_id: Mapped[str]
    kind: Mapped[str]
    boot_id: Mapped[str]
    # Is it a heartbeat that we may trust? (SPEC m1-04, section 4.2, item 1)
    counts: Mapped[bool]
    device_seq: Mapped[int | None] = mapped_column(BigInteger)
    device_ts: Mapped[datetime]
    # Empty in a Last Will: the broker sends it, and nobody knows when.
    uptime_s: Mapped[int | None] = mapped_column(BigInteger)
    received_at: Mapped[datetime] = _now()
    payload: Mapped[dict[str, object]] = mapped_column(
        server_default=text("'{}'::jsonb")
    )


class Alert(Changing, Base):
    """What staff must look at, from the look that found it to the look that no longer did."""

    __tablename__ = "alert"
    __table_args__ = (
        _same_building("bay_id", "bay"),
        _same_building("reservation_id", "reservation"),
        Index(None, "bay_id", "tenant_id"),
        Index(None, "reservation_id", "tenant_id"),
        # A restart or a second look may not open the same alert again.
        Index(
            "uq_alert_open",
            *("bay_id", "kind", "reservation_id"),
            unique=True,
            postgresql_where=text("ended_at IS NULL"),
        ),
        _one_of("kind", "unverified wrong_bay overstay check_sensor booked_bay_closed"),
        CheckConstraint("ended_at >= began_at", name="times"),
    )

    id: Mapped[uuid.UUID] = _uuid_key()
    tenant_id: Mapped[uuid.UUID]
    bay_id: Mapped[uuid.UUID]
    kind: Mapped[str]
    reservation_id: Mapped[uuid.UUID]
    began_at: Mapped[datetime]
    ended_at: Mapped[datetime | None]


class ServerRun(Base):
    """When the server was alive, so that the gaps can be counted (SPEC m1-04, M36)."""

    __tablename__ = "server_run"

    id: Mapped[uuid.UUID] = _uuid_key()
    started_at: Mapped[datetime]
    alive_at: Mapped[datetime]


class BayState(Changing, Base):
    """The whiteboard: one row per bay, what it is now."""

    __tablename__ = "bay_state"
    __table_args__ = (
        _same_building("bay_id", "bay"),
        _same_building("reservation_id", "reservation"),
        Index(None, "reservation_id", "tenant_id"),
        _one_of(
            "state",
            "free reserved_empty occupied_verified occupied_unverified wrong_bay unknown",
        ),
        _one_of("source", "sensor camera manual reservation"),
        CheckConstraint("confidence BETWEEN 0 AND 1", name="confidence_range"),
    )

    bay_id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    tenant_id: Mapped[uuid.UUID]
    state: Mapped[str]
    # occupied, source and confidence are empty while a bay has had no input yet.
    occupied: Mapped[bool | None]
    overstay: Mapped[bool] = mapped_column(server_default=text("false"))
    reservation_id: Mapped[uuid.UUID | None]
    since: Mapped[datetime] = _now()
    source: Mapped[str | None]
    confidence: Mapped[float | None]
    # State version: goes up by one on every change.
    sv: Mapped[int] = mapped_column(server_default=text("0"))


class AuditLog(Created, Base):
    __tablename__ = "audit_log"

    id: Mapped[uuid.UUID] = _uuid_key()
    tenant_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tenant.id"), index=True)
    actor_user_id: Mapped[str]
    action: Mapped[str]
    target_type: Mapped[str]
    target_id: Mapped[str]
    before: Mapped[dict[str, object] | None]
    after: Mapped[dict[str, object] | None]
    at: Mapped[datetime] = _now()
