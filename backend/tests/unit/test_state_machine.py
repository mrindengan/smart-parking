"""The bay rules of SPEC m1-03, section 3. Read each row as: this story, looked at then, shows this.

Pattern file: a rule test is a story in plain words (tests/fixtures/stories.py) and the text that
tools/bay_story.py prints for it. The numbers R1, R2 ... are the rows of the SPEC.
"""

import pytest

from app.domain.state_machine import Facts, Reading, decide
from tests.fixtures.stories import show, tell

# The story most rows use (SPEC, section 3).
ANI = ["07:00 empty", "08:00 book Ani 09:00 11:00"]
ANI_AND_BUDI = [*ANI, "08:01 book Budi 11:15 12:15"]
ANI_PARKED = [*ANI, "09:02 car", "09:04 scan Ani"]
ANI_AND_BUDI_ANI_PARKED = [*ANI_AND_BUDI, "09:02 car", "09:04 scan Ani"]

A_NORMAL_DAY = [
    # rule, story, looked at, expected
    ("R1", ["07:00 empty"], "07:00", "free"),
    ("R1", ["07:00 empty", "08:00 car"], "08:00", "occupied_unverified"),
    ("R1", ["07:00 empty", "08:00 car"], "18:00", "occupied_unverified"),
    ("R1", ["07:00 empty", "08:00 car", "10:00 empty"], "10:00", "free"),
    ("R31", [], "07:00", "unknown"),
    # Her window opens 15 minutes before the start.
    ("R2", ANI, "08:44:59", "free"),
    ("R2", ANI, "08:45:00", "reserved_empty Ani"),
    # First the car, then the scan; and the other way round.
    ("R3", [*ANI, "09:02 car"], "09:02", "reserved_empty Ani"),
    ("R3", ANI_PARKED, "09:04", "occupied_verified Ani"),
    ("R3", [*ANI, "08:55 scan Ani"], "09:01", "reserved_empty Ani"),
    ("R3", [*ANI, "08:55 scan Ani", "09:02 car"], "09:02", "occupied_verified Ani"),
    # A car, but nobody checks in.
    ("R4", [*ANI, "09:05 car"], "09:14:59", "reserved_empty Ani"),
    (
        "R4",
        [*ANI, "09:05 car"],
        "09:15:00",
        "occupied_unverified; alert unverified Ani",
    ),
    ("R4", [*ANI, "08:50 car"], "09:09:59", "reserved_empty Ani"),
    (
        "R4",
        [*ANI, "08:50 car"],
        "09:10:00",
        "occupied_unverified; alert unverified Ani",
    ),
    # Nobody comes.
    ("R5", ANI, "09:09:59", "reserved_empty Ani"),
    ("R5", ANI, "09:10:00", "free; missed Ani"),
    ("R5", [*ANI, "09:09:59 car"], "09:10:00", "reserved_empty Ani"),
    ("R5", [*ANI, "09:10:00 car"], "09:10:00", "occupied_unverified; missed Ani"),
    (
        "R5",
        ["07:00 empty", "09:07 book Dewi 09:00 10:00"],
        "09:07",
        "reserved_empty Dewi",
    ),
    (
        "R5",
        ["07:00 empty", "09:07 book Dewi 09:00 10:00"],
        "09:16:59",
        "reserved_empty Dewi",
    ),
    (
        "R5",
        ["07:00 empty", "09:07 book Dewi 09:00 10:00"],
        "09:17:00",
        "free; missed Dewi",
    ),
    # She scans after the alert.
    ("R6", [*ANI, "09:05 car", "09:20 scan Ani"], "09:20", "occupied_verified Ani"),
    # Somebody who booked another bay stands in hers.
    (
        "R7",
        [*ANI, "09:05 car", "09:20 scan-other Cici"],
        "09:20",
        "wrong_bay Cici; alert wrong_bay Cici",
    ),
    (
        "R7",
        [*ANI, "09:05 car", "09:20 scan-other Cici", "09:25 scan Ani"],
        "09:25",
        "occupied_verified Ani",
    ),
    # She leaves early: the bay stays hers until the end.
    ("R8", [*ANI_PARKED, "10:00 empty"], "10:00", "reserved_empty Ani"),
    ("R8", [*ANI_PARKED, "10:00 empty"], "10:59:59", "reserved_empty Ani"),
    ("R8", [*ANI_PARKED, "10:00 empty"], "11:00:00", "free"),
    (
        "R8",
        [*ANI_AND_BUDI_ANI_PARKED, "10:00 empty"],
        "11:00:00",
        "reserved_empty Budi",
    ),
    (
        "R8",
        [*ANI_PARKED, "10:00 empty", "10:20 car", "10:25 empty"],
        "10:36",
        "reserved_empty Ani",
    ),
    # She stays too long.
    ("R9", ANI_PARKED, "11:09:59", "occupied_verified Ani"),
    (
        "R9",
        ANI_PARKED,
        "11:10:00",
        "occupied_verified Ani overstay; alert overstay Ani",
    ),
    (
        "R9",
        ANI_AND_BUDI_ANI_PARKED,
        "11:10:00",
        "occupied_verified Ani overstay; alert overstay Ani",
    ),
    ("R9", [*ANI_PARKED, "11:12 empty"], "11:12:29", "free; alert overstay Ani"),
    ("R9", [*ANI_PARKED, "11:12 empty"], "11:12:30", "free"),
    # The sensor falls silent.
    ("R10", [*ANI_PARKED, "10:00 silent"], "10:00:59", "occupied_verified Ani"),
    ("R10", [*ANI_PARKED, "10:00 silent"], "10:01:00", "unknown"),
    ("R10", [*ANI_PARKED, "10:00 silent", "10:20 back"], "10:21", "unknown"),
    (
        "R10",
        [*ANI_PARKED, "10:00 silent", "10:20 back", "10:21 empty"],
        "10:21",
        "reserved_empty Ani",
    ),
    (
        "R10",
        [*ANI_PARKED, "11:11 silent"],
        "11:12:00",
        "unknown overstay; alert overstay Ani",
    ),
    # She cancels.
    ("R30", ANI, "08:50", "reserved_empty Ani"),
    ("R30", [*ANI, "08:55 cancel Ani"], "08:55", "free"),
    ("R30", [*ANI, "08:55 cancel Ani"], "09:30", "free"),
    # She comes after her booking was missed: it stays missed.
    (
        "R41",
        [*ANI, "09:15 car", "09:16 scan Ani"],
        "09:16",
        "occupied_unverified; missed Ani",
    ),
    (
        "R41",
        [*ANI, "09:10:00 scan Ani", "09:15 car"],
        "09:15",
        "occupied_unverified; missed Ani",
    ),
    # She scans before her window opens: that scan does not count.
    (
        "R42",
        [*ANI, "08:30 car", "08:31 scan Ani"],
        "08:31",
        "occupied_unverified",
    ),
    (
        "R42",
        [*ANI, "08:30 car", "08:31 scan Ani"],
        "08:45",
        "occupied_unverified",
    ),
    (
        "R42",
        [*ANI, "08:30 car", "08:31 scan Ani", "08:45 scan Ani"],
        "08:45",
        "occupied_verified Ani",
    ),
]


