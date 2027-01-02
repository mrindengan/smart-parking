"""The bay rules of SPEC m1-03, section 3. Read each row as: this story, looked at then, shows this.

Pattern file: a rule test is a story in plain words (tests/fixtures/stories.py) and the text that
tools/bay_story.py prints for it. The numbers R1, R2 ... are the rows of the SPEC.
"""

from dataclasses import replace

import pytest

from app.domain.rules import DEFAULT_RULES
from app.domain.state_machine import Facts, Reading, decide, effects
from tests.fixtures.stories import show, show_effect, tell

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
    # A scan of somebody else does not keep Ani's bay.
    ("R5", [*ANI_AND_BUDI, "08:50 scan Budi"], "09:10:00", "free; missed Ani"),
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


ANI_LEFT_AT_10 = [*ANI_AND_BUDI_ANI_PARKED, "10:00 empty"]

LEAVING_AND_THE_NEXT_DRIVER = [
    # rule, story, looked at, expected
    # Empty for 29 seconds is a blink of the sensor; 30 seconds is "she left".
    ("R11", [*ANI_PARKED, "10:00:00 empty"], "10:00:10", "reserved_empty Ani"),
    (
        "R11",
        [*ANI_PARKED, "10:00:00 empty", "10:00:29 car"],
        "10:00:29",
        "occupied_verified Ani",
    ),
    (
        "R11",
        [
            *ANI_PARKED,
            "10:00:00 empty",
            "10:00:20 car",
            "10:00:30 empty",
            "10:00:50 car",
        ],
        "10:00:50",
        "occupied_verified Ani",
    ),
    (
        "R11",
        [*ANI_PARKED, "10:00:00 empty", "10:00:30 car"],
        "10:10:29",
        "reserved_empty Ani",
    ),
    (
        "R11",
        [*ANI_PARKED, "10:00:00 empty", "10:00:30 car"],
        "10:10:30",
        "occupied_unverified; alert unverified Ani",
    ),
    (
        "R11",
        [*ANI_PARKED, "10:00:00 empty", "10:00:30 car", "10:05 scan Ani"],
        "10:11",
        "occupied_verified Ani",
    ),
    # The length of the empty time is not known: as 30 seconds.
    (
        "R11",
        [*ANI_PARKED, "10:00:00 empty", "10:00:05 car ?"],
        "10:10:04",
        "reserved_empty Ani",
    ),
    (
        "R11",
        [*ANI_PARKED, "10:00:00 empty", "10:00:05 car ?"],
        "10:10:05",
        "occupied_unverified; alert unverified Ani",
    ),
    # Ani overstays, the sensor blinks, Budi scans: it is still her car.
    (
        "R12",
        [*ANI_AND_BUDI_ANI_PARKED, "11:05:00 empty", "11:05:05 car", "11:06 scan Budi"],
        "11:06",
        "occupied_verified Ani",
    ),
    (
        "R12",
        [*ANI_AND_BUDI_ANI_PARKED, "11:05:00 empty", "11:05:30 car"],
        "11:05:40",
        "reserved_empty Budi",
    ),
    (
        "R12",
        [*ANI_AND_BUDI_ANI_PARKED, "11:05:00 empty", "11:05:30 car", "11:06 scan Budi"],
        "11:06",
        "occupied_verified Budi",
    ),
    (
        "R12",
        [
            *ANI_AND_BUDI_ANI_PARKED,
            "11:05:00 empty",
            "11:05:05 car ?",
            "11:06 scan Budi",
        ],
        "11:06",
        "occupied_unverified",
    ),
    # She checks out, but her car stays. Budi's scan does not make it his car.
    ("R22", [*ANI_PARKED, "10:00 checkout Ani"], "10:00", "occupied_unverified"),
    ("R22", [*ANI_PARKED, "10:00 checkout Ani"], "10:30", "occupied_unverified"),
    (
        "R22",
        [*ANI_AND_BUDI_ANI_PARKED, "10:00 checkout Ani", "11:01 scan Budi"],
        "11:01",
        "occupied_unverified",
    ),
    # Staff looked and check Budi in: that counts, also after a blink.
    (
        "R28",
        [
            *ANI_AND_BUDI_ANI_PARKED,
            "11:05:00 empty",
            "11:05:10 car",
            "11:06 staff-checkin Budi",
        ],
        "11:06",
        "occupied_verified Budi",
    ),
    (
        "R28",
        [
            *ANI_AND_BUDI_ANI_PARKED,
            "11:05:00 empty",
            "11:05:10 car",
            "11:06 staff-checkin Budi",
            "11:30 empty",
            "11:31 car",
        ],
        "11:31",
        "reserved_empty Budi",
    ),
    # Ani left without checking out, and Budi comes a little early.
    ("R29", [*ANI_LEFT_AT_10, "10:55 car"], "10:55", "reserved_empty Ani"),
    ("R29", [*ANI_LEFT_AT_10, "10:55 car"], "11:00", "occupied_unverified"),
    (
        "R29",
        [*ANI_LEFT_AT_10, "10:55 car", "11:01 scan Budi"],
        "11:01",
        "occupied_verified Budi",
    ),
    # Ani is back and scanned again: Budi's scan does not count.
    (
        "R32",
        [*ANI_LEFT_AT_10, "10:40 car", "10:41 scan Ani", "11:01 scan Budi"],
        "11:01",
        "occupied_verified Ani",
    ),
    # Ani is back but did not scan again: a known limit, his scan counts.
    (
        "R33",
        [*ANI_LEFT_AT_10, "10:40 car"],
        "10:50:00",
        "occupied_unverified; alert unverified Ani",
    ),
    (
        "R33",
        [*ANI_LEFT_AT_10, "10:40 car", "11:01 scan Budi"],
        "11:01",
        "occupied_verified Budi",
    ),
    # A flickering sensor does not restart the 10 minutes.
    ("R36", [*ANI, "09:05 car", "09:12:00 empty"], "09:12:02", "reserved_empty Ani"),
    (
        "R36",
        [*ANI, "09:05 car", "09:12:00 empty", "09:12:05 car"],
        "09:14:59",
        "reserved_empty Ani",
    ),
    (
        "R36",
        [*ANI, "09:05 car", "09:12:00 empty", "09:12:05 car"],
        "09:15:00",
        "occupied_unverified; alert unverified Ani",
    ),
    # A repeated "car" or "empty" is not a change, so the 10 minutes run on.
    (
        "4.2-3",
        [*ANI, "09:05 car", "09:12 car"],
        "09:15:00",
        "occupied_unverified; alert unverified Ani",
    ),
    ("4.2-6", [*ANI, "09:05 empty"], "09:10:00", "free; missed Ani"),
    # Section 4.2, item 3: a blink does not end "wrong bay" either.
    (
        "4.2-3",
        [
            *ANI,
            "09:05 car",
            "09:20 scan-other Cici",
            "09:30:00 empty",
            "09:30:05 car",
        ],
        "09:30:05",
        "wrong_bay Cici; alert wrong_bay Cici",
    ),
    # Section 4.2, item 5: a car from long before Budi's booking is not Budi's.
    (
        "4.2-5",
        [*ANI_AND_BUDI, "08:50 car", "11:01 scan Budi"],
        "11:01",
        "occupied_unverified",
    ),
    # Xena's car stays; Ani, who came next, cancelled long ago. Budi's scan does not count.
    (
        "4.2-5",
        [
            "07:00 empty",
            "07:01 book Xena 08:00 08:30",
            "07:02 book Ani 08:45 09:45",
            "07:03 book Budi 10:00 11:00",
            "07:30 cancel Ani",
            "08:00 car",
            "08:01 scan Xena",
            "09:50 scan Budi",
        ],
        "09:50",
        "occupied_verified Xena overstay; alert overstay Xena",
    ),
    # The sensor says "empty" twice: the 30 seconds run from the first one.
    (
        "R11",
        [*ANI_PARKED, "10:00:00 empty", "10:00:20 empty", "10:00:35 car"],
        "10:00:35",
        "reserved_empty Ani",
    ),
    # After a gap of unknown length it may still be Ani's car, also when the gap looks long.
    (
        "R12",
        [*ANI_AND_BUDI_ANI_PARKED, "11:05 empty", "11:06 car ?", "11:07 scan Budi"],
        "11:07",
        "occupied_unverified",
    ),
    # Staff check Budi in while there is no car: nobody looked at a car.
    (
        "R28",
        [
            *ANI_AND_BUDI_ANI_PARKED,
            "11:05:00 empty",
            "11:05:03 staff-checkin Budi",
            "11:05:05 car",
        ],
        "11:05:05",
        "occupied_verified Ani",
    ),
    # A booking that is missed or cancelled is over: it does not stand in the next driver's way.
    (
        "4.2-5",
        [*ANI, "09:15 book Dewi 09:15 10:15", "09:20 car", "09:21 scan Dewi"],
        "09:21",
        "occupied_verified Dewi; missed Ani",
    ),
    (
        "4.2-5",
        [
            *ANI,
            "08:50 cancel Ani",
            "08:55 book Dewi 09:00 10:00",
            "09:01 car",
            "09:02 scan Dewi",
        ],
        "09:02",
        "occupied_verified Dewi",
    ),
]


