"""The messages between devices, broker and server (docs/interfaces.md, part A).

Pattern file: one example file per message in contract/mqtt/. The document shows the same examples
word for word, so the document, the tests and the code cannot drift apart.
"""

import json
import re
from pathlib import Path

import pytest

from app.mqtt.messages import (
    DeviceTopic,
    Heartbeat,
    Occupancy,
    Refused,
    Server,
    State,
    Status,
    read,
    server_topic,
    state_topic,
)

BACKEND = Path(__file__).resolve().parents[2]
DOCUMENT = BACKEND.parent / "docs" / "interfaces.md"
EXAMPLES = {
    path.stem: path.read_text(encoding="utf-8").strip()
    for path in sorted((Path(__file__).parent / "mqtt").glob("*.json"))
}
# docs/interfaces.md, A.4 rule 3: the device reads into a buffer of a fixed size.
MAX_BYTES = 256


def test_there_is_an_example_of_every_message() -> None:
    assert set(EXAMPLES) == {
        *("occupancy", "heartbeat", "status", "status_lwt"),
        *("state", "server"),
    }


@pytest.mark.parametrize("name", EXAMPLES)
def test_the_document_shows_the_example_word_for_word(name: str) -> None:
    assert EXAMPLES[name] in DOCUMENT.read_text(encoding="utf-8")


@pytest.mark.parametrize("name", EXAMPLES)
def test_an_example_is_small_enough_for_the_device(name: str) -> None:
    assert len(EXAMPLES[name].encode()) < MAX_BYTES


# --- What the server reads (SPEC m1-04, M9 and M10) ---------------------------------------------

DEVICE = "lots/lot-1/devices/nd-1"
SHAPES = {
    "occupancy": Occupancy,
    "heartbeat": Heartbeat,
    "status": Status,
    "status_lwt": Status,
}


def changed(name: str, **fields: object) -> bytes:
    """The example with other values; None leaves a field out."""
    message = {**json.loads(EXAMPLES[name]), **fields}
    return json.dumps(
        {key: value for key, value in message.items() if value is not None}
    ).encode()


@pytest.mark.parametrize("name", SHAPES)
def test_the_server_understands_the_examples(name: str) -> None:
    kind = name.removesuffix("_lwt")
    topic, message = read(f"{DEVICE}/{kind}", EXAMPLES[name].encode())

    assert topic == DeviceTopic("lot-1", "nd-1", kind)
    assert isinstance(message, SHAPES[name])
    sent = json.loads(EXAMPLES[name])
    assert message.model_dump(exclude_unset=True) == sent


def test_m10_an_extra_field_is_ignored() -> None:
    _, message = read(f"{DEVICE}/occupancy", changed("occupancy", battery=88))

    assert message == read(f"{DEVICE}/occupancy", EXAMPLES["occupancy"].encode())[1]


UNREADABLE = [
    # what is wrong, topic, payload, a part of the reason
    ("not JSON", "occupancy", b"car!", "JSON"),
    ("not text", "occupancy", b"\xff\xfe", "JSON"),
    ("a list", "occupancy", b"[1,2]", "object"),
    ("no start number", "occupancy", changed("occupancy", boot_id=None), "boot_id: "),
    ("empty start number", "occupancy", changed("occupancy", boot_id=""), "boot_id: "),
    (
        "start number of 17",
        "occupancy",
        changed("occupancy", boot_id="x" * 17),
        "boot_id: ",
    ),
    ("channel 9", "occupancy", changed("occupancy", ch=9), "ch: "),
    ("channel -1", "occupancy", changed("occupancy", ch=-1), "ch: "),
    ("before 1970", "occupancy", changed("occupancy", ts=-1), "ts: "),
    ("number 0", "occupancy", changed("occupancy", seq=0), "seq: "),
    ("car as text", "occupancy", changed("occupancy", occupied="yes"), "occupied: "),
    ("another version", "occupancy", changed("occupancy", v=2), "v: "),
    ("nine channels", "heartbeat", changed("heartbeat", occ=[0] * 9), "occ: "),
    ("a 2 in occ", "heartbeat", changed("heartbeat", occ=[0, 2]), "occ.1: "),
    ("an unknown event", "status", changed("status", event="party"), "event: "),
    ("a long detail", "status", changed("status", detail="x" * 121), "detail: "),
    ("no stopwatch", "status", changed("status", uptime_s=None), "uptime_s"),
    ("an unknown topic", "gossip", b"{}", "topic"),
]


@pytest.mark.parametrize(
    ("kind", "payload", "reason"),
    [case[1:] for case in UNREADABLE],
    ids=[case[0] for case in UNREADABLE],
)
def test_m9_a_message_that_cannot_be_read_is_refused_with_the_reason(
    kind: str, payload: bytes, reason: str
) -> None:
    with pytest.raises(Refused, match=reason):
        read(f"{DEVICE}/{kind}", payload)


def test_the_longest_messages_are_small_enough_for_the_device() -> None:
    longest = 2**32 - 1
    status = changed("status", boot_id="x" * 16, detail="x" * 120, ts=longest)
    beat = changed("heartbeat", boot_id="x" * 16, seq=longest, occ=[1] * 8, ts=longest)

    for kind, payload in (("status", status), ("heartbeat", beat)):
        read(f"{DEVICE}/{kind}", payload)
        assert len(payload) < MAX_BYTES


# --- What the server sends ----------------------------------------------------------------------


def test_the_server_sends_the_examples() -> None:
    state = State(state="occupied_unverified", since=1763197392, sv=3)

    assert state.to_json() == EXAMPLES["state"]
    assert Server(ts=1763197392).to_json() == EXAMPLES["server"]
    assert state_topic("lot-1", "bay-1") == "lots/lot-1/bays/bay-1/state"
    assert server_topic("lot-1") == "lots/lot-1/server"


# --- Who can reach the broker -------------------------------------------------------------------


def test_without_a_login_only_this_laptop_can_reach_the_broker() -> None:
    """Anybody who reaches the broker can send a false message (SPEC m1-04, D7)."""
    settings = (BACKEND / "mosquitto.conf").read_text(encoding="utf-8")
    compose = (BACKEND / "docker-compose.yml").read_text(encoding="utf-8")
    ports = re.findall(r"^\s*- .*1883.*$", compose, re.MULTILINE)

    assert ports
    if "allow_anonymous true" in settings:
        assert all(port.strip().startswith('- "127.0.0.1:') for port in ports), (
            "first give the broker a login, then open port 1883"
        )
