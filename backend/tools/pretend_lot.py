"""The pretend parking lot: a page with four bays to click. From backend/:

uv run python -m tools.pretend_lot        then open http://127.0.0.1:8001

It plays the sensor and the signs of the test lot. It speaks only MQTT and asks nothing from our API,
so it sees exactly what a real sign would see.
"""

import json
import threading
from collections import deque
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse

from tests.fixtures import bench
from tools.sim_node import LABELS, Connection, Message, Node

HTML = Path(__file__).with_suffix(".html")
# What a driver sees: the colour and the words next to it.
SIGNS = {
    "free": ("green", "free"),
    "reserved_empty": ("amber", "booked"),
    "occupied_verified": ("red", "taken"),
    "occupied_unverified": ("red", "whose car?"),
    "wrong_bay": ("red", "wrong bay"),
}
UNKNOWN = ("blue", "not known")


class BayView(TypedDict):
    label: str
    car: bool
    colour: str
    words: str


class Line(TypedDict):
    time: str
    text: str


class View(TypedDict):
    bays: list[BayView]
    happened: list[Line]
    server_heard: bool


class PretendLot:
    """What the lot knows: where the cars are, and what the signs heard."""

    def __init__(self, now: datetime) -> None:
        lot_id = bench.LOT_ID
        self.sensor = Node(lot_id, bench.SENSOR_ID, "sensor", len(LABELS), now)
        self.sign = Node(lot_id, bench.SIGN_ID, "indicator", 0, now)
        self.topics = [(f"lots/{lot_id}/server", 0), (f"lots/{lot_id}/bays/+/state", 1)]
        self._bays = {str(bay["id"]): str(bay["label"]) for bay in bench.BAYS}
        self._states: dict[str, str] = {}
        self._versions: dict[str, int] = {}
        # The broker keeps old signs without saying that they are old. So first hear the server.
        self._server_heard = False
        self._happened: deque[Line] = deque(maxlen=10)

    def click(self, bay: str, *, comes: bool, now: datetime) -> int:
        """Returns the channel that watches this bay."""
        what = f"a car comes to {bay}" if comes else f"the car leaves {bay}"
        self._note(f"you: {what}", now)
        return LABELS.index(bay)

    def sensor_said(self, message: Message, now: datetime) -> None:
        if message.topic.endswith("/occupancy"):
            change = json.loads(message.payload)
            seen = "car" if change["occupied"] else "empty"
            self._note(f"the sensor says: {seen} on channel {change['ch']}", now)

    def hear(self, topic: str, payload: bytes, now: datetime) -> None:
        """A message for the signs."""
        message = json.loads(payload)
        if topic.endswith("/server"):
            self._server_heard = True
            return
        bay = self._bays[topic.split("/")[3]]
        if message["sv"] < self._versions.get(bay, 0):
            return
        before = self._states.get(bay)
        self._versions[bay], self._states[bay] = message["sv"], message["state"]
        if before is not None and before != message["state"]:
            colour, words = SIGNS.get(message["state"], UNKNOWN)
            self._note(f"the server says: {bay} is {colour}, {words}", now)

    def view(self) -> View:
        bays: list[BayView] = []
        for channel, label in enumerate(LABELS):
            state = self._states.get(label, "unknown") if self._server_heard else ""
            colour, words = SIGNS.get(state, UNKNOWN)
            car = bool(self.sensor.occ[channel])
            bays.append({"label": label, "car": car, "colour": colour, "words": words})
        return {
            "bays": bays,
            "happened": list(self._happened),
            "server_heard": self._server_heard,
        }

    def _note(self, text: str, now: datetime) -> None:
        time = f"{now.astimezone():%H:%M:%S}"
        self._happened.appendleft({"time": time, "text": text})


class Now(View):
    broker: bool


def create_page() -> FastAPI:
    lot = PretendLot(_now())
    connections: list[Connection] = []
    stopping = threading.Event()

    def tick() -> None:
        while not stopping.wait(0.2):
            for device in connections:
                device.tick()

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        sensor = Connection(lot.sensor, sent=lambda said: lot.sensor_said(said, _now()))
        sign = Connection(
            lot.sign,
            topics=lot.topics,
            hear=lambda topic, payload: lot.hear(topic, payload, _now()),
        )
        connections.extend([sensor, sign])
        threading.Thread(target=tick, daemon=True).start()
        yield
        stopping.set()
        for device in connections:
            device.leave()

    page = FastAPI(lifespan=lifespan)

    @page.get("/")
    def show() -> HTMLResponse:
        return HTMLResponse(HTML.read_text(encoding="utf-8"))

    @page.get("/now")
    def now() -> Now:
        return {**lot.view(), "broker": all(each.connected for each in connections)}

    @page.post("/bays/{bay}/{what}", status_code=204)
    def click(bay: str, what: str) -> None:
        if bay not in LABELS or what not in ("car", "empty"):
            raise HTTPException(404)
        comes = what == "car"
        channel = lot.click(bay, comes=comes, now=_now())
        connections[0].sees(channel, occupied=comes)

    return page


def _now() -> datetime:
    return datetime.now(UTC)


if __name__ == "__main__":
    print("Open http://127.0.0.1:8001 (stop with Ctrl+C)")
    uvicorn.run(create_page(), host="127.0.0.1", port=8001, log_level="warning")