@pytest.mark.parametrize(("rule", "story", "at", "expected"), A_NORMAL_DAY)
def test_a_normal_day(rule: str, story: list[str], at: str, expected: str) -> None:
    moment = tell([*story, f"{at} look"])[-1]

    assert show(decide(moment.facts, moment.now)) == expected


OCCUPIED_AND_SOURCE = [
    # rule, story, occupied, source
    ("R31", ["07:00 look"], None, None),
    ("R1", ["07:00 empty"], False, "sensor"),
    ("R1", ["07:00 empty", "08:00 car"], True, "sensor"),
    ("R2", [*ANI, "08:45 look"], False, "reservation"),
    ("R3", [*ANI, "09:02 car"], True, "reservation"),
    ("R3", ANI_PARKED, True, "sensor"),
    # The last reading is remembered while the sensor is silent.
    ("R10", [*ANI_PARKED, "10:00 silent", "10:05 look"], True, "sensor"),
]


@pytest.mark.parametrize(("rule", "story", "occupied", "source"), OCCUPIED_AND_SOURCE)
def test_occupied_and_source(
    rule: str, story: list[str], occupied: bool | None, source: str | None
) -> None:
    moment = tell(story)[-1]
    decision = decide(moment.facts, moment.now)

    assert (decision.occupied, decision.source) == (occupied, source)


def test_a_sensor_that_was_never_heard_is_unknown() -> None:
    """In doubt never green, even if the caller has a reading but forgot the heartbeat."""
    now = tell(["07:00 look"])[-1].now
    reading = Reading(now, now, occupied=False, time_known=True)

    assert decide(Facts(readings=(reading,)), now).state == "unknown"
