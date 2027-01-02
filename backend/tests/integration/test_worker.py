"""The worker with the real broker (SPEC m1-04, section 4.1): M1, M4, M7 and M34.

A running server may use the same broker, so these tests have their own lot, sensor and client name,
and leave nothing behind. The test takes the turns of the worker itself and says what time it is.
"""

import json
import logging
import time
import uuid
from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta

import paho.mqtt.client as mqtt
import pytest
from fastapi.testclient import TestClient
from paho.mqtt.enums import CallbackAPIVersion
from sqlalchemy import Engine, func, select
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session

from app.db import models as m
from app.db.session import unit_of_work
from app.main import create_app
from app.mqtt import worker as worker_module
from app.mqtt.worker import Worker
from app.settings import Settings

HOST, PORT = "127.0.0.1", 1883
NOBODY_LISTENS = 1
START = datetime(2027, 1, 4, 10, tzinfo=UTC)


class Someone:
    """A client at the broker: the sensor or a sign. It hears everything of its lot."""

    def __init__(self, lot: uuid.UUID) -> None:
        self.heard: list[tuple[str, str]] = []
        self._client = mqtt.Client(CallbackAPIVersion.VERSION2)
        self._client.on_message = self._hear
        self._client.connect(HOST, PORT)
        self._client.subscribe([(f"lots/{lot}/bays/#", 1), (f"lots/{lot}/server", 0)])
        self._subscribed = False
        self._client.on_subscribe = lambda *_: setattr(self, "_subscribed", True)
        until(lambda: self._subscribed, self.listen)

    def _hear(self, _client: object, _data: object, message: mqtt.MQTTMessage) -> None:
        self.heard.append((message.topic.split("/", 2)[2], message.payload.decode()))

    def listen(self) -> None:
        self._client.loop(0.02)

    def say(self, topic: str, message: dict[str, object] | None) -> None:
        payload = json.dumps(message) if message else None
        self._client.publish(topic, payload, qos=1, retain=message is None)

    def leave(self) -> None:
        self._client.disconnect()


class Site:
    """A lot of our own with one sensor and two bays."""

    def __init__(self, engine: Engine) -> None:
        self.tenant, self.lot = uuid.uuid7(), uuid.uuid7()
        self.bays = [uuid.uuid7(), uuid.uuid7()]
        self.sensor = f"nd-{uuid.uuid4().hex[:8]}"
        mine = {"tenant_id": self.tenant}
        with unit_of_work(engine) as db:
            db.add(m.Tenant(id=self.tenant, name="Broker test"))
            db.flush()
            db.add(m.Lot(id=self.lot, **mine, name="Broker test", timezone="UTC"))
            db.flush()
            of_lot = {**mine, "lot_id": self.lot}
            db.add(
                m.Device(id=self.sensor, **of_lot, role="sensor", status="provisioned")
            )
            for number, bay in enumerate(self.bays):
                db.add(m.Bay(id=bay, **of_lot, label=f"B{number}", kind="car"))
            db.flush()
            for number, bay in enumerate(self.bays):
                db.add(m.BayState(bay_id=bay, **mine, state="unknown"))
                db.add(
                    m.DeviceBay(
                        **mine,
                        device_id=self.sensor,
                        channel=number,
                        function="sense",
                        bay_id=bay,
                    )
                )

    def says(self, sensor: Someone, kind: str, **fields: object) -> None:
        common = {"v": 1, "boot_id": "boot-1", "ts": 0, "uptime_s": 5}
        topic = f"lots/{self.lot}/devices/{self.sensor}/{kind}"
        sensor.say(topic, {**common, **fields})

    def heartbeat(self, sensor: Someone, seq: int, occ: list[int]) -> None:
        about = {"fw": "0", "role": "sensor", "rssi": -61, "heap": 1, "ip": "10.0.0.2"}
        self.says(sensor, "heartbeat", seq=seq, occ=occ, **about)

    def car_comes(self, sensor: Someone) -> None:
        self.says(sensor, "occupancy", seq=1, ch=1, occupied=True, dist_cm=48)


def until(
    done: Callable[[], object], *keep_going: Callable[[], None], limit: float = 5
) -> None:
    end = time.monotonic() + limit
    while not done():
        assert time.monotonic() < end, "waited too long"
        for each in keep_going:
            each()


@pytest.fixture
def own_name(monkeypatch: pytest.MonkeyPatch) -> Iterator[str]:
    """A client name of our own; afterwards the broker forgets the session of that name."""
    name = f"test-{uuid.uuid4().hex[:8]}"
    monkeypatch.setattr(worker_module, "CLIENT_NAME", name)
    yield name
    client = mqtt.Client(
        CallbackAPIVersion.VERSION2, client_id=name, clean_session=True
    )
    client.connect(HOST, PORT)
    client.loop(0.2)
    client.disconnect()


@pytest.fixture
def site(engine: Engine) -> Site:
    return Site(engine)


@pytest.fixture
def someone(site: Site) -> Iterator[Someone]:
    someone = Someone(site.lot)
    yield someone
    for bay in site.bays:  # an empty message makes the broker forget the sign
        someone.say(f"lots/{site.lot}/bays/{bay}/state", None)
    someone.listen()
    someone.leave()


@pytest.fixture
def worker(engine: Engine, own_name: str) -> Iterator[Worker]:
    worker = Worker(engine, HOST, PORT)
    yield worker
    worker.stop()


