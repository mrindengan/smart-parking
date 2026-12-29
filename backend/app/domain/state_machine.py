"""The bay rules: what the sign above a bay shows, and whom to tell (SPEC m1-03).

Pattern file: facts and `now` go in, a decision comes out. Nothing is remembered between two calls
and nothing is performed here, so the same facts and time always give the same answer.
"""

import operator
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from typing import Literal

from app.domain.rules import DEFAULT_RULES, Rules

State = Literal[
    "free",
    "reserved_empty",
    "occupied_verified",
    "occupied_unverified",
    "wrong_bay",
    "unknown",
]
Source = Literal["sensor", "manual", "reservation"]
Method = Literal["qr", "app", "staff"]
AlertKind = Literal[
    "unverified", "wrong_bay", "overstay", "check_sensor", "booked_bay_closed"
]


# --- What we know -------------------------------------------------------------------------------


@dataclass(frozen=True)
class Reading:
    """The sensor said "car" or "empty"."""

    at: datetime  # the sensor's clock
    received_at: datetime  # our server's clock
    occupied: bool
    time_known: bool  # False after a restart, while the sensor has no clock yet


@dataclass(frozen=True)
class Booking:
    id: str
    starts_at: datetime
    ends_at: datetime
    made_at: datetime
    over_at: datetime | None  # checked out, cancelled, or already saved as missed


@dataclass(frozen=True)
class CheckIn:
    booking_id: str
    for_this_bay: bool  # False: the driver booked another bay
    at: datetime
    method: Method


@dataclass(frozen=True)
class Override:
    """A sign that staff set by hand."""

    state: State
    set_at: datetime
    until: datetime
    ended_at: datetime | None  # staff ended it early


@dataclass(frozen=True)
class Silence:
    """A time without heartbeats that is over. A silence that still lasts shows in last_heard_at."""

    start: datetime
    end: datetime


@dataclass(frozen=True)
class Facts:
    """Everything known about one bay. Each list is in time order."""

    readings: tuple[Reading, ...] = ()
    bookings: tuple[Booking, ...] = ()
    check_ins: tuple[CheckIn, ...] = ()
    overrides: tuple[Override, ...] = ()
    silences: tuple[Silence, ...] = ()
    last_heard_at: datetime | None = None


# --- What we answer -----------------------------------------------------------------------------


@dataclass(frozen=True)
class Alert:
    kind: AlertKind
    booking_id: str


@dataclass(frozen=True)
class Decision:
    state: State
    occupied: bool | None = None  # the last reading; None before the first one
    booking_id: str | None = None  # whose bay or car it is
    overstay: bool = False
    source: Source | None = None
    alerts: frozenset[Alert] = frozenset()
    missed: tuple[str, ...] = ()  # the bookings that ran out, up to now


def decide(facts: Facts, now: datetime, rules: Rules = DEFAULT_RULES) -> Decision:
    """The sign at `now`, worked out from the start each time.

    It walks through every moment when something happened or ran out, so a booking that ran out
    while nobody looked is still found. At each moment it looks twice: first with what was known
    just before (what runs out now goes first), then with what happened at that moment.
    """
    found = _Found()
    for moment in _moments(facts, now, rules):
        for passed in (operator.lt, operator.le):
            known = _facts_at(facts, moment, passed, found, rules)
            found = _look(known, moment, found, rules)
    return found.decision


# --- The walk -----------------------------------------------------------------------------------


@dataclass(frozen=True)
class _Found:
    """What the walk has found so far."""

    decision: Decision = Decision("unknown")
    ran_out: Mapping[str, datetime] = field(default_factory=dict)  # missed bookings
    parked: frozenset[str] = frozenset()  # bookings that were occupied_verified once


def _moments(facts: Facts, now: datetime, rules: Rules) -> list[datetime]:
    """Every moment up to `now` at which the answer can change."""
    grace = timedelta(minutes=rules.check_in_grace_min)
    overstay = timedelta(minutes=rules.overstay_grace_min)
    moments = {now}
    for reading in facts.readings:
        emptied = timedelta(seconds=rules.emptied_after_s)
        moments |= {reading.received_at, reading.at + grace, reading.at + emptied}
    for booking in facts.bookings:
        moments |= {_opens_at(booking, rules), booking.ends_at}
        moments |= {booking.starts_at + grace, booking.made_at + grace}
        moments |= {booking.ends_at + overstay, booking.over_at or now}
    moments |= {check_in.at for check_in in facts.check_ins}
    for silence in facts.silences:
        moments |= {silence.start, silence.end}
    if facts.last_heard_at:
        moments.add(_unknown_from(facts.last_heard_at, rules))
    return sorted(moment for moment in moments if moment <= now)


def _facts_at(
    facts: Facts,
    moment: datetime,
    passed: Callable[[datetime, datetime], bool],
    found: _Found,
    rules: Rules,
) -> Facts:
    """The facts as they were at that moment: nothing that came later."""
    bookings: list[Booking] = []
    for booking in facts.bookings:
        over_at = found.ran_out.get(booking.id, booking.over_at)
        if over_at and not passed(over_at, moment):
            over_at = None
        if passed(booking.made_at, moment):
            bookings.append(replace(booking, over_at=over_at))
    last_heard_at = facts.last_heard_at and min(facts.last_heard_at, moment)
    for silence in facts.silences:
        if silence.start <= moment and not passed(silence.end, moment):
            last_heard_at = silence.start - timedelta(seconds=rules.unknown_after_s)
    return Facts(
        readings=tuple(r for r in facts.readings if passed(r.received_at, moment)),
        bookings=tuple(bookings),
        check_ins=tuple(c for c in facts.check_ins if passed(c.at, moment)),
        silences=tuple(s for s in facts.silences if passed(s.end, moment)),
        last_heard_at=last_heard_at,
    )


