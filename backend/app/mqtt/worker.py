"""The one worker: everything that changes a bay because of time or a sensor happens here, in turn.

It does one thing at a time, so two messages can never change the same bay at the same moment. This
is the only file in app/ that imports paho.
"""

import logging
import threading
import uuid
from datetime import UTC, datetime, timedelta

import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion
from paho.mqtt.reasoncodes import ReasonCode
from sqlalchemy import Engine, select

from app.bays import Lookout, Sign
from app.db import models as m
from app.db.session import unit_of_work
from app.mqtt.ingest import Ingest
from app.mqtt.messages import FROM_DEVICES, Server, State, server_topic, state_topic

log = logging.getLogger(__name__)

# The broker keeps the messages that wait for this name while the server is away.
CLIENT_NAME = "smart-parking-server"
KEEP_ALIVE_S = 30
LOOK_AT_ALL_EVERY = timedelta(seconds=60)
ALIVE_EVERY = timedelta(seconds=15)
FIRST_WAIT = timedelta(seconds=1)
LONGEST_WAIT = timedelta(seconds=60)


class Worker:
    def __init__(self, engine: Engine, host: str, port: int) -> None:
        self._engine, self._host, self._port = engine, host, port
        self._ingest, self._lookout = Ingest(engine), Lookout(engine)
        self._thread = threading.Thread(target=self._run, name="worker", daemon=True)
        self._stopping = threading.Event()
        self._run_id = uuid.uuid7()

        self._client: mqtt.Client | None = None
        self._accepted = False  # the broker said yes
        self._lost = False
        self._inbox: list[mqtt.MQTTMessage] = []
        self._wait = FIRST_WAIT
        # Timers: None means now.
        self._next_try: datetime | None = None
        self._next_look: datetime | None = None
        self._next_alive: datetime | None = None

        self.connected = False
        self.last_message_at: datetime | None = None

    # --- The thread -----------------------------------------------------------------------------

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        """Ends the thread, if there is one, and says goodbye to the broker."""
        self._stopping.set()
        if self._thread.is_alive():
            self._thread.join(timeout=5)
        self._hang_up()

    @property
    def running(self) -> bool:
        return self._thread.is_alive()

    def _run(self) -> None:
        while not self._stopping.is_set():
            self.listen(0.1)
            self.turn(datetime.now(UTC))

    # --- One turn -------------------------------------------------------------------------------

    def listen(self, seconds: float) -> None:
        """Wait for the network. What arrives goes into the inbox."""
        if self._client is None:
            self._stopping.wait(seconds)
        elif self._client.loop(seconds) != mqtt.MQTT_ERR_SUCCESS:
            self._lost = True

    def turn(self, now: datetime) -> None:
        """Do everything that has to be done at this moment. Never raises."""
        try:
            self._turn(now)
        except Exception:
            # What was not confirmed comes again after the next connect.
            log.exception("The worker stumbled and connects again.")
            self._hang_up()
            self._try_later(now)

    def _turn(self, now: datetime) -> None:
        if self._lost:
            log.warning("The connection to the broker is lost.")
            self._hang_up()
            self._try_later(now)
        if self._client is None and _due(self._next_try, now):
            self._dial(now)
        if self._accepted and not self.connected:
            self._greet(now)
        while self.connected and self._inbox:
            self._handle(self._inbox.pop(0), now)
        # The next time first: work that fails is not tried again in every turn.
        if _due(self._next_look, now):
            self._next_look = now + LOOK_AT_ALL_EVERY
            self._send(self._lookout.look_at_all(now))
        if _due(self._next_alive, now):
            self._next_alive = now + ALIVE_EVERY
            self._say_alive(now)

    def _handle(self, message: mqtt.MQTTMessage, now: datetime) -> None:
        """First write it down, then confirm, then think."""
        bays = self._ingest.record(message.topic, bytes(message.payload), now)
        if self._client:
            self._client.ack(message.mid, message.qos)
        if bays:
            self.last_message_at = now
        self._send(self._lookout.look_at(bays, now))

    # --- The broker -----------------------------------------------------------------------------

    def _dial(self, now: datetime) -> None:
        # A new client each time: an old one would first send what it still had, an old sign.
        client = mqtt.Client(
            CallbackAPIVersion.VERSION2,
            client_id=CLIENT_NAME,
            clean_session=False,
            manual_ack=True,
        )
        client.connect_timeout = 3
        # The callbacks only take note. The work is done in _turn.
        client.on_connect = self._on_connect
        client.on_message = lambda _client, _data, message: self._inbox.append(message)
        try:
            client.connect(self._host, self._port, keepalive=KEEP_ALIVE_S)
        except OSError as problem:
            self._try_later(now)
            log.warning(
                "The broker at %s:%d is not reachable (%s). Next try at %s.",
                self._host,
                self._port,
                problem,
                self._next_try,
            )
            return
        self._client = client

    def _on_connect(
        self,
        _client: mqtt.Client,
        _data: object,
        _flags: mqtt.ConnectFlags,
        reason: ReasonCode,
        _properties: object,
    ) -> None:
        self._accepted = not reason.is_failure

    def _greet(self, now: datetime) -> None:
        """After every connect, in this order, so that nobody takes an old sign for a new one."""
        assert self._client
        self._client.subscribe(FROM_DEVICES)
        self._next_look = now + LOOK_AT_ALL_EVERY
        self._next_alive = now + ALIVE_EVERY
        self._lookout.look_at_all(now, just_connected=True)
        self.connected = True
        self._send(self._lookout.signs())
        self._say_alive(now)
        self._wait = FIRST_WAIT

    def _hang_up(self) -> None:
        if self._client:
            self._client.disconnect()
        self._client = None
        self._accepted = self.connected = self._lost = False
        self._inbox.clear()
        self._next_try = None

    def _try_later(self, now: datetime) -> None:
        self._next_try = now + self._wait
        self._wait = min(self._wait * 2, LONGEST_WAIT)

    def _send(self, signs: list[Sign]) -> None:
        """Without a connection nothing is sent: after the next connect everybody hears all signs."""
        if not self._client or not self.connected:
            return
        for sign in signs:
            message = State(
                state=sign.state, since=int(sign.since.timestamp()), sv=sign.sv
            )
            topic = state_topic(sign.lot_id, sign.bay_id)
            self._client.publish(topic, message.to_json(), qos=1, retain=True)

    def _say_alive(self, now: datetime) -> None:
        """Write it down first: only a server that can write may say that it is alive."""
        with unit_of_work(self._engine) as db:
            run = db.get(m.ServerRun, self._run_id)
            if run is None:
                run = m.ServerRun(id=self._run_id, started_at=now, alive_at=now)
                db.add(run)
            run.alive_at = now
            lots = db.scalars(select(m.Lot.id)).all()
        if not self._client or not self.connected:
            return
        for lot_id in lots:
            message = Server(ts=int(now.timestamp()))
            self._client.publish(server_topic(lot_id), message.to_json(), qos=0)


def _due(time: datetime | None, now: datetime) -> bool:
    return time is None or now >= time
