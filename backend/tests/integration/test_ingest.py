"""From a message to the sign (SPEC m1-04, section 3): the rows M1 to M10, M12 and M13.

Pattern file: a whole story through the database with made-up times, without waiting. The test lot
plays the sensor; `sent` is what would go to the signs.
"""

import json
import uuid
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import Engine, Select, func, select, update
from sqlalchemy.orm import Session

from app import bays
from app.bays import Lookout, Sign
from app.db import models as m
from app.db.session import unit_of_work
from app.domain.state_machine import Facts
from app.mqtt.ingest import Ingest
from tests.fixtures import bench
from tools.seed import seed

LABELS = {f"B{number}": bay_id for number, bay_id in enumerate(bench.BAY_IDS, start=1)}


def at(hour: int, minute: int = 0, second: int = 0) -> datetime:
    return datetime(2027, 1, 4, hour, minute, second, tzinfo=UTC)


class Parking:
    """The test lot, its sensor and the server, without a broker. Time is what a test says."""

    def __init__(self, engine: Engine) -> None:
        seed(engine)
        self.engine = engine
        self.ingest = Ingest(engine)
        self.lookout = Lookout(engine)
        self.sent: list[Sign] = []
        self.now = at(0)
        self.start(at(0))

    def start(self, now: datetime, boot_id: str = "boot-1") -> None:
        """Switch the sensor on. It says nothing yet."""
        self.started_at, self.boot_id, self.seq = now, boot_id, 0
        self.occ = [0, 0, 0, 0]

    def message(
        self,
        kind: str,
        now: datetime,
        *,
        device: str = bench.SENSOR_ID,
        lot: uuid.UUID = bench.LOT_ID,
        **fields: object,
    ) -> None:
        """One message arrives: the server writes it down, looks, and sends what changed."""
        common = {
            "v": 1,
            "boot_id": self.boot_id,
            "ts": int(now.timestamp()),
            "uptime_s": int((now - self.started_at).total_seconds()),
        }
        said = {**common, **fields}
        message = {name: value for name, value in said.items() if value is not None}
        self.raw(f"lots/{lot}/devices/{device}/{kind}", message, now)

    def raw(self, topic: str, payload: object, now: datetime) -> None:
        self.now = now
        text = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        bays = self.ingest.record(topic, text, now)
        self.sent += self.lookout.look_at(bays, now)

    def sees(self, bay: str, seen: str, now: datetime, **fields: object) -> None:
        """A change: "car" or "empty"."""
        channel, occupied = list(LABELS).index(bay), seen == "car"
        self.seq += 1
        self.occ[channel] = int(occupied)
        change = {"seq": self.seq, "ch": channel, "occupied": occupied, "dist_cm": 48}
        self.message("occupancy", now, **{**change, **fields})

    def heartbeat(self, now: datetime, **fields: object) -> None:
        about = {"fw": "0.3.1", "role": "sensor", "rssi": -61, "heap": 148000}
        now_seen = {"seq": self.seq, "occ": self.occ, "ip": "192.168.1.42"}
        self.message("heartbeat", now, **{**about, **now_seen, **fields})

    def wait_until(self, end: datetime) -> None:
        """Time passes as it does on the server: heartbeats, and every minute a look at all bays."""
        while self.now < end:
            self.heartbeat(min(self.now + timedelta(seconds=30), end))
            if self.now.second == 0:
                self.sent += self.lookout.look_at_all(self.now)

    def diary(self, bay: str) -> list[m.OccupancyEvent]:
        mine = m.OccupancyEvent.bay_id == LABELS[bay]
        return self._rows(select(m.OccupancyEvent).where(mine).order_by("id"))

    def sign(self, bay: str) -> m.BayState:
        return self._rows(select(m.BayState).where(m.BayState.bay_id == LABELS[bay]))[0]

    def signs(self) -> dict[str, str]:
        return {bay: self.sign(bay).state for bay in LABELS}

    def alerts(self) -> list[tuple[str, datetime, datetime | None]]:
        rows = self._rows(select(m.Alert).order_by("began_at"))
        return [(row.kind, row.began_at, row.ended_at) for row in rows]

    def _rows[Row](self, query: Select[Row]) -> list[Row]:
        with Session(self.engine) as db:
            return list(db.scalars(query))