@pytest.mark.parametrize(
    ("rule", "story", "at", "expected"), LEAVING_AND_THE_NEXT_DRIVER
)
def test_leaving_and_the_next_driver(
    rule: str, story: list[str], at: str, expected: str
) -> None:
    moment = tell([*story, f"{at} look"])[-1]

    assert show(decide(moment.facts, moment.now)) == expected


STRANGER = [*ANI, "08:00 car"]
UNVERIFIED = "occupied_unverified; alert unverified Ani"
CHECK_SENSOR = "reserved_empty Ani; alert check_sensor Ani"
ANI_CHECKED_OUT_DEWI_TAPS = [
    *ANI_PARKED,
    "10:00 checkout Ani",
    "10:02 book Dewi 10:00 11:00",
    "10:03 tap Dewi",
]
DEWI_PARKS_FIRST = ["07:00 empty", "09:05 car", "09:07 book Dewi 09:00 10:00"]

STRANGERS_AND_UNUSUAL_CHECK_INS = [
    # rule, story, looked at, expected
    # A car without a booking was there first: staff hear it 5 minutes before Ani's start.
    ("R16", STRANGER, "08:54:59", "occupied_unverified"),
    ("R16", STRANGER, "08:55:00", UNVERIFIED),
    ("R16", STRANGER, "10:59:59", UNVERIFIED),
    ("R16", STRANGER, "11:00:00", "occupied_unverified"),
    ("R16", [*STRANGER, "08:58 silent"], "09:05", "unknown; alert unverified Ani"),
    # She books when those 5 minutes have begun already: then after her 10 minutes.
    (
        "R16",
        ["07:00 empty", "08:00 car", "08:55 book Ani 09:00 11:00"],
        "08:55",
        UNVERIFIED,
    ),
    (
        "R16",
        ["07:00 empty", "08:00 car", "08:56 book Ani 09:00 11:00"],
        "09:09:59",
        "occupied_unverified",
    ),
    (
        "R16",
        ["07:00 empty", "08:00 car", "08:56 book Ani 09:00 11:00"],
        "09:10:00",
        UNVERIFIED,
    ),
    # Ani checked out, but her car stays: staff hear it when Budi is about to come.
    (
        "R22",
        [*ANI_AND_BUDI_ANI_PARKED, "10:00 checkout Ani"],
        "11:09:59",
        "occupied_unverified",
    ),
    (
        "R22",
        [*ANI_AND_BUDI_ANI_PARKED, "10:00 checkout Ani"],
        "11:10:00",
        "occupied_unverified; alert unverified Budi",
    ),
    # She scans the code at the bay, but the sensor sees no car: the bay stays hers.
    ("R17", [*ANI, "08:55 scan Ani"], "09:09:59", "reserved_empty Ani"),
    ("R17", [*ANI, "08:55 scan Ani"], "09:10:00", CHECK_SENSOR),
    ("R17", [*ANI, "08:55 scan Ani"], "10:59:59", CHECK_SENSOR),
    ("R17", [*ANI, "08:55 scan Ani"], "11:00:00", "free"),
    ("R17", [*ANI, "09:08 scan Ani"], "09:17:59", "reserved_empty Ani"),
    ("R17", [*ANI, "09:08 scan Ani"], "09:18:00", CHECK_SENSOR),
    ("R17", [*ANI, "08:55 staff-checkin Ani"], "09:10:00", CHECK_SENSOR),
    (
        "R17",
        [*ANI, "09:08 scan Ani", "09:18:30 silent"],
        "09:30",
        "unknown; alert check_sensor Ani",
    ),
    (
        "R17",
        ["08:00 book Ani 09:00 11:00", "08:55 scan Ani", "08:57 empty"],
        "09:10:00",
        CHECK_SENSOR,
    ),
    # A second scan does not postpone the alert.
    ("R17", [*ANI, "08:55 scan Ani", "09:08 scan Ani"], "09:10:00", CHECK_SENSOR),
    # The sensor saw her car after the scan, so nothing is wrong with it.
    (
        "R17",
        [*ANI, "08:55 scan Ani", "09:02 car", "10:00 empty"],
        "10:20",
        "reserved_empty Ani",
    ),
    # She only taps "I'm here", which works from anywhere: that does not keep the bay.
    ("R18", [*ANI, "08:55 tap Ani"], "09:09:59", "reserved_empty Ani"),
    ("R18", [*ANI, "08:55 tap Ani"], "09:10:00", "free; missed Ani"),
    (
        "R18",
        [*ANI, "08:55 tap Ani", "09:02 car"],
        "09:02",
        "occupied_verified Ani",
    ),
    (
        "R18",
        [*ANI, "08:55 tap Ani", "09:02 car", "10:00 empty"],
        "10:20",
        "reserved_empty Ani",
    ),
    # Cici booked another bay. Ani may just have parked, so her 10 minutes run first.
    (
        "R23",
        [*ANI, "09:05 car", "09:06 scan-other Cici"],
        "09:14:59",
        "reserved_empty Ani",
    ),
    (
        "R23",
        [*ANI, "09:05 car", "09:06 scan-other Cici"],
        "09:15:00",
        "wrong_bay Cici; alert wrong_bay Cici",
    ),
    # A red sign does not turn amber over a car.
    ("R24", [*ANI, "08:30 car"], "08:45", "occupied_unverified"),
    ("R24", [*ANI, "08:30 car", "08:46 scan Ani"], "08:46", "occupied_verified Ani"),
    # The sensor sees her only much later.
    (
        "R25",
        [*ANI, "08:55 scan Ani", "10:30 car"],
        "10:30",
        "occupied_verified Ani",
    ),
    # Her 10 minutes do not run while a stranger blocks the bay.
    (
        "R27",
        [*STRANGER, "09:30 empty"],
        "09:30:29",
        "reserved_empty Ani; alert unverified Ani",
    ),
    ("R27", [*STRANGER, "09:30 empty"], "09:39:59", "reserved_empty Ani"),
    ("R27", [*STRANGER, "09:30 empty"], "09:40:00", "free; missed Ani"),
    # The alert ends after 30 seconds, also when the sensor falls silent right after that.
    (
        "4.2-19",
        [*STRANGER, "09:30:00 empty", "09:30:10 silent"],
        "09:35",
        "unknown",
    ),
    # Dewi parks first and books second.
    ("R35", DEWI_PARKS_FIRST, "09:07", "occupied_unverified"),
    ("R35", DEWI_PARKS_FIRST, "09:16:59", "occupied_unverified"),
    (
        "R35",
        DEWI_PARKS_FIRST,
        "09:17:00",
        "occupied_unverified; alert unverified Dewi",
    ),
    (
        "R35",
        [*DEWI_PARKS_FIRST, "09:08 scan Dewi"],
        "09:08",
        "occupied_verified Dewi",
    ),
    # The same when an earlier booking was cancelled, or checked out by mistake.
    (
        "R35",
        [
            *ANI,
            "08:30 car",
            "08:40 cancel Ani",
            "09:02 book Dewi 09:00 10:00",
            "09:03 scan Dewi",
        ],
        "09:03",
        "occupied_verified Dewi",
    ),
    (
        "R35",
        [
            *ANI_PARKED,
            "10:00 checkout Ani",
            "10:02 book Ani2 10:00 11:00",
            "10:03 scan Ani2",
        ],
        "10:03",
        "occupied_verified Ani2",
    ),
    # A tap is not enough then: it can come from anywhere, and this may still be Ani's car.
    ("R35", ANI_CHECKED_OUT_DEWI_TAPS, "10:03", "occupied_unverified"),
    (
        "R35",
        ANI_CHECKED_OUT_DEWI_TAPS,
        "10:12:00",
        "occupied_unverified; alert unverified Dewi",
    ),
    (
        "R35",
        [*ANI_CHECKED_OUT_DEWI_TAPS, "10:05 empty"],
        "10:15:00",
        "free; missed Dewi",
    ),
    (
        "R35",
        [*ANI_CHECKED_OUT_DEWI_TAPS, "10:05 scan Dewi"],
        "10:05",
        "occupied_verified Dewi",
    ),
    (
        "R35",
        [*ANI_CHECKED_OUT_DEWI_TAPS, "10:05 staff-checkin Dewi"],
        "10:05",
        "occupied_verified Dewi",
    ),
    # Nobody else booked: a tap is enough.
    (
        "R35",
        [*DEWI_PARKS_FIRST, "09:08 tap Dewi"],
        "09:08",
        "occupied_verified Dewi",
    ),
    # But not when we know whose car it is, or when he booked for later.
    (
        "R35",
        [*ANI_PARKED, "11:05 book Dewi 11:00 12:00", "11:06 scan Dewi"],
        "11:06",
        "occupied_verified Ani",
    ),
    (
        "R35",
        [
            *ANI_PARKED,
            "10:00 checkout Ani",
            "10:05 book Budi 11:15 12:15",
            "11:12 scan Budi",
        ],
        "11:12",
        "occupied_unverified; alert unverified Budi",
    ),
    # The bay was empty when Dewi booked, and nobody knows for how long: it may be Ani's old car.
    (
        "R35",
        [
            *ANI_PARKED,
            "10:00 checkout Ani",
            "10:01 empty",
            "10:02 book Dewi 10:00 11:00",
            "10:03 car ?",
            "10:04 scan Dewi",
        ],
        "10:04",
        "occupied_unverified",
    ),
    # Every earlier booking is asked, not only the first one: this is Xena's car.
    (
        "R35",
        [
            "07:00 empty",
            "07:10 book Ani 07:30 08:00",
            "07:20 book Xena 08:15 08:45",
            "07:40 cancel Ani",
            "08:16 car",
            "08:17 scan Xena",
            "09:01 book Dewi 09:00 10:00",
            "09:02 scan Dewi",
        ],
        "09:02",
        "occupied_verified Xena overstay; alert overstay Xena; missed Ani",
    ),
    # Booked at exactly the start: still parked first.
    (
        "R35",
        [
            *ANI,
            "08:30 car",
            "08:40 cancel Ani",
            "09:00 book Dewi 09:00 10:00",
            "09:03 scan Dewi",
        ],
        "09:03",
        "occupied_verified Dewi",
    ),
    # A car at exactly the end of Ani's booking is not hers.
    (
        "4.2-5",
        [
            *ANI,
            "08:01 book Budi 11:15 12:15",
            "08:55 scan Ani",
            "11:00:00 car",
            "11:01 scan Budi",
        ],
        "11:01",
        "occupied_verified Budi",
    ),
    # "car ?" after her booking: perhaps still her car, so staff look (R44), but no overstay.
    (
        "R44",
        [*ANI_PARKED, "10:50 empty", "10:55 scan Ani", "11:05 car ?"],
        "11:11",
        "occupied_unverified; alert check_sensor Ani",
    ),
    # Cici scans a bay that is empty, or where Ani is parked.
    ("R37", [*ANI, "08:50 scan-other Cici"], "08:50", "reserved_empty Ani"),
    ("R37", [*ANI, "08:50 scan-other Cici", "09:05 car"], "09:15:00", UNVERIFIED),
    (
        "R37",
        [*ANI_PARKED, "09:30 scan-other Cici"],
        "09:30",
        "occupied_verified Ani",
    ),
    # "Wrong bay" ends when that car leaves.
    (
        "R37",
        [*ANI, "09:05 car", "09:20 scan-other Cici", "09:30 empty"],
        "09:30:30",
        "reserved_empty Ani",
    ),
    (
        "R37",
        [*ANI, "09:05 car", "09:20 scan-other Cici", "09:30 empty", "09:32 car"],
        "09:32",
        "reserved_empty Ani",
    ),
    # Ani was parked when Cici scanned, so after Ani's check-out it is still not Cici's car.
    (
        "R43",
        [*ANI_PARKED, "09:30 scan-other Cici", "10:00 checkout Ani"],
        "10:00",
        "occupied_unverified",
    ),
    (
        "R43",
        [
            *ANI,
            "09:05 car",
            "09:20 scan-other Cici",
            "09:25 scan Ani",
            "10:00 checkout Ani",
        ],
        "10:05",
        "occupied_unverified",
    ),
    (
        "R43",
        [*ANI_PARKED, "10:00 checkout Ani", "10:02 scan-other Cici"],
        "10:02",
        "wrong_bay Cici; alert wrong_bay Cici",
    ),
    # Nobody looked while it happened: the answer is the same.
    ("R38", [*ANI, "09:15 car"], "09:20", "occupied_unverified; missed Ani"),
    # The sensor sees a car only after her booking ended. Hers or a stranger's? Staff look.
    (
        "R44",
        [*ANI, "08:55 scan Ani", "10:59:59 car"],
        "11:00:00",
        "occupied_verified Ani",
    ),
    (
        "R44",
        [*ANI, "08:55 scan Ani", "11:00:00 car"],
        "11:09:59",
        "occupied_unverified",
    ),
    (
        "R44",
        [*ANI, "08:55 scan Ani", "11:00:00 car"],
        "11:10:00",
        "occupied_unverified; alert check_sensor Ani",
    ),
    (
        "R44",
        [*ANI, "08:55 scan Ani", "11:30 car"],
        "11:30",
        "occupied_unverified; alert check_sensor Ani",
    ),
    # She checked out, so it is not her car.
    (
        "R44",
        [*ANI, "08:55 scan Ani", "10:50 checkout Ani", "11:30 car"],
        "11:30",
        "occupied_unverified",
    ),
    # The next car, and a car after one that the sensor did see: nothing to check.
    (
        "R44",
        [*ANI, "08:55 scan Ani", "11:30 car", "11:40 empty", "11:50 car"],
        "11:50",
        "occupied_unverified",
    ),
    ("R44", [*ANI_PARKED, "10:00 empty", "11:30 car"], "11:30", "occupied_unverified"),
    # Budi scans: now we know whose car it is.
    (
        "R44",
        [*ANI_AND_BUDI, "08:55 scan Ani", "11:05 car"],
        "11:25:00",
        "occupied_unverified; alert check_sensor Ani; alert unverified Budi",
    ),
    (
        "R44",
        [*ANI_AND_BUDI, "08:55 scan Ani", "11:05 car", "11:16 scan Budi"],
        "11:16",
        "occupied_verified Budi",
    ),
    # Section 4.2, item 7: Budi scanned at the bay while Ani's car was still there.
    (
        "4.2-7",
        [*ANI_AND_BUDI_ANI_PARKED, "11:16 scan Budi", "11:20 empty"],
        "11:31",
        "reserved_empty Budi",
    ),
    # Item 17: a scan before the window opens does not keep the bay.
    ("4.2-17", [*ANI, "08:31 scan Ani"], "09:10:00", "free; missed Ani"),
    # Item 20: "wrong bay" is also told when nobody booked this bay, and replaces "unverified".
    (
        "4.2-20",
        ["07:00 empty", "08:00 car", "08:05 scan-other Cici"],
        "08:05",
        "wrong_bay Cici; alert wrong_bay Cici",
    ),
    (
        "4.2-20",
        [*STRANGER, "08:05 scan-other Cici"],
        "08:55",
        "wrong_bay Cici; alert wrong_bay Cici",
    ),
]