def _look(facts: Facts, at: datetime, found: _Found, rules: Rules) -> _Found:
    """One look at the bay. The order of the questions is SPEC section 4.2, item 15."""
    if not facts.readings:
        return found
    reading = facts.readings[-1]
    if _is_silent(facts, at, rules):
        unknown = replace(
            found.decision,
            state="unknown",
            occupied=reading.occupied,
            booking_id=None,
            source="sensor",
        )
        return replace(found, decision=unknown)
    if reading.occupied:
        return _look_at_car(facts, at, found, rules)
    return _look_at_empty_bay(facts, at, found, rules)


def _look_at_car(facts: Facts, at: datetime, found: _Found, rules: Rules) -> _Found:
    car_since = _since(facts.readings)
    booking = _open_booking(facts, at, rules)
    owner = _checked_in(facts, rules)
    elsewhere = [c for c in facts.check_ins if not c.for_this_bay and c.at >= car_since]
    came_in_window = booking is not None and car_since >= _opens_at(booking, rules)
    parked = found.parked

    if owner:
        late = at >= owner.ends_at + timedelta(minutes=rules.overstay_grace_min)
        alerts = {Alert("overstay", owner.id)} if late else set[Alert]()
        decision = Decision("occupied_verified", True, owner.id, late, "sensor")
        parked |= {owner.id}
    elif booking and came_in_window and at < _runs_out_at(booking, car_since, rules):
        alerts = set[Alert]()
        decision = Decision("reserved_empty", True, booking.id, source="reservation")
    elif elsewhere:
        driver = elsewhere[-1].booking_id
        alerts = {Alert("wrong_bay", driver)}
        decision = Decision("wrong_bay", True, driver, source="sensor")
    else:
        alerts = {Alert("unverified", booking.id)} if booking and came_in_window else ()
        decision = Decision("occupied_unverified", True, source="sensor")

    decision = replace(decision, alerts=frozenset(alerts), missed=found.decision.missed)
    return replace(found, decision=decision, parked=parked)


def _look_at_empty_bay(
    facts: Facts, at: datetime, found: _Found, rules: Rules
) -> _Found:
    empty_since = _since(facts.readings)
    booking = _open_booking(facts, at, rules)
    ran_out = found.ran_out

    decision = Decision("free", False, source="sensor")
    if booking:
        stays = booking.id in found.parked
        if stays or at < _runs_out_at(booking, empty_since, rules):
            decision = Decision(
                "reserved_empty", False, booking.id, source="reservation"
            )
        else:
            ran_out = {**ran_out, booking.id: at}

    # A car that is gone for a moment does not end its alert: it may be a blink.
    emptied = at >= empty_since + timedelta(seconds=rules.emptied_after_s)
    alerts = frozenset[Alert]() if emptied else found.decision.alerts
    decision = replace(decision, alerts=alerts, missed=tuple(ran_out))
    return replace(found, decision=decision, ran_out=ran_out)


# --- Small questions ----------------------------------------------------------------------------


def _unknown_from(last_heard_at: datetime, rules: Rules) -> datetime:
    return last_heard_at + timedelta(seconds=rules.unknown_after_s)


def _is_silent(facts: Facts, at: datetime, rules: Rules) -> bool:
    if not facts.last_heard_at or at >= _unknown_from(facts.last_heard_at, rules):
        return True
    # Heard again, but the sensor has not said yet what it sees.
    return any(
        all(reading.received_at < silence.end for reading in facts.readings)
        for silence in facts.silences
    )


def _since(readings: tuple[Reading, ...]) -> datetime:
    """Since when the sensor says what it says now. A repeated "car" is not a new car."""
    since = readings[-1].at
    for reading in reversed(readings):
        if reading.occupied != readings[-1].occupied:
            break
        since = reading.at
    return since


def _opens_at(booking: Booking, rules: Rules) -> datetime:
    """The start of the check-in window."""
    early = timedelta(minutes=rules.check_in_window_before_min)
    return max(booking.starts_at - early, booking.made_at)


def _runs_out_at(booking: Booking, bay_since: datetime, rules: Rules) -> datetime:
    """The end of the driver's 10 minutes to check in."""
    start = max(booking.starts_at, booking.made_at, bay_since)
    return start + timedelta(minutes=rules.check_in_grace_min)


def _open_booking(facts: Facts, at: datetime, rules: Rules) -> Booking | None:
    """The booking whose time it is now, from its check-in window until it is over."""
    for booking in reversed(facts.bookings):
        if not booking.over_at and _opens_at(booking, rules) <= at < booking.ends_at:
            return booking
    return None


def _checked_in(facts: Facts, rules: Rules) -> Booking | None:
    """The booking whose driver checked in at this bay, while that booking was alive."""
    bookings = {booking.id: booking for booking in facts.bookings}
    for check_in in reversed(facts.check_ins):
        if not check_in.for_this_bay:
            continue
        booking = bookings[check_in.booking_id]
        opens_at = _opens_at(booking, rules)
        if not booking.over_at and opens_at <= check_in.at < booking.ends_at:
            return booking
    return None
