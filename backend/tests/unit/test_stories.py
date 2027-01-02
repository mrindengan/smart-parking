"""The story language (SPEC m1-03, section 4.4): every word is understood, a bad line is refused."""

from datetime import UTC, datetime

import pytest

from app.domain.state_machine import Booking, CheckIn, Override, Reading, Silence
from tests.fixtures.stories import StoryError, tell


def at(hour: int, minute: int, second: int = 0) -> datetime:
    return datetime(2026, 1, 5, hour, minute, second, tzinfo=UTC)


def test_sensor_words() -> None:
    facts = tell(["07:00 empty", "08:00:30 car", "09:00 car ?"])[-1].facts

    assert facts.readings == (
        Reading(at(7, 0), at(7, 0), occupied=False, time_known=True),
        Reading(at(8, 0, 30), at(8, 0, 30), occupied=True, time_known=True),
        Reading(at(9, 0), at(9, 0), occupied=True, time_known=False),
    )


def test_an_empty_bay_of_which_nobody_knows_since_when() -> None:
    facts = tell(["10:07 empty ?"])[-1].facts

    assert facts.readings == (
        Reading(at(10, 7), at(10, 7), occupied=False, time_known=False),
    )


def test_booking_words() -> None:
    story = [
        "08:00 book Ani 09:00 11:00",
        "08:01 book Budi 11:15 12:15",
        "08:02 cancel Ani",
        "11:30 checkout Budi",
    ]

    assert tell(story)[-1].facts.bookings == (
        Booking("Ani", at(9, 0), at(11, 0), made_at=at(8, 0), over_at=at(8, 2)),
        Booking("Budi", at(11, 15), at(12, 15), made_at=at(8, 1), over_at=at(11, 30)),
    )


def test_bookings_are_in_the_order_of_their_start() -> None:
    story = ["08:00 book Budi 11:15 12:15", "08:01 book Ani 09:00 11:00"]

    assert [booking.id for booking in tell(story)[-1].facts.bookings] == ["Ani", "Budi"]


def test_check_in_words() -> None:
    story = [
        "08:00 book Ani 09:00 11:00",
        "09:00 scan Ani",
        "09:01 tap Ani",
        "09:02 staff-checkin Ani",
        "09:03 scan-other Cici",
    ]

    assert tell(story)[-1].facts.check_ins == (
        CheckIn("Ani", for_this_bay=True, at=at(9, 0), method="qr"),
        CheckIn("Ani", for_this_bay=True, at=at(9, 1), method="app"),
        CheckIn("Ani", for_this_bay=True, at=at(9, 2), method="staff"),
        CheckIn("Cici", for_this_bay=False, at=at(9, 3), method="qr"),
    )


def test_staff_words() -> None:
    story = [
        "09:00 staff free until 12:00",
        "10:00 staff unknown until 11:00",
        "10:30 staff-ends",
    ]

    assert tell(story)[-1].facts.overrides == (
        Override("free", at(9, 0), until=at(12, 0), ended_at=None),
        Override("unknown", at(10, 0), until=at(11, 0), ended_at=at(10, 30)),
    )


def test_silence_words() -> None:
    moments = tell(["10:00 silent", "10:05 look", "10:20 back", "10:21 look"])

    assert [moment.facts.last_heard_at for moment in moments] == [
        at(10, 0),
        at(10, 0),
        at(10, 20),
        at(10, 21),
    ]
    assert moments[-1].facts.silences == (Silence(start=at(10, 1), end=at(10, 20)),)


def test_a_short_silence_is_no_silence() -> None:
    assert tell(["10:00 silent", "10:00:59 back"])[-1].facts.silences == ()
    assert tell(["10:00 silent", "10:01:00 back"])[-1].facts.silences != ()


def test_late_readings_are_put_where_they_were_measured() -> None:
    story = [
        "09:00 car",
        "10:00 silent",
        "10:20 back",
        "10:20 late car 10:15",
        "10:20 late empty 10:05",
    ]

    assert tell(story)[-1].facts.readings == (
        Reading(at(9, 0), at(9, 0), occupied=True, time_known=True),
        Reading(at(10, 5), at(10, 20), occupied=False, time_known=True),
        Reading(at(10, 15), at(10, 20), occupied=True, time_known=True),
    )


BOOKED = "08:00 book Ani 09:00 11:00"

BAD_LINES = [
    # story (the last line is the bad one), a part of the sentence
    (["07:00 cr"], 'I do not know the word "cr"'),
    (["07:00"], "write a time and a word"),
    ([""], "write a time and a word"),
    (["7 empty"], '"7" is not a time'),
    (["25:00 empty"], '"25:00" is not a time'),
    (["07:00 book Ani 09:00"], "write it as: book NAME FROM TO"),
    (["07:00 look now"], "write it as: look"),
    (["07:00 empty", "06:59 car"], "the time goes back"),
    (["07:00 book Ani 11:00 09:00"], "the end must be after the start"),
    ([BOOKED, "08:01 book Ani 12:00 13:00"], "Ani has a booking already"),
    ([BOOKED, "09:00 scan Budi"], "Budi has no booking of this bay"),
    (["09:00 cancel Budi"], "Budi has no booking of this bay"),
    ([BOOKED, "08:01 cancel Ani", "08:02 checkout Ani"], "is over already"),
    (["09:00 staff gren until 10:00"], '"gren" is not a sign'),
    (["09:00 staff free until 08:00"], "the end must be after the start"),
    (["09:00 staff-ends"], "there is no staff sign"),
    (
        ["09:00 staff free until 10:00", "10:00 staff-ends"],
        "there is no staff sign",
    ),
    (["09:00 back"], "the sensor is not silent"),
    (["09:00 silent", "09:01 silent"], "the sensor is silent already"),
    (["09:00 silent", "09:01 car"], 'write "back" first'),
    (["09:00 silent", "09:01 late car 09:00"], 'write "back" first'),
    (["09:00 late car 09:01"], "a saved reading cannot come from the future"),
]


@pytest.mark.parametrize(("story", "sentence"), BAD_LINES)
def test_a_bad_line_is_refused_and_named(story: list[str], sentence: str) -> None:
    with pytest.raises(StoryError) as error:
        tell(story)

    message = str(error.value)
    assert message.startswith(f'Line {len(story)}, "{story[-1]}": ')
    assert sentence in message
    assert "\n" not in message