@pytest.mark.parametrize(
    ("rule", "story", "at", "expected"), STRANGERS_AND_UNUSUAL_CHECK_INS
)
def test_strangers_and_unusual_check_ins(
    rule: str, story: list[str], at: str, expected: str
) -> None:
    moment = tell([*story, f"{at} look"])[-1]

    assert show(decide(moment.facts, moment.now)) == expected


ANI_PARKED_THEN_SILENT = [*ANI_PARKED, "10:00 silent", "10:20 back"]
NOBODY_THEN_SILENT = [*ANI, "09:05 silent"]
WIFI_WAS_OFF = [
    *ANI_PARKED_THEN_SILENT,
    "10:20 late empty 10:05",
    "10:20 late car 10:15",
]

SILENT_SENSOR = [
    # rule, story, looked at, expected
    # A power cut does not cancel her scan.
    (
        "R13",
        [*ANI_PARKED_THEN_SILENT, "10:20 car"],
        "10:20",
        "occupied_verified Ani",
    ),
    (
        "R13",
        [*ANI_PARKED_THEN_SILENT, "10:20 car ?"],
        "10:20",
        "occupied_verified Ani",
    ),
    (
        "R13",
        [*ANI_PARKED_THEN_SILENT, "10:20 car"],
        "11:10:00",
        "occupied_verified Ani overstay; alert overstay Ani",
    ),
    # We cannot say "nobody came" while we cannot see.
    ("R26", NOBODY_THEN_SILENT, "09:05:59", "reserved_empty Ani"),
    ("R26", NOBODY_THEN_SILENT, "09:10", "unknown"),
    ("R26", [*NOBODY_THEN_SILENT, "09:30 back"], "09:30", "unknown"),
    (
        "R26",
        [*NOBODY_THEN_SILENT, "09:30 back", "09:30 empty"],
        "09:30",
        "free; missed Ani",
    ),
    (
        "R26",
        [*NOBODY_THEN_SILENT, "09:30 back", "09:30 car"],
        "09:39:59",
        "reserved_empty Ani",
    ),
    # An alert ends with its booking, also when the sensor falls silent right after that.
    ("4.2-16", [*ANI, "08:55 scan Ani", "10:59:30 silent"], "11:05", "unknown"),
    ("4.2-16", [*STRANGER, "08:56 cancel Ani", "08:56:10 silent"], "09:00", "unknown"),
    # At 09:17 we still saw an empty bay, so Dewi is missed.
    (
        "R26",
        ["07:00 empty", "09:07 book Dewi 09:00 10:00", "09:16:30 silent"],
        "09:20",
        "unknown; missed Dewi",
    ),
    # Silent until after her booking: nobody can say whether she came.
    (
        "R26",
        [*NOBODY_THEN_SILENT, "11:30 back", "11:30 empty"],
        "11:30",
        "free",
    ),
    # Only the Wi-Fi failed: the sensor saved what it saw. The bay was empty for 10 minutes.
    ("R39", WIFI_WAS_OFF, "10:20", "reserved_empty Ani"),
    ("R39", WIFI_WAS_OFF, "10:24:59", "reserved_empty Ani"),
    ("R39", WIFI_WAS_OFF, "10:25:00", "occupied_unverified; alert unverified Ani"),
    ("R39", [*WIFI_WAS_OFF, "10:21 scan Ani"], "10:26", "occupied_verified Ani"),
    # The same, but the sensor only blinked: it is still her car.
    (
        "R39",
        [
            *ANI_PARKED_THEN_SILENT,
            "10:20 late empty 10:05:00",
            "10:20 late car 10:05:05",
        ],
        "10:20",
        "occupied_verified Ani",
    ),
    # Section 4.2, item 16: she parked, left and came back while the Wi-Fi was off. Not missed.
    (
        "4.2-16",
        [
            *ANI,
            "09:01 silent",
            "09:20 back",
            "09:20 late car 09:03",
            "09:20 late empty 09:08",
            "09:20 late car 09:15",
        ],
        "09:20",
        "reserved_empty Ani",
    ),
    # The Wi-Fi failed just before she parked. At 09:10 the sign had turned green for everybody,
    # so the saved reading does not undo that: missed stays missed (R41).
    (
        "4.2-16",
        [*ANI, "09:09:40 silent", "09:20 back", "09:20 late car 09:09:50"],
        "09:20",
        "occupied_unverified; missed Ani",
    ),
]