def turns(worker: Worker, now: datetime) -> Callable[[], None]:
    def turn() -> None:
        worker.listen(0.02)
        worker.turn(now)

    return turn


def signs(someone: Someone, bay: uuid.UUID) -> list[str]:
    return [
        json.loads(text)["state"]
        for topic, text in someone.heard
        if topic == f"bays/{bay}/state"
    ]


def test_m1_and_m4_a_car_turns_the_sign_red(
    site: Site, someone: Someone, worker: Worker
) -> None:
    turn = turns(worker, START)
    first, second = site.bays
    until(lambda: signs(someone, second), turn, someone.listen)
    assert signs(someone, second) == ["unknown"]
    site.heartbeat(someone, seq=0, occ=[0, 0])
    until(lambda: len(signs(someone, second)) == 2, turn, someone.listen)

    site.car_comes(someone)
    until(lambda: len(signs(someone, second)) == 3, turn, someone.listen)

    assert signs(someone, second) == ["unknown", "free", "occupied_unverified"]
    assert signs(someone, first) == ["unknown", "free"]
    assert worker.last_message_at == START

    # M4: somebody who comes later gets the last sign of every bay at once.
    late = Someone(site.lot)
    until(lambda: len(late.heard) == 2, late.listen)
    late.leave()
    assert (signs(late, first), signs(late, second)) == (
        ["free"],
        ["occupied_unverified"],
    )
    sign = json.loads(dict(late.heard)[f"bays/{second}/state"])
    assert sign == {
        "v": 1,
        "state": "occupied_unverified",
        "since": int(START.timestamp()),
        "sv": 2,
    }


def test_m7_the_same_message_twice_is_confirmed_twice_and_saved_once(
    engine: Engine, site: Site, someone: Someone, worker: Worker
) -> None:
    turn = turns(worker, START)
    until(lambda: worker.connected, turn)
    site.heartbeat(someone, seq=0, occ=[0, 0])
    site.car_comes(someone)
    site.car_comes(someone)
    until(lambda: len(signs(someone, site.bays[1])) == 3, turn, someone.listen)

    # Confirmed means: after coming back, the broker does not send them again.
    worker.stop()
    until(lambda: worker.connected, turn)
    worker.last_message_at = None
    for _ in range(20):
        turn()
    assert worker.last_message_at is None
    with engine.connect() as db:
        changes = select(func.count()).where(m.OccupancyEvent.origin == "change")
        assert db.scalar(changes) == 1


def test_m34_the_server_says_that_it_is_alive_every_15_seconds(
    engine: Engine, someone: Someone, worker: Worker
) -> None:
    def alive() -> list[int]:
        return [
            json.loads(text)["ts"] for topic, text in someone.heard if topic == "server"
        ]

    until(alive, turns(worker, START), someone.listen)
    for second in range(1, 46):
        turns(worker, START + timedelta(seconds=second))()
    until(lambda: len(alive()) >= 4, someone.listen)

    start = int(START.timestamp())
    assert alive() == [start, start + 15, start + 30, start + 45]
    # It is also written down: only who can write may say so.
    with Session(engine) as db:
        [run] = db.scalars(select(m.ServerRun)).all()
        assert (run.started_at, run.alive_at) == (START, START + timedelta(seconds=45))


def test_without_a_broker_it_tries_again_later_and_later(
    engine: Engine, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(*_: object, **__: object) -> None:
        raise ConnectionRefusedError

    monkeypatch.setattr(mqtt.Client, "connect", refuse)
    worker = Worker(engine, HOST, NOBODY_LISTENS)

    tries: list[int] = []
    for second in range(200):
        caplog.clear()
        worker.turn(START + timedelta(seconds=second))
        tries += [second for line in caplog.messages if "not reachable" in line]

    assert tries == [0, 1, 3, 7, 15, 31, 63, 123, 183]
    assert worker.connected is False


def test_an_unexpected_error_does_not_end_the_worker(
    worker: Worker, caplog: pytest.LogCaptureFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    until(lambda: worker.connected, turns(worker, START))

    def broken(*_: object, **__: object) -> None:
        raise RuntimeError("a mistake in our code")

    with monkeypatch.context() as patch, caplog.at_level(logging.ERROR):
        patch.setattr(worker_module.Lookout, "look_at_all", broken)
        worker.turn(START + timedelta(seconds=60))
    assert worker.connected is False
    assert len(caplog.records) == 1

    until(lambda: worker.connected, turns(worker, START + timedelta(seconds=61)))


@pytest.mark.usefixtures("own_name")
def test_m34_healthz_is_ok_when_the_broker_is_there(
    database_url: URL, site: Site, someone: Someone
) -> None:
    address = database_url.render_as_string(hide_password=False)
    settings = Settings(database_url=address, mqtt_host=HOST, mqtt_port=PORT)
    with TestClient(create_app(settings)) as client:

        def health() -> dict[str, object]:
            return client.get("/healthz").json()

        until(lambda: health()["broker"])
        assert health() == {
            "status": "ok",
            "db": True,
            "broker": True,
            "last_event_age_s": None,
        }
        site.heartbeat(someone, seq=0, occ=[0, 0])
        until(lambda: health()["last_event_age_s"] is not None, someone.listen)
        assert health()["last_event_age_s"] in (0, 1)
