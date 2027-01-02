"""Four rules that must hold for any story (SPEC m1-03, section 3.4, H1 to H4).

The computer makes up the stories from the words of the story language. The same number always gives
the same story. A story that breaks a rule is first made shorter, by leaving out lines as long as it
still breaks the rule. Other stories than the usual 500, by hand:

STORIES=500-5500 uv run python -m pytest tests/unit/test_any_story.py
"""

import os
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from functools import cache
from itertools import combinations, pairwise
from random import Random
from typing import get_args

import pytest

from app.domain.state_machine import AlertKind, Booking, Decision, State, decide
from tests.fixtures.stories import HOW_TO_WRITE, SIGNS, Moment, StoryError, show, tell

FIRST, _, LAST = os.environ.get("STORIES", "0-500").partition("-")
NUMBERS = range(int(FIRST), int(LAST))
# The last two tests are about the story maker itself, so they always use the usual stories.
USUAL = range(500)

# How often each word is tried. A line that makes no sense at that moment is left out.
WORDS = {
    "car": 10,
    "car ?": 1,
    "empty": 10,
    "empty ?": 1,
    "book": 8,
    "cancel": 1,
    "checkout": 2,
    "scan": 8,
    "tap": 3,
    "staff-checkin": 2,
    "scan-other": 3,
    "staff": 4,
    "staff-ends": 2,
    "silent": 5,
    "back": 8,
    "look": 3,
}
NAMES = ("Ani", "Budi", "Dewi")
GAP = timedelta(minutes=15)


# --- Making a story -----------------------------------------------------------------------------


@cache
def make_story(number: int) -> list[str]:
    chance = Random(number)
    story = [chance.choice(["07:00 empty", "07:00 car", "07:00 look"])]
    for _ in range(chance.randint(6, 24)):
        last = tell(story)[-1]
        now = next_time(last, chance)
        lines = [f"{now:%H:%M:%S} {words}" for words in make_event(last, now, chance)]
        if is_possible([*story, *lines], new_from=len(story)):
            story += lines
    return story


def next_time(last: Moment, chance: Random) -> datetime:
    """Half of the time at a limit or just before it, because that is where mistakes hide."""
    now = last.now
    limits = [now + timedelta(seconds=seconds) for seconds in (5, 29, 30, 60, 600)]
    for booking in last.facts.bookings:
        limits += [booking.starts_at + timedelta(minutes=m) for m in (-15, -5, 0, 10)]
        limits += [booking.ends_at + timedelta(minutes=m) for m in (0, 10)]
    limits += [limit - timedelta(seconds=30) for limit in limits]
    limits = [limit for limit in limits if now < limit <= now + timedelta(hours=1)]
    if chance.random() < 0.5:
        return chance.choice(limits)
    return now + timedelta(seconds=chance.randint(1, 1200))