@pytest.mark.parametrize(("rule", "story", "at", "expected"), SILENT_SENSOR)
def test_a_silent_sensor(rule: str, story: list[str], at: str, expected: str) -> None:
    moment = tell([*story, f"{at} look"])[-1]

    assert show(decide(moment.facts, moment.now)) == expected


CLOSED_SIGN = "occupied_unverified; alert booked_bay_closed Ani"
CLOSED = [*ANI, "08:00 staff occupied_unverified until 10:00"]
STUCK_ON_CAR = ["07:00 empty", "08:00 car", "09:00 staff free until 12:00"]
ANI_AND_A_STUCK_SENSOR = [*ANI, "08:00 car", "08:30 staff free until 09:30"]

STAFF_SIGNS = [
    # rule, story, looked at, expected
    # A sign set by staff stays until its end, whatever the sensor says.
    (
        "R14",
        ["07:00 empty", "09:00 staff occupied_unverified until 12:00"],
        "09:00",
        "occupied_unverified",
    ),
    (
        "R14",
        [
            "07:00 empty",
            "09:00 staff occupied_unverified until 12:00",
            "09:20 car",
            "09:25 empty",
        ],
        "11:59:59",
        "occupied_unverified",
    ),
    (
        "R14",
        ["07:00 empty", "09:00 staff occupied_unverified until 12:00"],
        "12:00:00",
        "free",
    ),
    # The sensor is stuck on "car" and staff say "free".
    ("R15", STUCK_ON_CAR, "09:00", "free"),
    ("R15", [*STUCK_ON_CAR, "09:30 car"], "11:59:59", "free"),
    ("R15", STUCK_ON_CAR, "12:00:00", "occupied_unverified"),
    ("R15", [*STUCK_ON_CAR, "10:00 staff-ends"], "10:00", "occupied_unverified"),
    ("R15", ["07:00 empty", "09:00 staff free until 12:00"], "12:00:00", "free"),
    # A car arrives: red at once, and the staff sign is over for good.
    (
        "R15",
        [*STUCK_ON_CAR, "09:30 empty", "10:00 car"],
        "10:00",
        "occupied_unverified",
    ),
    (
        "R15",
        [*STUCK_ON_CAR, "09:30 empty", "10:00 car", "10:30 empty"],
        "10:30",
        "free",
    ),
    (
        "R15",
        [*STUCK_ON_CAR, "09:30:00 empty", "09:30:05 car"],
        "09:30:05",
        "occupied_unverified",
    ),
    ("R15", ["09:00 staff free until 12:00"], "09:00", "unknown"),
    (
        "R15",
        ["09:00 staff free until 12:00", "09:30 car"],
        "09:30",
        "occupied_unverified",
    ),
    # Staff close a booked bay: they hear it at once, and her 10 minutes wait.
    ("R19", CLOSED, "08:00", CLOSED_SIGN),
    ("R19", CLOSED, "09:10", CLOSED_SIGN),
    ("R19", CLOSED, "10:00:00", "reserved_empty Ani"),
    ("R19", CLOSED, "10:09:59", "reserved_empty Ani"),
    ("R19", CLOSED, "10:10:00", "free; missed Ani"),
    ("R19", [*CLOSED, "09:05 staff-ends"], "09:14:59", "reserved_empty Ani"),
    ("R19", [*CLOSED, "09:05 staff-ends"], "09:15:00", "free; missed Ani"),
    (
        "R19",
        [*ANI, "08:00 staff occupied_unverified until 09:00"],
        "08:00",
        "occupied_unverified",
    ),
    ("R19", [*CLOSED, "09:30 cancel Ani"], "09:30", "occupied_unverified"),
    # Ani is parked there already, so only Budi has a problem.
    (
        "R19",
        [*ANI_PARKED, "09:30 staff occupied_unverified until 12:00"],
        "09:30",
        "occupied_unverified",
    ),
    (
        "R19",
        [*ANI_AND_BUDI_ANI_PARKED, "09:30 staff occupied_unverified until 12:00"],
        "09:30",
        "occupied_unverified; alert booked_bay_closed Budi",
    ),
    ("R19", [*CLOSED, "09:02 car", "09:04 scan Ani"], "09:04", "occupied_unverified"),
    # A blink or a silent sensor does not mean that she is gone.
    (
        "R19",
        [
            *ANI_PARKED,
            "09:30 staff occupied_unverified until 12:00",
            "09:40:00 empty",
        ],
        "09:40:29",
        "occupied_unverified",
    ),
    (
        "R19",
        [
            *ANI_PARKED,
            "09:30 staff occupied_unverified until 12:00",
            "09:40:00 empty",
        ],
        "09:40:30",
        CLOSED_SIGN,
    ),
    (
        "R19",
        [*ANI_PARKED, "09:20 silent", "09:30 staff occupied_unverified until 12:00"],
        "09:30",
        "occupied_unverified",
    ),
    # Ani left, and a stranger stands there now.
    (
        "R19",
        [
            *ANI_PARKED,
            "09:30 empty",
            "09:31 car",
            "09:32 staff occupied_unverified until 12:00",
        ],
        "09:32",
        CLOSED_SIGN,
    ),
    # The same after a Wi-Fi failure: the late readings say that she left.
    (
        "R19",
        [*WIFI_WAS_OFF, "10:21 staff occupied_unverified until 12:00"],
        "10:21",
        CLOSED_SIGN,
    ),
    # Her booking is over, so nobody has a problem any more.
    (
        "R19",
        [*ANI, "08:00 staff occupied_unverified until 12:00"],
        "10:59:59",
        CLOSED_SIGN,
    ),
    (
        "R19",
        [*ANI, "08:00 staff occupied_unverified until 12:00"],
        "11:00:00",
        "occupied_unverified",
    ),
    # At 10:10 we still saw an empty bay, so she is missed, also when nobody looked then.
    (
        "R19",
        [*CLOSED, "10:09:30 silent", "10:20 back", "10:20 car"],
        "10:20",
        "occupied_unverified; missed Ani",
    ),
    # A car came while the bay was closed: her 10 minutes start when it opens.
    ("R19", [*CLOSED, "09:20 car"], "10:09:59", "reserved_empty Ani"),
    ("R19", [*CLOSED, "09:20 car"], "10:10:00", UNVERIFIED),
    # Section 4.2, item 6: her 10 minutes were over before staff closed the bay.
    (
        "4.2-6",
        [*ANI, "09:05 car", "09:20 staff occupied_unverified until 09:40"],
        "09:20",
        "occupied_unverified; alert booked_bay_closed Ani; alert unverified Ani",
    ),
    (
        "4.2-6",
        [*ANI, "09:05 car", "09:20 staff occupied_unverified until 09:40"],
        "09:40",
        UNVERIFIED,
    ),
    # Ani stays too long under a staff sign: staff hear it, but the sign is theirs.
    (
        "R14",
        [*ANI_PARKED, "11:11 staff occupied_unverified until 12:00"],
        "11:11",
        "occupied_unverified; alert overstay Ani",
    ),
    # Item 12: a newer sign replaces the older one. Amber is not "closed", so her time runs.
    (
        "4.2-12",
        [*CLOSED, "09:05 staff reserved_empty until 12:00"],
        "09:14:59",
        "reserved_empty",
    ),
    (
        "4.2-12",
        [*CLOSED, "09:05 staff reserved_empty until 12:00"],
        "09:15:00",
        "reserved_empty; missed Ani",
    ),
    # The sensor falls silent under a staff sign.
    (
        "R20",
        ["07:00 empty", "09:00 staff occupied_unverified until 12:00", "09:30 silent"],
        "09:40",
        "occupied_unverified",
    ),
    (
        "R20",
        ["07:00 empty", "09:00 staff occupied_unverified until 12:00", "09:30 silent"],
        "12:00",
        "unknown",
    ),
    (
        "R20",
        [*ANI, "08:01 silent", "08:10 staff wrong_bay until 10:00"],
        "08:10",
        "wrong_bay; alert booked_bay_closed Ani",
    ),
    # But "free" is not trusted while we cannot see.
    ("R21", [*STUCK_ON_CAR, "09:30 silent"], "09:30:59", "free"),
    ("R21", [*STUCK_ON_CAR, "09:30 silent"], "09:31", "unknown"),
    (
        "R21",
        [*STUCK_ON_CAR, "09:30 silent", "10:00 back", "10:00 car"],
        "10:00",
        "free",
    ),
    # After a restart the sensor has looked again, so its "car" ends a staff "free".
    ("R45", [*STUCK_ON_CAR, "09:40 car ?"], "09:40", "occupied_unverified"),
    (
        "R45",
        [*STUCK_ON_CAR, "09:30 silent", "09:40 back", "09:40 car ?"],
        "11:59",
        "occupied_unverified",
    ),
    ("R45", [*STUCK_ON_CAR, "09:40 car ?", "10:00 empty"], "10:00", "free"),
    (
        "R45",
        [*STUCK_ON_CAR, "09:40 car ?", "09:50 staff free until 12:00"],
        "11:59",
        "free",
    ),
    # Ani has booked: it may be her car, so she gets her 10 minutes.
    (
        "R45",
        [*ANI, "08:00 car", "08:30 staff free until 12:00", "09:05 car ?"],
        "09:14:59",
        "reserved_empty Ani",
    ),
    (
        "R45",
        [*ANI, "08:00 car", "08:30 staff free until 12:00", "09:05 car ?"],
        "09:15:00",
        UNVERIFIED,
    ),
    # Staff say "no car here", and Ani has booked: the booking rules go on.
    ("R34", ANI_AND_A_STUCK_SENSOR, "08:44:59", "free"),
    ("R34", ANI_AND_A_STUCK_SENSOR, "08:45:00", "reserved_empty Ani"),
    ("R34", ANI_AND_A_STUCK_SENSOR, "09:10:00", "free; missed Ani"),
    ("R34", ANI_AND_A_STUCK_SENSOR, "09:30:00", "occupied_unverified; missed Ani"),
    (
        "R34",
        [*ANI_AND_A_STUCK_SENSOR, "09:03 scan Ani"],
        "09:03",
        "occupied_verified Ani",
    ),
    (
        "R34",
        [*ANI_AND_A_STUCK_SENSOR, "09:03 scan Ani"],
        "09:45",
        "occupied_verified Ani",
    ),
    (
        "R34",
        [*ANI_AND_A_STUCK_SENSOR, "09:03 staff-checkin Ani"],
        "09:03",
        "occupied_verified Ani",
    ),
    (
        "R34",
        [*ANI_AND_A_STUCK_SENSOR, "09:03 tap Ani"],
        "09:09:59",
        "reserved_empty Ani",
    ),
    ("R34", [*ANI_AND_A_STUCK_SENSOR, "09:03 tap Ani"], "09:10:00", "free; missed Ani"),
    # She scans too late for her booking, but the sign must not stay green over her car.
    (
        "4.2-12",
        [*ANI_AND_A_STUCK_SENSOR, "09:15 scan Ani"],
        "09:15",
        "occupied_unverified; missed Ani",
    ),
    # Cici booked another bay, but she stands here: never green over a car that may be hers.
    (
        "4.2-12",
        [*STUCK_ON_CAR, "09:20 scan-other Cici"],
        "09:20",
        "wrong_bay Cici; alert wrong_bay Cici",
    ),
    (
        "4.2-12",
        [*ANI_AND_A_STUCK_SENSOR, "09:03 scan-other Cici"],
        "09:12:59",
        "reserved_empty Ani",
    ),
    (
        "4.2-12",
        ["07:00 empty", "09:00 staff free until 12:00", "09:20 scan-other Cici"],
        "09:20",
        "free",
    ),
    # Staff looked, so the bay was empty, also when the next car comes within 30 seconds.
    (
        "4.2-12",
        [
            *ANI_AND_BUDI_ANI_PARKED,
            "11:16:00 staff free until 12:00",
            "11:16:10 scan Budi",
        ],
        "11:16:10",
        "occupied_verified Budi",
    ),
    # The sensor sees no car when she scans: the bay stays hers, but without a car.
    (
        "4.2-12",
        [*ANI, "08:50 staff free until 12:00", "08:55 scan Ani"],
        "09:10:00",
        CHECK_SENSOR,
    ),
    # Staff "free" ended at 09:05, so her tap counted for the car, until the sensor fell silent.
    (
        "4.2-16",
        [
            *ANI,
            "08:00 car",
            "08:30 staff free until 09:05",
            "09:03 tap Ani",
            "09:04:20 silent",
            "09:20 back",
            "09:20 empty",
        ],
        "09:31",
        "reserved_empty Ani",
    ),
    # Ani scanned before staff said "free". Afterwards that scan is over.
    (
        "4.2-12",
        [*ANI_PARKED, "10:00 staff free until 10:30"],
        "10:29",
        "reserved_empty Ani",
    ),
    (
        "4.2-12",
        [*ANI_PARKED, "10:00 staff free until 10:30"],
        "10:39:59",
        "reserved_empty Ani",
    ),
    ("4.2-12", [*ANI_PARKED, "10:00 staff free until 10:30"], "10:40:00", UNVERIFIED),
    # Her 10 minutes run from the moment staff said "free", not from a second sign or reading.
    (
        "4.2-12",
        [*STRANGER, "09:05 staff free until 12:00"],
        "09:14:59",
        "reserved_empty Ani",
    ),
    (
        "4.2-12",
        [*STRANGER, "09:05 staff free until 12:00"],
        "09:15:00",
        "free; missed Ani",
    ),
    (
        "4.2-12",
        [*ANI_AND_A_STUCK_SENSOR, "09:05 staff free until 12:00"],
        "09:10:00",
        "free; missed Ani",
    ),
    (
        "4.2-12",
        [*ANI_AND_A_STUCK_SENSOR, "09:05 empty"],
        "09:10:00",
        "free; missed Ani",
    ),
    # The alert about the "stranger" ends, also when nobody looks before the sensor is silent.
    (
        "4.2-19",
        [*STRANGER, "09:05 staff free until 12:00", "09:06 silent"],
        "09:08",
        "unknown",
    ),
]


