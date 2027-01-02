"""The pretend device speaks exactly as docs/interfaces.md, part A, says a real one will."""

import json
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from app.mqtt.messages import read
from tools import sim_node
from tools.sim_node import Message, Node, ScriptError, read_script

EXAMPLES = Path(__file__).resolve().parents[1] / "contract" / "mqtt"
START = datetime(2027, 1, 4, 10, tzinfo=UTC)


def after(seconds: float) -> datetime:
    return START + timedelta(seconds=seconds)


def sensor() -> Node:
    return Node("lot-1", "nd-1", "sensor", channels=4, now=START)


def said(messages: list[Message]) -> list[tuple[str, dict[str, object]]]:
    return [
        (each.topic.rsplit("/", 1)[1], json.loads(each.payload)) for each in messages
    ]


def fields_of(example: str) -> set[str]:
    return set(json.loads((EXAMPLES / f"{example}.json").read_text(encoding="utf-8")))


def test_it_starts_with_boot_and_then_says_what_every_channel_sees() -> None:
    (first, boot), (second, heartbeat) = said(sensor().connected(after(2)))

    assert (first, second) == ("status", "heartbeat")
    assert (boot["event"], boot["uptime_s"]) == ("boot", 2)
    assert (heartbeat["seq"], heartbeat["occ"]) == (0, [0, 0, 0, 0])
    # After a lost connection it is the same start.
    node = sensor()
    node.connected(after(2))
    [(_, back), (_, _)] = said(node.connected(after(90)))
    assert (back["event"], back["uptime_s"]) == ("reconnected", 90)


def test_a_change_is_one_message_and_gets_the_next_number() -> None:
    node = sensor()

    [(kind, car)] = said(node.sees(1, occupied=True, now=after(5)))
    [(_, empty)] = said(node.sees(1, occupied=False, now=after(95)))

    assert kind == "occupancy"
    assert (car["seq"], car["ch"], car["occupied"]) == (1, 1, True)
    assert (car["uptime_s"], car["ts"]) == (5, int(after(5).timestamp()))
    assert (empty["seq"], empty["occupied"]) == (2, False)
    # A sensor reports changes, so the same again is no message.
    assert node.sees(1, occupied=False, now=after(96)) == []


def test_a_heartbeat_every_15_seconds_says_what_it_sees_now() -> None:
    node = sensor()
    node.connected(after(0))
    node.sees(1, occupied=True, now=after(5))

    assert node.tick(after(14.9)) == []
    [(kind, heartbeat)] = said(node.tick(after(15)))
    assert kind == "heartbeat"
    assert (heartbeat["seq"], heartbeat["occ"]) == (1, [0, 1, 0, 0])
    assert node.tick(after(15.1)) == []
    assert len(node.tick(after(30))) == 1


def test_every_start_has_its_own_number() -> None:
    numbers = {sensor().boot_id for _ in range(50)}

    assert len(numbers) == 50


def test_a_device_that_is_only_a_sign_sees_nothing() -> None:
    sign = Node("lot-1", "nd-2", "indicator", channels=0, now=START)

    _, (_, heartbeat) = said(sign.connected(START))

    assert (heartbeat["role"], heartbeat["occ"]) == ("indicator", [])


def test_the_messages_have_the_fields_of_the_contract_and_the_server_can_read_them() -> (
    None
):
    node = sensor()
    boot, heartbeat = node.connected(START)
    [change] = node.sees(1, occupied=True, now=START)
    messages = {
        "status": boot,
        "heartbeat": heartbeat,
        "occupancy": change,
        "status_lwt": node.last_will(),
    }

    for example, message in messages.items():
        assert set(json.loads(message.payload)) == fields_of(example)
        read(message.topic, message.payload.encode())
    qos = {name: message.qos for name, message in messages.items()}
    assert qos == {"status": 1, "heartbeat": 0, "occupancy": 1, "status_lwt": 1}


def test_a_script_says_when_what_happens() -> None:
    assert read_script(["+5 B2 car", "B1 car", "+90 B2 empty"]) == [
        (0, "B1", True),
        (5, "B2", True),
        (90, "B2", False),
    ]


@pytest.mark.parametrize("line", ["B9 car", "+x B2 car", "B2 bus", "car", ""])
def test_a_line_that_makes_no_sense_is_named(line: str) -> None:
    with pytest.raises(ScriptError, match="write it as"):
        read_script([line])


def test_the_tool_does_not_use_our_own_code() -> None:
    """Otherwise a mistake in our idea of a message would be on both sides, and nobody sees it."""
    source = Path(sim_node.__file__).read_text(encoding="utf-8")

    assert re.findall(r"^\s*(?:from|import) app\b.*", source, re.MULTILINE) == []