def make_event(last: Moment, now: datetime, chance: Random) -> list[str]:
    """One thing that happens: one line, or "back" with the readings the sensor had saved."""
    word = chance.choices(list(WORDS), list(WORDS.values()))[0]
    name = chance.choice(NAMES)
    match word:
        case "book":
            quarter = now.replace(minute=now.minute // 15 * 15, second=0)
            start = quarter + chance.randint(0, 6) * timedelta(minutes=15)
            end = start + chance.randint(2, 8) * timedelta(minutes=15)
            return [f"book {name} {start:%H:%M} {end:%H:%M}"]
        case "scan" | "tap" | "staff-checkin" | "cancel" | "checkout":
            return [f"{word} {name}"]
        case "scan-other":
            return ["scan-other Cici"]
        case "staff":
            until = now + timedelta(minutes=chance.randint(1, 90))
            return [f"staff {chance.choice(list(SIGNS))} until {until:%H:%M:%S}"]
        case "back" if heard := last.facts.last_heard_at:
            seconds = range(1, int((now - heard).total_seconds()))
            saved = sorted(
                chance.sample(seconds, min(len(seconds), chance.randint(0, 3)))
            )
            times = [heard + timedelta(seconds=each) for each in saved]
            seen = chance.choice([("car", "empty"), ("empty", "car")])
            return [
                "back",
                *(f"late {seen[i % 2]} {t:%H:%M:%S}" for i, t in enumerate(times)),
            ]
        case _:
            return [word]


def is_possible(story: list[str], new_from: int = 1) -> bool:
    """The story language refuses nonsense. Bookings also keep their gap (FR-RES-02, FR-RES-11)."""
    try:
        moments = tell(story)
    except StoryError:
        return False
    new = pairwise(moments[new_from - 1 :])
    return all(booking_fits(before, after) for before, after in new)


def booking_fits(before: Moment, after: Moment) -> bool:
    old, new = before.facts.bookings, after.facts.bookings
    if len(old) == len(new):
        return True
    booked = next(b for b in new if b not in old)
    clash = [b.id for b in old if not b.over_at and overlaps(b, booked)]
    return not clash or set(clash) <= set(decide(before.facts, after.now).missed)


def overlaps(one: Booking, other: Booking) -> bool:
    return one.starts_at < other.ends_at + GAP and other.starts_at < one.ends_at + GAP


# --- Playing it ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class Look:
    moment: Moment
    decision: Decision
    staff_sign: bool


def play(story: list[str]) -> list[Look]:
    """Look after every line, as the service will do it: a missed booking is saved at once.

    Late readings that arrive together count together, so nobody looks between them.
    """
    moments = tell(story)
    together = [one.now == next_one.now for one, next_one in pairwise(moments)]
    looks: list[Look] = []
    saved: dict[str, datetime] = {}
    for moment, more_to_come in zip(moments, [*together, False], strict=True):
        if more_to_come:
            continue
        bookings = tuple(
            replace(booking, over_at=saved.get(booking.id, booking.over_at))
            for booking in moment.facts.bookings
        )
        decision = decide(replace(moment.facts, bookings=bookings), moment.now)
        for name in decision.missed:
            saved.setdefault(name, moment.now)
        staff_sign = any(
            sign.until > moment.now and not sign.ended_at
            for sign in moment.facts.overrides
        )
        looks.append(Look(moment, decision, staff_sign))
    return looks


# --- The four rules -----------------------------------------------------------------------------
# Each one says what is wrong, or nothing.


def h1_a_car_is_never_green(looks: list[Look]) -> str | None:
    for look in looks:
        readings = look.moment.facts.readings
        car = bool(readings) and readings[-1].occupied
        if car and not look.staff_sign and look.decision.state == "free":
            return f"after {look.moment.line!r} the sign is green over a car"
    return None


def h2_verified_needs_a_check_in(looks: list[Look]) -> str | None:
    for look in looks:
        checked_in = {
            check_in.booking_id
            for check_in in look.moment.facts.check_ins
            if check_in.for_this_bay
        }
        decision = look.decision
        verified = decision.state == "occupied_verified" and not look.staff_sign
        if verified and decision.booking_id not in checked_in:
            return f"after {look.moment.line!r} nobody checked in: {show(decision)}"
    return None


def h3_looking_once_gives_the_same_answer(looks: list[Look]) -> str | None:
    last = looks[-1]
    once = decide(last.moment.facts, last.moment.now)
    missed = {name for look in looks for name in look.decision.missed}
    same = replace(once, missed=()) == replace(last.decision, missed=())
    if same and missed == set(once.missed):
        return None
    return (
        f"every line: {show(last.decision)} (missed: {sorted(missed)}); "
        f"only at the end: {show(once)}"
    )


def h4_who_was_there_is_never_missed(looks: list[Look]) -> str | None:
    was_there: set[str] = set()
    for look in looks:
        now, decision = look.moment.now, look.decision
        wrong = was_there & set(decision.missed)
        if wrong:
            return f"after {look.moment.line!r} {wrong} is missed"
        if decision.state == "occupied_verified" and not look.staff_sign:
            was_there.add(decision.booking_id or "")
        _, word, *names = look.moment.line.split()
        for booking in look.moment.facts.bookings:
            opens_at = max(booking.starts_at - timedelta(minutes=15), booking.made_at)
            in_time = opens_at <= now < booking.ends_at and not booking.over_at
            scanned = word in ("scan", "staff-checkin") and booking.id in names
            if scanned and in_time and booking.id not in decision.missed:
                was_there.add(booking.id)
    return None


type Rule = Callable[[list[Look]], str | None]
RULES: dict[str, Rule] = {
    "H1": h1_a_car_is_never_green,
    "H2": h2_verified_needs_a_check_in,
    "H3": h3_looking_once_gives_the_same_answer,
    "H4": h4_who_was_there_is_never_missed,
}


# --- The tests ----------------------------------------------------------------------------------


@cache
def looks_of(number: int) -> list[Look]:
    return play(make_story(number))


def shorten(story: list[str], rule: Rule) -> list[str]:
    """Leave out lines, as long as the shorter story still breaks the rule.

    First one at a time, then two, because "silent" and "back" only make sense together.
    """
    lines = range(len(story))
    for left_out in [*combinations(lines, 1), *combinations(lines, 2)]:
        shorter = [line for i, line in enumerate(story) if i not in left_out]
        if shorter and is_possible(shorter) and rule(play(shorter)):
            return shorten(shorter, rule)
    return story


@pytest.mark.parametrize("name", RULES)
def test_it_holds_for_any_story(name: str) -> None:
    rule = RULES[name]
    for number in NUMBERS:
        if rule(looks_of(number)):
            story = shorten(make_story(number), rule)
            lines = " ".join(f'"{line}"' for line in story)
            pytest.fail(
                f"Story {number} breaks {name}: {rule(play(story))}\n"
                f"uv run python -m tools.bay_story {lines}"
            )


def test_the_stories_use_every_word_and_reach_every_sign() -> None:
    """Otherwise the four rules could hold only because nothing ever happens."""
    looks = [look for number in USUAL for look in looks_of(number)]
    decisions = [look.decision for look in looks]

    words = {line.split()[1] for number in USUAL for line in make_story(number)}
    assert words == set(HOW_TO_WRITE)
    assert {look.decision.state for look in looks if not look.staff_sign} == set(
        get_args(State)
    )
    alerts = {alert.kind for decision in decisions for alert in decision.alerts}
    assert alerts == set(get_args(AlertKind))
    assert any(decision.missed for decision in decisions)
    assert any(decision.overstay for decision in decisions)


def test_a_broken_rule_comes_back_as_a_short_story() -> None:
    def never_amber(looks: list[Look]) -> str | None:
        amber = any(look.decision.state == "reserved_empty" for look in looks)
        return "it was amber" if amber else None

    number = next(each for each in USUAL if never_amber(looks_of(each)))
    short = shorten(make_story(number), never_amber)

    assert never_amber(play(short))
    assert len(short) <= 3