@pytest.mark.parametrize(("rule", "story", "at", "expected"), STAFF_SIGNS)
def test_signs_set_by_staff(
    rule: str, story: list[str], at: str, expected: str
) -> None:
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
    # While a staff sign shows, it is "manual"; the reading is still remembered.
    ("R14", CLOSED, False, "manual"),
    ("R14", ["07:00 staff wrong_bay until 09:00"], None, "manual"),
    ("R15", STUCK_ON_CAR, True, "manual"),
    (
        "R15",
        [*STUCK_ON_CAR, "09:30 empty", "10:00 car", "10:30 empty"],
        False,
        "sensor",
    ),
    ("R21", [*STUCK_ON_CAR, "09:30 silent", "09:31 look"], True, "sensor"),
    ("R34", [*ANI_AND_A_STUCK_SENSOR, "08:45 look"], True, "reservation"),
]


@pytest.mark.parametrize(("rule", "story", "occupied", "source"), OCCUPIED_AND_SOURCE)
def test_occupied_and_source(
    rule: str, story: list[str], occupied: bool | None, source: str | None
) -> None:
    moment = tell(story)[-1]
    decision = decide(moment.facts, moment.now)

    assert (decision.occupied, decision.source) == (occupied, source)


def test_a_blink_needs_two_known_times() -> None:
    """R11 for an "empty" without a known time; the story language only has "car ?"."""
    moment = tell([*ANI_PARKED, "10:00:00 empty", "10:00:05 car"])[-1]
    *earlier, empty, car = moment.facts.readings
    readings = (*earlier, replace(empty, time_known=False), car)
    facts = replace(moment.facts, readings=readings)

    assert show(decide(moment.facts, moment.now)) == "occupied_verified Ani"
    assert show(decide(facts, moment.now)) == "reserved_empty Ani"