@pytest.fixture
def lot(engine: Engine) -> Parking:
    """A sensor that has said since 09:59 that all four bays are empty. It is almost 10:00."""
    lot = Parking(engine)
    lot.start(at(9, 58, 50))
    lot.heartbeat(at(9, 59))
    lot.wait_until(at(9, 59, 50))
    lot.sent.clear()
    return lot


# --- A normal day -------------------------------------------------------------------------------


def test_m5_the_first_heartbeat_gives_every_bay_its_colour(engine: Engine) -> None:
    lot = Parking(engine)
    assert set(lot.signs().values()) == {"unknown"}

    lot.start(at(8))
    lot.heartbeat(at(8, 0, 2), occ=[0, 1, 0, 1])

    assert lot.signs() == {
        "B1": "free",
        "B2": "occupied_unverified",
        "B3": "free",
        "B4": "occupied_unverified",
    }
    assert len(lot.sent) == 4
    # Nobody knows since when the car is there.
    line = lot.diary("B2")[0]
    assert (line.occupied, line.origin, line.time_known) == (True, "heartbeat", False)


def test_m1_a_car_comes(lot: Parking) -> None:
    before = lot.sign("B2")

    lot.sees("B2", "car", at(10))

    _, line = lot.diary("B2")
    assert (line.occupied, line.source, line.origin) == (True, "sensor", "change")
    assert (line.device_id, line.boot_id, line.device_seq) == ("nd-0001", "boot-1", 1)
    assert (line.received_at, line.device_ts, line.uptime_s) == (at(10), at(10), 70)
    assert line.payload["dist_cm"] == 48
    sign = lot.sign("B2")
    assert (sign.state, sign.occupied) == ("occupied_unverified", True)
    assert (sign.since, sign.sv) == (at(10), before.sv + 1)
    assert lot.sent == [
        Sign(bench.LOT_ID, LABELS["B2"], "occupied_unverified", at(10), sign.sv)
    ]
    assert {lot.sign(bay).state for bay in ("B1", "B3", "B4")} == {"free"}
    assert [len(lot.diary(bay)) for bay in ("B1", "B3", "B4")] == [1, 1, 1]
    assert lot.alerts() == []


def test_m2_the_car_leaves(lot: Parking) -> None:
    lot.sees("B2", "car", at(10))
    parked = lot.sign("B2")
    lot.wait_until(at(10, 5))

    lot.sees("B2", "empty", at(10, 5))

    sign = lot.sign("B2")
    assert (sign.state, sign.since, sign.sv) == ("free", at(10, 5), parked.sv + 1)
    assert [each.state for each in lot.sent] == ["occupied_unverified", "free"]


def test_m6_car_twice_changes_nothing(lot: Parking) -> None:
    lot.sees("B2", "car", at(10))
    before = lot.sign("B2")
    lot.sent.clear()

    lot.sees("B2", "car", at(10, 0, 20))

    assert len(lot.diary("B2")) == 3  # the heartbeat of 09:59 and two cars
    after = lot.sign("B2")
    assert (after.state, after.since, after.sv) == (
        before.state,
        before.since,
        before.sv,
    )
    assert lot.sent == []


def test_every_heartbeat_and_status_is_saved(engine: Engine, lot: Parking) -> None:
    lot.message("status", at(9, 59, 51), event="boot", detail="reset_reason=power_on")
    lot.message("status", at(9, 59, 52), event="lwt", ts=0, uptime_s=None)
    lot.wait_until(at(10, 1))

    with engine.connect() as db:
        query = select(m.DeviceMessage.kind, func.count()).group_by("kind")
        assert {kind: number for kind, number in db.execute(query)} == {
            "heartbeat": 6,
            "status": 2,
        }
    # A quiet minute adds nothing to the diary and sends nothing.
    assert [len(lot.diary(bay)) for bay in LABELS] == [1, 1, 1, 1]
    assert lot.sent == []


def book(engine: Engine, starts: datetime, ends: datetime, made: datetime) -> uuid.UUID:
    """Ani books B2. Making bookings through the API is slice 6."""
    booking = m.Reservation(
        id=uuid.uuid7(),
        tenant_id=bench.TENANT_ID,
        bay_id=LABELS["B2"],
        vehicle_id=bench.VEHICLES[0]["id"],
        user_id="seed-driver1",
        starts_at=starts,
        ends_at=ends,
        blocked_until=ends + timedelta(minutes=15),
        status="pending",
        created_at=made,
    )
    with unit_of_work(engine) as db:
        db.add(booking)
    return booking.id


