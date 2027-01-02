"""The messages on the broker (docs/interfaces.md, part A).

Pattern file for every message: its shape with limits, checked at the door. What does not fit is
refused with a reason; a field we do not know is ignored, so a newer device can talk to us.
"""

from typing import Annotated, Literal, NamedTuple, Self

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from app.domain import state_machine

# The largest number that the device's clock and counters can hold.
LARGEST = 2**32 - 1
Count = Annotated[int, Field(ge=0, le=LARGEST)]
Seen = Literal[0, 1]


class Refused(ValueError):
    """A message that we cannot use. The text says why."""


class Message(BaseModel):
    # strict: "yes" is not true, and "3" is not 3.
    model_config = ConfigDict(strict=True, frozen=True)


class FromDevice(Message):
    v: Literal[1]
    boot_id: str = Field(min_length=1, max_length=16)
    ts: Count


class Occupancy(FromDevice):
    seq: int = Field(ge=1, le=LARGEST)
    ch: int = Field(ge=0, le=7)
    occupied: bool
    dist_cm: int = Field(ge=-1)
    uptime_s: Count


class Heartbeat(FromDevice):
    seq: Count
    occ: list[Seen] = Field(max_length=8)
    fw: str = Field(max_length=32)
    role: Literal["sensor", "indicator", "both"]
    uptime_s: Count
    rssi: int
    heap: int
    ip: str = Field(max_length=45)


class Status(FromDevice):
    event: Literal[
        "boot",
        "reconnected",
        "config_error",
        "ota_result",
        "lwt",
        "sensor_fault",
        "cmd_result",
    ]
    detail: str | None = Field(default=None, max_length=120)
    uptime_s: Count | None = None

    @model_validator(mode="after")
    def _only_a_last_will_has_no_stopwatch(self) -> Self:
        if self.uptime_s is None and self.event != "lwt":
            raise ValueError("uptime_s is missing")
        return self


class FromServer(Message):
    v: Literal[1] = 1

    def to_json(self) -> str:
        return self.model_dump_json()


class State(FromServer):
    """The sign of one bay. The broker keeps the last one for whoever comes later (retained)."""

    state: state_machine.State
    since: int
    sv: int


class Server(FromServer):
    """ "I'm alive, and I can write"."""

    ts: int


class DeviceTopic(NamedTuple):
    lot_id: str
    device_id: str
    kind: str


SHAPES: dict[str, type[Occupancy | Heartbeat | Status]] = {
    "occupancy": Occupancy,
    "heartbeat": Heartbeat,
    "status": Status,
}
# What the server subscribes to: topic and QoS.
FROM_DEVICES = [
    ("lots/+/devices/+/occupancy", 1),
    ("lots/+/devices/+/heartbeat", 0),
    ("lots/+/devices/+/status", 1),
]


def read(
    topic: str, payload: bytes
) -> tuple[DeviceTopic, Occupancy | Heartbeat | Status]:
    match topic.split("/"):
        case ["lots", lot_id, "devices", device_id, kind] if kind in SHAPES:
            where = DeviceTopic(lot_id, device_id, kind)
        case _:
            raise Refused("a topic that we do not know")
    try:
        return where, SHAPES[kind].model_validate_json(payload)
    except ValidationError as error:
        first = error.errors()[0]
        field = ".".join(str(part) for part in first["loc"])
        raise Refused(f"{field}: {first['msg']}" if field else first["msg"]) from None


def state_topic(lot_id: object, bay_id: object) -> str:
    return f"lots/{lot_id}/bays/{bay_id}/state"


def server_topic(lot_id: object) -> str:
    return f"lots/{lot_id}/server"