def test_a_sensor_that_was_never_heard_is_unknown() -> None:
    """In doubt never green, even if the caller has a reading but forgot the heartbeat."""
    now = tell(["07:00 look"])[-1].now
    reading = Reading(now, now, occupied=False, time_known=True)

    assert decide(Facts(readings=(reading,)), now).state == "unknown"


# R46 (SPEC m1-04, M24 and M25): a bay that was seen empty for 30 seconds is emptied, also when a
# power cut hides what came before or after.
DEWI_THEN_BUDI = ["07:00 empty", "08:00 book Budi 10:00 11:00", "08:10 car"]
POWER_CUT_THEN_A_CAR = ["10:05 silent", "10:07 back", "10:07 car ?"]
ANI_LEFT_IN_THE_DARK = [
    *("07:00 empty", "08:00 book Ani 09:00 10:00", "08:01 book Budi 10:30 11:30"),
    *("09:02 car", "09:04 scan Ani", "09:50 silent"),
]
BUDI_PARKS_AT_1030 = ["10:30 car", "10:31 scan Budi"]

SEEN_EMPTY = [
    # The bay was seen empty from 08:40 to 10:05, so the car of 10:07 is a new one.
    (
        "M24",
        [*DEWI_THEN_BUDI, "08:40 empty", "10:05 empty", *POWER_CUT_THEN_A_CAR],
        "10:07",
        "reserved_empty Budi",
    ),
    (
        "M24",
        [
            *DEWI_THEN_BUDI,
            *("08:40 empty", "10:05 empty", *POWER_CUT_THEN_A_CAR, "10:08 scan Budi"),
        ],
        "10:08",
        "occupied_verified Budi",
    ),
    # Seen empty for only 10 seconds: it may still be Dewi's car.
    (
        "M24",
        [*DEWI_THEN_BUDI, "10:04:50 empty", "10:05 empty", *POWER_CUT_THEN_A_CAR],
        "10:07",
        "occupied_unverified; alert unverified Budi",
    ),
    # The limit is exactly 30 seconds.
    (
        "M24",
        [*DEWI_THEN_BUDI, "10:04:31 empty", "10:05 empty", *POWER_CUT_THEN_A_CAR],
        "10:07",
        "occupied_unverified; alert unverified Budi",
    ),
    (
        "M24",
        [*DEWI_THEN_BUDI, "10:04:30 empty", "10:05 empty", *POWER_CUT_THEN_A_CAR],
        "10:07",
        "reserved_empty Budi",
    ),
    # Ani left during the power cut. Budi's car came after the bay was seen empty for 23 minutes.
    (
        "M25",
        [*ANI_LEFT_IN_THE_DARK, "10:07 back", "10:07 empty ?", *BUDI_PARKS_AT_1030],
        "10:31",
        "occupied_verified Budi",
    ),
    # Seen empty for 10 seconds, or for 29: it may be Ani's car, also after Budi's scan.
    (
        "M25",
        [
            *ANI_LEFT_IN_THE_DARK,
            *("10:29:50 back", "10:29:50 empty ?", *BUDI_PARKS_AT_1030),
        ],
        "10:31",
        "occupied_unverified; alert unverified Budi",
    ),
    (
        "M25",
        [
            *ANI_LEFT_IN_THE_DARK,
            *("10:29:31 back", "10:29:31 empty ?", *BUDI_PARKS_AT_1030),
        ],
        "10:31",
        "occupied_unverified; alert unverified Budi",
    ),
    (
        "M25",
        [
            *ANI_LEFT_IN_THE_DARK,
            *("10:29:30 back", "10:29:30 empty ?", *BUDI_PARKS_AT_1030),
        ],
        "10:31",
        "occupied_verified Budi",
    ),
]


