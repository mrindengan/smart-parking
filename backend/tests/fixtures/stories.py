"""The story language: lines such as "09:02 car" become the facts `decide` needs (SPEC m1-03, 4.4).

Used by the rule tests, the random stories and tools/bay_story.py, so all three speak the same words.
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from typing import get_args

from app.domain.rules import DEFAULT_RULES, Rules
from app.domain.state_machine import (
    Alert,
    Booking,
    Changed,
    CheckIn,
    Decision,
    Effect,
    Facts,
    Method,
    Missed,
    Override,
    Reading,
    Silence,
    State,
)

HOW_TO_WRITE = {
    "car": "car",
    "empty": "empty",
    "book": "book NAME FROM TO",
    "cancel": "cancel NAME",
    "checkout": "checkout NAME",
    "scan": "scan NAME",
    "tap": "tap NAME",
    "staff-checkin": "staff-checkin NAME",
    "scan-other": "scan-other NAME",
    "staff": "staff STATE until TIME",
    "staff-ends": "staff-ends",
    "silent": "silent",
    "back": "back",
    "late": "late car TIME (or: late empty TIME)",
    "look": "look",
}
SENSOR_WORDS = ("car", "empty", "late")
METHODS: dict[str, Method] = {"scan": "qr", "tap": "app", "staff-checkin": "staff"}
SIGNS: dict[str, State] = {state: state for state in get_args(State)}


class StoryError(ValueError):
    """A line that cannot be understood. The text names the line."""


@dataclass(frozen=True)
class Moment:
    """Everything known right after one line of a story."""

    line: str
    now: datetime
    facts: Facts


def tell(lines: Iterable[str], rules: Rules = DEFAULT_RULES) -> list[Moment]:
    """One moment per line. Raises StoryError at the first line that cannot be understood."""
    moments: list[Moment] = []
    facts = Facts()
    now: datetime | None = None
    silent = False
    for number, line in enumerate(lines, start=1):
        try:
            clock, *words = line.split() or [""]
            if not words:
                raise StoryError('write a time and a word, for example "09:02 car".')
            earlier, now = now, _time(clock)
            if earlier and now < earlier:
                raise StoryError("the time goes back.")
            if silent and words[0] in SENSOR_WORDS:
                raise StoryError(
                    'the sensor is silent and cannot report; write "back" first.'
                )
            facts, silent = _after(facts, silent, now, words, rules)
        except StoryError as problem:
            raise StoryError(f'Line {number}, "{line}": {problem}') from None
        if not silent:
            facts = replace(facts, last_heard_at=now)
        moments.append(Moment(line, now, facts))
    return moments


def show(decision: Decision) -> str:
    """The decision as one line of text, for example "free; missed Ani"."""
    sign = " ".join(filter(None, [decision.state, decision.booking_id]))
    if decision.overstay:
        sign += " overstay"
    alerts = sorted(show_effect(alert) for alert in decision.alerts)
    missed = [show_effect(Missed(name)) for name in decision.missed]
    return "; ".join([sign, *alerts, *missed])


def show_effect(effect: Effect) -> str:
    """One effect as text, for example "alert unverified Ani"."""
    match effect:
        case Changed():
            return "changed"
        case Missed(name):
            return f"missed {name}"
        case Alert(kind, name):
            return f"alert {kind} {name}"


def _after(
    facts: Facts, silent: bool, now: datetime, words: list[str], rules: Rules
) -> tuple[Facts, bool]:
    """The facts after one line, and whether the sensor is silent then."""
    match words:
        case ["look"]:
            pass
        case ["car" | "empty" as seen]:
            facts = _with_reading(facts, Reading(now, now, seen == "car", True))
        case ["car" | "empty" as seen, "?"]:
            facts = _with_reading(facts, Reading(now, now, seen == "car", False))
        case ["late", "car" | "empty" as seen, clock]:
            measured = _time(clock)
            if measured > now:
                raise StoryError("a saved reading cannot come from the future.")
            facts = _with_reading(facts, Reading(measured, now, seen == "car", True))
        case ["silent"]:
            if silent:
                raise StoryError("the sensor is silent already.")
            facts, silent = replace(facts, last_heard_at=now), True
        case ["back"]:
            if not silent or facts.last_heard_at is None:
                raise StoryError("the sensor is not silent.")
            start = facts.last_heard_at + timedelta(seconds=rules.unknown_after_s)
            if start <= now:
                facts = replace(facts, silences=(*facts.silences, Silence(start, now)))
            silent = False
        case ["book", name, start, end]:
            facts = _with_booking(facts, now, name, _time(start), _time(end))
        case ["cancel" | "checkout", name]:
            facts = _without_booking(facts, now, name)
        case ["scan" | "tap" | "staff-checkin" as how, name]:
            _booking_of(facts, name)
            check_in = CheckIn(name, for_this_bay=True, at=now, method=METHODS[how])
            facts = replace(facts, check_ins=(*facts.check_ins, check_in))
        case ["scan-other", name]:
            check_in = CheckIn(name, for_this_bay=False, at=now, method="qr")
            facts = replace(facts, check_ins=(*facts.check_ins, check_in))
        case ["staff", state, "until", clock]:
            facts = _with_override(facts, now, state, _time(clock))
        case ["staff-ends"]:
            facts = _without_override(facts, now)
        case [word, *_] if word in HOW_TO_WRITE:
            raise StoryError(f"write it as: {HOW_TO_WRITE[word]}")
        case _:
            known = ", ".join(HOW_TO_WRITE)
            raise StoryError(f'I do not know the word "{words[0]}". I know: {known}.')
    return facts, silent


def _time(text: str) -> datetime:
    """All stories happen on the same day."""
    if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d(:[0-5]\d)?", text):
        raise StoryError(f'"{text}" is not a time; write 09:00 or 09:00:30.')
    return datetime.fromisoformat(f"2026-01-05T{text}+00:00")


def _with_reading(facts: Facts, reading: Reading) -> Facts:
    readings = sorted((*facts.readings, reading), key=lambda each: each.at)
    return replace(facts, readings=tuple(readings))


def _booking_of(facts: Facts, name: str) -> Booking:
    for booking in facts.bookings:
        if booking.id == name:
            return booking
    raise StoryError(
        f'{name} has no booking of this bay; for another bay write "scan-other {name}".'
    )


def _with_booking(
    facts: Facts, now: datetime, name: str, start: datetime, end: datetime
) -> Facts:
    if any(booking.id == name for booking in facts.bookings):
        raise StoryError(f'{name} has a booking already; use a new name, "{name}2".')
    if end <= start:
        raise StoryError("the end must be after the start.")
    booking = Booking(name, start, end, made_at=now, over_at=None)
    bookings = sorted(
        (*facts.bookings, booking), key=lambda each: (each.starts_at, each.made_at)
    )
    return replace(facts, bookings=tuple(bookings))


def _without_booking(facts: Facts, now: datetime, name: str) -> Facts:
    booking = _booking_of(facts, name)
    if booking.over_at is not None:
        raise StoryError(f"the booking of {name} is over already.")
    over = replace(booking, over_at=now)
    bookings = tuple(over if each is booking else each for each in facts.bookings)
    return replace(facts, bookings=bookings)


def _with_override(facts: Facts, now: datetime, state: str, until: datetime) -> Facts:
    if state not in SIGNS:
        raise StoryError(f'"{state}" is not a sign; choose: {", ".join(SIGNS)}.')
    if until <= now:
        raise StoryError("the end must be after the start.")
    override = Override(SIGNS[state], set_at=now, until=until, ended_at=None)
    return replace(facts, overrides=(*facts.overrides, override))


def _without_override(facts: Facts, now: datetime) -> Facts:
    *before, last = facts.overrides or (None,)
    if last is None or last.ended_at is not None or last.until <= now:
        raise StoryError("there is no staff sign to end.")
    return replace(facts, overrides=(*before, replace(last, ended_at=now)))
