"""What the page of the pretend lot shows (SPEC m1-04, section 3.7: M40 and M41; M4)."""

import json
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from tests.fixtures import bench
from tools.pretend_lot import PretendLot, create_page

START = datetime(2027, 1, 4, 10, tzinfo=UTC)
SERVER = f"lots/{bench.LOT_ID}/server"


class Page:
    """A page in the browser, and a server that says what a test wants."""

    def __init__(self) -> None:
        self.lot = PretendLot(START)
        self._version = 0

    def server_says(self, bay: str, state: str, second: int = 0, sv: int = 0) -> None:
        self._version = sv or self._version + 1
        number = [each["label"] for each in bench.BAYS].index(bay)
        topic = f"lots/{bench.LOT_ID}/bays/{bench.BAY_IDS[number]}/state"
        message = {"v": 1, "state": state, "since": 0, "sv": self._version}
        self.lot.hear(topic, json.dumps(message).encode(), self.at(second))

    def server_is_alive(self, second: int = 0) -> None:
        self.lot.hear(SERVER, b'{"v":1,"ts":0}', self.at(second))

    def at(self, second: int) -> datetime:
        return START + timedelta(seconds=second)

    def sign(self, bay: str) -> tuple[str, str]:
        [shown] = [each for each in self.lot.view()["bays"] if each["label"] == bay]
        return shown["colour"], shown["words"]

    def happened(self) -> list[str]:
        return [line["text"] for line in self.lot.view()["happened"]]


def test_m4_a_sign_is_blue_until_it_has_heard_the_server() -> None:
    page = Page()
    page.server_says("B2", "free")
    assert page.sign("B2") == ("blue", "not known")
    assert page.lot.view()["server_heard"] is False

    page.server_is_alive()

    assert page.sign("B2") == ("green", "free")
    assert page.lot.view()["server_heard"] is True


COLOURS = [
    ("free", "green", "free"),
    ("reserved_empty", "amber", "booked"),
    ("occupied_verified", "red", "taken"),
    ("occupied_unverified", "red", "whose car?"),
    ("wrong_bay", "red", "wrong bay"),
    ("unknown", "blue", "not known"),
    ("a_word_of_a_newer_server", "blue", "not known"),
]


@pytest.mark.parametrize(("state", "colour", "words"), COLOURS)
def test_every_sign_has_its_colour_and_its_words(
    state: str, colour: str, words: str
) -> None:
    page = Page()
    page.server_is_alive()

    page.server_says("B2", state)

    assert page.sign("B2") == (colour, words)


def test_an_older_sign_that_arrives_late_is_ignored() -> None:
    page = Page()
    page.server_is_alive()
    page.server_says("B2", "occupied_unverified", sv=7)

    page.server_says("B2", "free", sv=6)

    assert page.sign("B2") == ("red", "whose car?")


def test_m41_the_page_tells_what_happened_the_newest_first() -> None:
    page = Page()
    page.server_is_alive()
    page.server_says("B2", "free")  # what the broker kept is no news

    channel = page.lot.click("B2", comes=True, now=page.at(1))
    for message in page.lot.sensor.sees(channel, occupied=True, now=page.at(1)):
        page.lot.sensor_said(message, page.at(1))
    page.server_says("B2", "occupied_unverified", second=2)

    assert page.happened() == [
        "the server says: B2 is red, whose car?",
        "the sensor says: car on channel 1",
        "you: a car comes to B2",
    ]
    assert page.lot.view()["happened"][0]["time"] == (
        f"{page.at(2).astimezone():%H:%M:%S}"
    )
    bays = {bay["label"]: bay["car"] for bay in page.lot.view()["bays"]}
    assert bays == {"B1": False, "B2": True, "B3": False, "B4": False}


def test_m41_only_the_last_ten() -> None:
    page = Page()
    page.server_is_alive()
    page.server_says("B1", "free")

    for second in range(12):
        state = ("occupied_unverified", "free")[second % 2]
        page.server_says("B1", state, second=second)

    assert len(page.happened()) == 10
    assert page.happened()[0] == "the server says: B1 is green, free"


def test_heartbeats_are_not_in_the_list() -> None:
    page = Page()

    for message in page.lot.sensor.connected(START):
        page.lot.sensor_said(message, START)

    assert page.happened() == []


def test_the_page_works_without_a_broker(monkeypatch: pytest.MonkeyPatch) -> None:
    """It says that the broker is missing, instead of showing old colours."""
    monkeypatch.setattr("tools.sim_node.PORT", 1)  # nobody listens there

    with TestClient(create_page()) as browser:
        assert "car comes" in browser.get("/").text
        assert browser.get("/now").json()["broker"] is False
        assert browser.post("/bays/B2/car").status_code == 204
        assert browser.post("/bays/B9/car").status_code == 404
        bays = browser.get("/now").json()["bays"]
        assert [bay["car"] for bay in bays] == [False, True, False, False]