def scan(engine: Engine, booking: uuid.UUID, now: datetime, bay: str = "B2") -> None:
    with unit_of_work(engine) as db:
        db.add(
            m.CheckIn(
                tenant_id=bench.TENANT_ID,
                reservation_id=booking,
                bay_id=LABELS[bay],
                kind="in",
                method="qr",
                at=now,
            )
        )


def test_m3_ani_parks_and_forgets_to_scan(engine: Engine, lot: Parking) -> None:
    ani = book(engine, at(10), at(12), made=at(9, 50))
    lot.wait_until(at(10, 2))
    assert lot.sign("B2").state == "reserved_empty"

    lot.sees("B2", "car", at(10, 2, 10))
    assert lot.sign("B2").state == "reserved_empty"
    lot.wait_until(at(10, 12))
    assert (lot.sign("B2").state, lot.alerts()) == ("reserved_empty", [])

    # Her 10 minutes are over at 10:12:10. The server looks at all bays every minute.
    lot.wait_until(at(10, 13))
    assert lot.sign("B2").state == "occupied_unverified"
    assert lot.alerts() == [("unverified", at(10, 12, 30), None)]
    lot.wait_until(at(10, 15))
    assert lot.alerts() == [("unverified", at(10, 12, 30), None)]

    # She scans. The next look finds it.
    scan(engine, ani, at(10, 15, 10))
    lot.wait_until(at(10, 15, 30))
    sign = lot.sign("B2")
    assert (sign.state, sign.reservation_id) == ("occupied_verified", ani)
    [(kind, _, ended_at)] = lot.alerts()
    assert (kind, ended_at) == ("unverified", at(10, 15, 30))


def test_a_driver_who_booked_another_bay(engine: Engine, lot: Parking) -> None:
    """Her booking is not one of this bay, so it may not count as one."""
    ani = book(engine, at(10), at(12), made=at(9, 50))
    lot.sees("B1", "car", at(10, 1))
    scan(engine, ani, at(10, 1, 20), bay="B1")
    lot.wait_until(at(10, 2))

    assert (lot.sign("B1").state, lot.sign("B2").state) == (
        "wrong_bay",
        "reserved_empty",
    )
    assert [alert[0] for alert in lot.alerts()] == ["wrong_bay"]


# --- The diary ----------------------------------------------------------------------------------


def test_m7_the_same_message_twice_counts_once(lot: Parking) -> None:
    lot.sees("B2", "car", at(10))
    before = lot.sign("B2")
    lot.sent.clear()

    lot.sees("B2", "car", at(10, 0, 5), seq=1)

    assert [line.origin for line in lot.diary("B2")] == ["heartbeat", "change"]
    after = lot.sign("B2")
    assert (after.state, after.sv) == (before.state, before.sv)
    assert lot.sent == []


def test_m8_after_a_restart_the_same_number_is_a_new_message(lot: Parking) -> None:
    lot.sees("B2", "car", at(10))
    lot.start(at(10, 0, 10), boot_id="boot-2")

    lot.sees("B2", "empty", at(10, 0, 20))

    lines = [(line.boot_id, line.device_seq) for line in lot.diary("B2")]
    assert lines == [("boot-1", 0), ("boot-1", 1), ("boot-2", 1)]


OTHER_LOT = uuid.UUID(int=7)
NO_USE = [
    # what is wrong, how it is sent, a part of the reason
    ("no JSON", lambda lot: lot.raw(CARS, b"car!", at(10)), "JSON"),
    ("no channel 9", lambda lot: lot.sees("B2", "car", at(10), ch=9), "ch: "),
    ("no such sensor", lambda lot: lot.sees("B2", "car", at(10), device="x"), "'x'"),
    ("other lot", lambda lot: lot.sees("B2", "car", at(10), lot=OTHER_LOT), "another"),
    ("no bay", lambda lot: lot.sees("B2", "car", at(10), ch=7), "channel 7"),
    (
        "a sign has no sensor",
        lambda lot: lot.sees("B2", "car", at(10), device=bench.SIGN_ID),
        "channel 1",
    ),
]
CARS = f"lots/{bench.LOT_ID}/devices/{bench.SENSOR_ID}/occupancy"


