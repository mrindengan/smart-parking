"""A pretend device of the test lot: it speaks exactly as docs/interfaces.md, part A. From backend/:

uv run python -m tools.sim_node "B2 car" "+90 B2 empty"

A line says what happens and when: "+90" is 90 seconds after the start, without it at once. The
sensor stays on until Ctrl+C. Nothing here is imported from app/, so that a mistake in our own idea
of a message shows.
"""

import json
import re
import secrets
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion
from paho.mqtt.reasoncodes import ReasonCode

from tests.fixtures import bench

HOST, PORT = "127.0.0.1", 1883
HEARTBEAT_EVERY = timedelta(seconds=15)
LABELS = [str(bay["label"]) for bay in bench.BAYS]


@dataclass(frozen=True)
class Message:
    topic: str
    payload: str
    qos: int


class Node:
    """What a device knows and says. It sends nothing itself: every call returns the messages."""

    def __init__(
        self, lot_id: object, device_id: str, role: str, channels: int, now: datetime
    ) -> None:
        self._topic = f"lots/{lot_id}/devices/{device_id}"
        self.device_id, self._role = device_id, role
        self.boot_id = secrets.token_hex(4)
        self._started_at = now
        self._seq = 0
        self.occ = [0] * channels
        self._next_heartbeat = now
        self._was_connected = False

    def connected(self, now: datetime) -> list[Message]:
        event = "reconnected" if self._was_connected else "boot"
        self._was_connected = True
        hello = self._message(
            "status", 1, now, {"event": event, "detail": "pretend device"}
        )
        return [hello, self._heartbeat(now)]

    def sees(self, channel: int, *, occupied: bool, now: datetime) -> list[Message]:
        if self.occ[channel] == int(occupied):
            return []
        self.occ[channel] = int(occupied)
        self._seq += 1
        change = {
            "ch": channel,
            "occupied": occupied,
            "dist_cm": 48 if occupied else 210,
        }
        return [self._message("occupancy", 1, now, {"seq": self._seq, **change})]

    def tick(self, now: datetime) -> list[Message]:
        return [self._heartbeat(now)] if now >= self._next_heartbeat else []

    def last_will(self) -> Message:
        """The broker sends this for us when the connection breaks. Nobody knows when."""
        will = {"v": 1, "boot_id": self.boot_id, "event": "lwt", "ts": 0}
        return Message(f"{self._topic}/status", _json(will), qos=1)

    def _heartbeat(self, now: datetime) -> Message:
        self._next_heartbeat = now + HEARTBEAT_EVERY
        about = {"fw": "pretend", "role": self._role, "rssi": -61, "heap": 148000}
        seen = {"seq": self._seq, "occ": self.occ, "ip": "127.0.0.1"}
        return self._message("heartbeat", 0, now, {**seen, **about})

    def _message(
        self, kind: str, qos: int, now: datetime, fields: dict[str, object]
    ) -> Message:
        clocks = {
            "ts": int(now.timestamp()),
            "uptime_s": int((now - self._started_at).total_seconds()),
        }
        payload = {"v": 1, "boot_id": self.boot_id, **fields, **clocks}
        return Message(f"{self._topic}/{kind}", _json(payload), qos)


class Connection:
    """A device on the real broker. paho's own thread keeps the connection and comes back alone."""

    def __init__(
        self,
        node: Node,
        *,
        topics: list[tuple[str, int]] | None = None,
        hear: Callable[[str, bytes], None] | None = None,
        sent: Callable[[Message], None] | None = None,
    ) -> None:
        self._node, self._topics, self._hear, self._sent = node, topics, hear, sent
        # The button, the clock and paho's thread all use the same device.
        self._one_at_a_time = threading.RLock()
        self._client = mqtt.Client(
            CallbackAPIVersion.VERSION2, client_id=node.device_id, clean_session=False
        )
        will = node.last_will()
        self._client.will_set(will.topic, will.payload, will.qos)
        self._said_hello = False
        self._client.on_connect = self._on_connect
        self._client.on_disconnect = self._on_disconnect
        self._client.on_message = self._on_message
        self._client.reconnect_delay_set(max_delay=5)
        self._client.connect_async(HOST, PORT, keepalive=30)
        self._client.loop_start()

    @property
    def connected(self) -> bool:
        return self._said_hello

    def sees(self, channel: int, *, occupied: bool) -> None:
        with self._one_at_a_time:
            self._send(self._node.sees(channel, occupied=occupied, now=_now()))

    def tick(self) -> None:
        with self._one_at_a_time:
            if self.connected:
                self._send(self._node.tick(_now()))

    def leave(self) -> None:
        self._client.disconnect()
        self._client.loop_stop()

    def _on_connect(
        self,
        client: mqtt.Client,
        _data: object,
        _flags: mqtt.ConnectFlags,
        reason: ReasonCode,
        _properties: object,
    ) -> None:
        if reason.is_failure:
            return
        # First listen, then say hello: otherwise a sign misses the answer.
        if self._topics:
            client.subscribe(self._topics)
        with self._one_at_a_time:
            self._send(self._node.connected(_now()))
            self._said_hello = True

    def _on_disconnect(self, *_: object) -> None:
        self._said_hello = False

    def _on_message(
        self, _client: mqtt.Client, _data: object, message: mqtt.MQTTMessage
    ) -> None:
        if self._hear:
            self._hear(message.topic, bytes(message.payload))

    def _send(self, messages: list[Message]) -> None:
        for message in messages:
            self._client.publish(message.topic, message.payload, message.qos)
            if self._sent:
                self._sent(message)


class ScriptError(ValueError):
    """A line that cannot be understood."""


def read_script(lines: list[str]) -> list[tuple[int, str, bool]]:
    """Seconds after the start, the bay, and whether a car comes (or leaves), in time order."""
    steps: list[tuple[int, str, bool]] = []
    for line in lines:
        found = re.fullmatch(r"(?:\+(\d+) )?(\S+) (car|empty)", line)
        if not found or found[2] not in LABELS:
            raise ScriptError(f'"{line}": write it as "+5 B2 car" or "B2 empty"')
        steps.append((int(found[1] or 0), found[2], found[3] == "car"))
    return sorted(steps, key=lambda step: step[0])


def _json(message: dict[str, object]) -> str:
    return json.dumps(message, separators=(",", ":"))


def _now() -> datetime:
    return datetime.now(UTC)


def main(lines: list[str]) -> None:
    steps = read_script(lines)
    node = Node(bench.LOT_ID, bench.SENSOR_ID, "sensor", len(LABELS), _now())
    sensor = Connection(
        node, sent=lambda m: print(f"{_now().astimezone():%H:%M:%S}  {m.payload}")
    )
    start = time.monotonic()
    try:
        while True:
            # A change before the first heartbeat would be no change: wait for the broker.
            while (
                sensor.connected and steps and time.monotonic() - start >= steps[0][0]
            ):
                _, bay, occupied = steps.pop(0)
                sensor.sees(LABELS.index(bay), occupied=occupied)
            sensor.tick()
            time.sleep(0.1)
    except KeyboardInterrupt:
        sensor.leave()


if __name__ == "__main__":
    if len(sys.argv) == 1:
        raise SystemExit(__doc__)
    try:
        main(sys.argv[1:])
    except ScriptError as problem:
        raise SystemExit(str(problem)) from None