@pytest.mark.parametrize(("row", "story", "at", "expected"), SEEN_EMPTY)
def test_r46_a_bay_that_was_seen_empty_is_emptied(
    row: str, story: list[str], at: str, expected: str
) -> None:
    moment = tell([*story, f"{at} look"])[-1]

    assert show(decide(moment.facts, moment.now)) == expected


def told_after_each_line(story: list[str]) -> list[tuple[str, str]]:
    """Play a story, look after every line, and list who must hear what: (time, effect)."""
    told: list[tuple[str, str]] = []
    before = None
    for moment in tell(story):
        after = decide(moment.facts, moment.now)
        clock = moment.line.split()[0]
        told += [(clock, show_effect(effect)) for effect in effects(before, after)]
        before = after
    return told


ANI_NOT_CHECKED_IN = [*ANI, "09:05 car", "09:15 look"]

TOLD_ONCE = [
    # rule, story, what staff and drivers are told, and when
    (
        "E1",
        [*ANI_NOT_CHECKED_IN, "09:16 look", "09:17 look"],
        [("09:15", "alert unverified Ani")],
    ),
    ("E1", [*ANI, "09:10 look", "09:11 look"], [("09:10", "missed Ani")]),
    (
        "E1",
        [*ANI_AND_BUDI, "08:30 staff wrong_bay until 12:00", "08:31 look"],
        [
            ("08:30", "alert booked_bay_closed Ani"),
            ("08:30", "alert booked_bay_closed Budi"),
        ],
    ),
    # The sensor blinks, or is silent for a while: not told again.
    (
        "E2",
        [*ANI_NOT_CHECKED_IN, "09:20:00 empty", "09:20:05 car", "09:21 look"],
        [("09:15", "alert unverified Ani")],
    ),
    (
        "E2",
        [
            *ANI_NOT_CHECKED_IN,
            "09:20 silent",
            "09:22 look",
            "09:30 back",
            "09:30 car",
        ],
        [("09:15", "alert unverified Ani")],
    ),
    (
        "E2",
        [
            *ANI,
            "08:55 scan Ani",
            "09:10 look",
            "09:12 silent",
            "09:15 look",
            "09:30 back",
            "09:30 empty",
        ],
        [("09:10", "alert check_sensor Ani")],
    ),
    # The bay was emptied and another car came: told again.
    (
        "E2",
        [*ANI_NOT_CHECKED_IN, "09:20:00 empty", "09:20:30 car", "09:30:30 look"],
        [("09:15", "alert unverified Ani"), ("09:30:30", "alert unverified Ani")],
    ),
    # Her car was not seen, and now a car is there after her booking: worth a second look.
    (
        "R44",
        [*ANI, "08:55 scan Ani", "09:10 look", "11:00 look", "11:30 car", "11:31 look"],
        [("09:10", "alert check_sensor Ani"), ("11:30", "alert check_sensor Ani")],
    ),
    # Staff close the bay and open it again: the first alert is not repeated.
    (
        "E2",
        [
            *ANI_NOT_CHECKED_IN,
            "09:20 staff occupied_unverified until 10:00",
            "09:25 staff-ends",
        ],
        [("09:15", "alert unverified Ani"), ("09:20", "alert booked_bay_closed Ani")],
    ),
]