@pytest.mark.parametrize(
    ("send", "reason"), [case[1:] for case in NO_USE], ids=[case[0] for case in NO_USE]
)
def test_m9_a_message_that_is_no_use_is_thrown_away(
    lot: Parking,
    caplog: pytest.LogCaptureFixture,
    send: Callable[[Parking], None],
    reason: str,
) -> None:
    send(lot)
    send(lot)

    assert [len(lot.diary(bay)) for bay in LABELS] == [1, 1, 1, 1]
    assert lot.sent == []
    first, second = caplog.messages
    assert reason in first
    assert ("number 1 " in first, "number 2 " in second) == (True, True)

    # The next message works normally.
    lot.sees("B2", "car", at(10, 0, 5))
    assert lot.sign("B2").state == "occupied_unverified"


def test_m9_a_sensor_that_is_switched_off(
    engine: Engine, lot: Parking, caplog: pytest.LogCaptureFixture
) -> None:
    with unit_of_work(engine) as db:
        db.execute(update(m.Device).values(status="disabled"))

    lot.sees("B2", "car", at(10))
    lot.heartbeat(at(10, 0, 5))

    assert len(lot.diary("B2")) == 1
    assert ["switched off" in line for line in caplog.messages] == [True, True]


def test_m10_a_field_that_we_do_not_know_is_kept_but_not_used(lot: Parking) -> None:
    lot.sees("B2", "car", at(10), battery=88)

    assert lot.sign("B2").state == "occupied_unverified"
    assert lot.diary("B2")[-1].payload["battery"] == 88


# --- When the server itself fails ---------------------------------------------------------------


@pytest.fixture
def b2_fails(monkeypatch: pytest.MonkeyPatch) -> Callable[[], None]:
    """B2 cannot be worked out, as after a mistake in our code. Call it to repair B2."""
    works = bays.load_facts

    def broken(db: Session, bay_id: uuid.UUID) -> Facts:
        if bay_id == LABELS["B2"]:
            raise RuntimeError("a mistake in our code")
        return works(db, bay_id)

    monkeypatch.setattr(bays, "load_facts", broken)
    return lambda: monkeypatch.setattr(bays, "load_facts", works)


def test_m12_a_bay_that_fails_twice_is_blue_and_the_others_go_on(
    lot: Parking, b2_fails: Callable[[], None]
) -> None:
    lot.sees("B2", "car", at(10))

    # The line stays, and the sign has one more chance.
    assert lot.diary("B2")[-1].occupied is True
    assert (lot.sign("B2").state, lot.sent) == ("free", [])

    lot.sent += lot.lookout.look_at_all(at(10, 0, 20))
    lot.sees("B3", "car", at(10, 0, 25))
    assert lot.signs() == {
        "B1": "free",
        "B2": "unknown",
        "B3": "occupied_unverified",
        "B4": "free",
    }
    assert [sign.state for sign in lot.sent] == ["unknown", "occupied_unverified"]

    # Blue is said once, and the first look that works brings the colour back.
    lot.sent.clear()
    lot.sent += lot.lookout.look_at_all(at(10, 0, 30))
    assert lot.sent == []
    b2_fails()
    lot.sent += lot.lookout.look_at_all(at(10, 0, 35))
    assert [sign.state for sign in lot.sent] == ["occupied_unverified"]


def test_m12_right_after_a_connect_one_failure_is_enough(
    lot: Parking, b2_fails: Callable[[], None]
) -> None:
    changed = lot.lookout.look_at_all(at(10), just_connected=True)

    assert [sign.state for sign in changed] == ["unknown"]
    assert lot.signs()["B2"] == "unknown"


def test_m12_two_failures_with_a_good_look_in_between_are_not_in_a_row(
    lot: Parking, monkeypatch: pytest.MonkeyPatch
) -> None:
    works = bays.load_facts

    def broken(db: Session, bay_id: uuid.UUID) -> Facts:
        raise RuntimeError("a mistake in our code")

    for second, facts in enumerate([broken, works, broken]):
        monkeypatch.setattr(bays, "load_facts", facts)
        assert lot.lookout.look_at_all(at(10, 0, second)) == []


def test_m13_a_message_that_can_never_be_saved_does_not_stop_the_lot(
    lot: Parking, caplog: pytest.LogCaptureFixture
) -> None:
    # Postgres cannot store this character, however often the message comes back.
    lot.message("status", at(10), event="sensor_fault", detail="wire \x00 loose")

    [line] = caplog.messages
    assert "not saved" in line
    assert "loose" in line
    assert caplog.records[0].levelname == "ERROR"

    lot.sees("B2", "car", at(10, 0, 5))
    assert lot.sign("B2").state == "occupied_unverified"