@pytest.mark.parametrize(("rule", "story", "expected"), TOLD_ONCE)
def test_everybody_is_told_once(
    rule: str, story: list[str], expected: list[tuple[str, str]]
) -> None:
    told = told_after_each_line(story)

    assert [each for each in told if each[1] != "changed"] == expected


WHAT_IS_NEW = [
    # rule, story, looked at first, looked at next, what is new
    ("E3", ANI, "08:50", "08:51", []),
    ("E3", ANI_NOT_CHECKED_IN, "09:16", "09:17", []),
    ("E4", [], None, "07:00", ["changed"]),
    ("E4", ANI, None, "08:50", ["changed"]),
    ("E4", ANI, None, "09:20", ["changed", "missed Ani"]),
    (
        "E4",
        ANI_NOT_CHECKED_IN,
        None,
        "09:20",
        ["changed", "alert unverified Ani"],
    ),
    # Amber stays amber, but the bay is kept for Budi now.
    ("E5", ANI_LEFT_AT_10, "10:59", "11:00", ["changed"]),
    ("E5", ANI_PARKED, "11:09", "11:10", ["changed", "alert overstay Ani"]),
    # Only an alert is new: the sign itself did not change.
    ("E5", STRANGER, "08:54", "08:55", ["alert unverified Ani"]),
    (
        "E5",
        [*ANI, "08:00 staff reserved_empty until 12:00"],
        "09:09",
        "09:10",
        ["missed Ani"],
    ),
]


@pytest.mark.parametrize(("rule", "story", "first", "then", "expected"), WHAT_IS_NEW)
def test_what_is_new_since_the_last_look(
    rule: str, story: list[str], first: str | None, then: str, expected: list[str]
) -> None:
    looks = [f"{clock} look" for clock in (first, then) if clock]
    moments = tell([*story, *looks])[-len(looks) :]
    *earlier, after = [decide(moment.facts, moment.now) for moment in moments]

    new = effects(earlier[0] if earlier else None, after)

    assert [show_effect(effect) for effect in new] == expected


A_BUILDING_CHANGES_A_NUMBER = [
    # the number, its new value, story, looked at, expected
    ("check_in_window_before_min", 20, ANI, "08:39:59", "free"),
    ("check_in_window_before_min", 20, ANI, "08:40:00", "reserved_empty Ani"),
    ("check_in_grace_min", 5, ANI, "09:04:59", "reserved_empty Ani"),
    ("check_in_grace_min", 5, ANI, "09:05:00", "free; missed Ani"),
    ("overstay_grace_min", 3, ANI_PARKED, "11:02:59", "occupied_verified Ani"),
    (
        "overstay_grace_min",
        3,
        ANI_PARKED,
        "11:03:00",
        "occupied_verified Ani overstay; alert overstay Ani",
    ),
    ("warn_before_start_min", 10, STRANGER, "08:49:59", "occupied_unverified"),
    ("warn_before_start_min", 10, STRANGER, "08:50:00", UNVERIFIED),
    (
        "emptied_after_s",
        60,
        [*ANI_PARKED, "10:00:00 empty", "10:00:59 car"],
        "10:00:59",
        "occupied_verified Ani",
    ),
    (
        "emptied_after_s",
        60,
        [*ANI_PARKED, "10:00:00 empty", "10:01:00 car"],
        "10:01:00",
        "reserved_empty Ani",
    ),
    (
        "unknown_after_s",
        120,
        [*ANI_PARKED, "10:00 silent"],
        "10:01:59",
        "occupied_verified Ani",
    ),
    ("unknown_after_s", 120, [*ANI_PARKED, "10:00 silent"], "10:02:00", "unknown"),
]


@pytest.mark.parametrize(
    ("number", "value", "story", "at", "expected"), A_BUILDING_CHANGES_A_NUMBER
)
def test_r40_the_rule_follows_the_number(
    number: str, value: int, story: list[str], at: str, expected: str
) -> None:
    rules = replace(DEFAULT_RULES, **{number: value})
    moment = tell([*story, f"{at} look"], rules)[-1]

    assert show(decide(moment.facts, moment.now, rules)) == expected


@pytest.mark.parametrize(
    "story",
    [
        [*ANI_AND_BUDI_ANI_PARKED, "11:16 scan Budi"],
        # Both start at 09:00. Ani booked first, and it is her car.
        [
            *ANI,
            "08:50 car",
            "08:51 scan Ani",
            "08:55 checkout Ani",
            "08:56 book Dewi 09:00 11:00",
            "09:01 scan Dewi",
        ],
    ],
)
def test_the_order_of_the_bookings_does_not_matter(story: list[str]) -> None:
    moment = tell(story)[-1]
    other_order = replace(moment.facts, bookings=moment.facts.bookings[::-1])

    assert show(decide(other_order, moment.now)) == show(
        decide(moment.facts, moment.now)
    )
