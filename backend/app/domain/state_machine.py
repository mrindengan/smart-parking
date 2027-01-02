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
    time_known: bool  # False right after a restart: the sensor cannot know since when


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
    """Everything known about one bay.

    Each list is in time order: readings by `at`, the others by the moment they were made or
    began. Only bookings may come in any order. The booking of every check-in at this bay must be
    in the list.
    """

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


@dataclass(frozen=True)
class Changed:
    """Something about the sign changed: everybody who shows it must hear the new decision."""


@dataclass(frozen=True)
class Missed:
    booking_id: str


type Effect = Changed | Missed | Alert


def decide(facts: Facts, now: datetime, rules: Rules = DEFAULT_RULES) -> Decision:
    """The sign at `now`, worked out from the start each time.

    It walks through every moment when something happened or ran out, so a booking that ran out
    while nobody looked is still found. At each moment it looks twice: first with what was known
    just before (what runs out now goes first), then with what happened at that moment.
    """
    by_start = sorted(facts.bookings, key=lambda each: (each.starts_at, each.made_at))
    facts = replace(facts, bookings=tuple(by_start))
    found = _Found()
    for moment in _moments(facts, now, rules):
        for passed in (operator.lt, operator.le):
            known = _facts_at(facts, moment, passed, found, rules)
            found = _look(known, moment, found, rules)
    known = _facts_at(facts, now, operator.le, found, rules)
    return _with_staff_sign(found, known, now)


def effects(before: Decision | None, after: Decision) -> tuple[Effect, ...]:
    """What is new since the last look, so that everybody hears it once. No last look: all is new."""
    old = before or Decision("unknown")
    sign_before = replace(old, alerts=frozenset(), missed=())
    sign_after = replace(after, alerts=frozenset(), missed=())
    alerts = sorted(
        after.alerts - old.alerts, key=lambda each: (each.kind, each.booking_id)
    )
    return (
        *([Changed()] if before is None or sign_before != sign_after else []),
        *(Missed(name) for name in after.missed if name not in old.missed),
        *alerts,
    )


# --- The walk -----------------------------------------------------------------------------------


@dataclass(frozen=True)
class _Found:
    """What the walk has found so far."""

    decision: Decision = Decision("unknown")
    ran_out: Mapping[str, datetime] = field(default_factory=dict)  # missed bookings
    parked: frozenset[str] = frozenset()  # bookings that were occupied_verified once
    # The booking whose car is there now, as far as we know: also in a blink or a silence.
    parked_now: str | None = None
    # The last look at which we knew whose car it was.
    verified_at: datetime | None = None


def _moments(facts: Facts, now: datetime, rules: Rules) -> list[datetime]:
    """Every moment up to `now` at which the answer can change."""
    grace = timedelta(minutes=rules.check_in_grace_min)
    overstay = timedelta(minutes=rules.overstay_grace_min)
    warn = timedelta(minutes=rules.warn_before_start_min)
    emptied = timedelta(seconds=rules.emptied_after_s)
    moments = {now}
    for reading in facts.readings:
        moments |= {reading.received_at, reading.at + grace, reading.at + emptied}
    for booking in facts.bookings:
        moments |= {_opens_at(booking, rules), booking.ends_at}
        moments |= {booking.starts_at + grace, booking.made_at + grace}
        moments |= {booking.ends_at + overstay, booking.over_at or now}
        moments.add(booking.starts_at - warn)
    for check_in in facts.check_ins:
        moments |= {check_in.at, check_in.at + grace}
    for sign in facts.overrides:
        for time in (sign.set_at, sign.until, sign.ended_at or now):
            moments |= {time, time + grace, time + emptied}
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
        overrides=tuple(s for s in facts.overrides if passed(s.set_at, moment)),
        silences=tuple(s for s in facts.silences if passed(s.end, moment)),
        last_heard_at=last_heard_at,
    )


def _look(facts: Facts, at: datetime, found: _Found, rules: Rules) -> _Found:
    """One look at the bay. The order of the questions is SPEC section 4.2, item 15."""
    if not facts.readings:
        return found
    if _is_silent(facts, at, rules):
        unknown = replace(
            found.decision, state="unknown", booking_id=None, source="sensor"
        )
        found = replace(found, decision=unknown)
    else:
        seen = replace(facts, readings=_as_staff_saw_it(facts, at))
        look = _look_at_car if seen.readings[-1].occupied else _look_at_empty_bay
        found = look(seen, at, found, rules)
    occupied = facts.readings[-1].occupied
    return replace(found, decision=replace(found.decision, occupied=occupied))


def _look_at_car(facts: Facts, at: datetime, found: _Found, rules: Rules) -> _Found:
    car = _car(facts, rules)
    booking = _open_booking(facts, at, rules)
    owner = _checked_in(facts, car, rules)
    elsewhere = [
        check_in
        for check_in in facts.check_ins
        if not check_in.for_this_bay
        and check_in.at >= car.since
        and (not found.verified_at or check_in.at > found.verified_at)
    ]
    came_in_window = booking is not None and car.earliest >= _opens_at(booking, rules)
    found = replace(found, parked_now=owner.id if owner else None)

    if owner:
        late = at >= owner.ends_at + timedelta(minutes=rules.overstay_grace_min)
        alerts = {Alert("overstay", owner.id)} if late else set[Alert]()
        decision = Decision(
            "occupied_verified", booking_id=owner.id, overstay=late, source="sensor"
        )
        found = replace(found, parked=found.parked | {owner.id}, verified_at=at)
    elif (
        booking
        and came_in_window
        and at < _runs_out_at(booking, car.since, facts, rules)
    ):
        alerts = set[Alert]()
        decision = Decision(
            "reserved_empty", booking_id=booking.id, source="reservation"
        )
    elif elsewhere:
        driver = elsewhere[-1].booking_id
        alerts = {Alert("wrong_bay", driver)}
        decision = Decision("wrong_bay", booking_id=driver, source="sensor")
    else:
        alerts = _seen_too_late(facts, car, at, rules)
        if booking and at >= _warns_at(booking, car, facts, rules):
            alerts |= {Alert("unverified", booking.id)}
        decision = Decision("occupied_unverified", source="sensor")

    decision = replace(decision, alerts=frozenset(alerts), missed=found.decision.missed)
    return replace(found, decision=decision)


def _seen_too_late(facts: Facts, car: _Car, at: datetime, rules: Rules) -> set[Alert]:
    """Is this the car of somebody who scanned here and was not seen before the booking ended?

    We cannot know, so staff look, at the moment they would have heard "overstay" (R44).
    """
    before = tuple(reading for reading in facts.readings if reading.at < car.since)
    grace = timedelta(minutes=rules.overstay_grace_min)
    return {
        Alert("check_sensor", booking.id)
        for booking in facts.bookings
        for scan in _scans_at_the_bay(booking, facts, rules)
        if at >= booking.ends_at + grace and not _car_seen_since(scan.at, before)
    }


def _look_at_empty_bay(
    facts: Facts, at: datetime, found: _Found, rules: Rules
) -> _Found:
    empty_since = _empty_since(facts.readings)
    booking = _open_booking(facts, at, rules)
    ran_out = found.ran_out

    decision = Decision("free", source="sensor")
    alerts = frozenset[Alert]()
    if booking:
        scans = _scans_at_the_bay(booking, facts, rules)
        stays = scans or booking.id in found.parked
        if stays or at < _runs_out_at(booking, empty_since, facts, rules):
            decision = Decision(
                "reserved_empty", booking_id=booking.id, source="reservation"
            )
        else:
            ran_out = {**ran_out, booking.id: at}
        for scan in scans:
            since = max(empty_since, scan.at)
            waited = at >= _runs_out_at(booking, since, facts, rules)
            if waited and not _car_seen_since(scan.at, facts.readings):
                alerts = frozenset({Alert("check_sensor", booking.id)})

    # A car that is gone for a moment does not end its alert: it may be a blink.
    parked_now = None
    if at < empty_since + timedelta(seconds=rules.emptied_after_s):
        alerts, parked_now = found.decision.alerts, found.parked_now
    decision = replace(decision, alerts=alerts, missed=tuple(ran_out))
    return replace(found, decision=decision, ran_out=ran_out, parked_now=parked_now)


# --- Signs set by staff -------------------------------------------------------------------------


def _with_staff_sign(found: _Found, facts: Facts, at: datetime) -> Decision:
    """What staff set goes over what we worked out, except that "free" only means "no car here"."""
    decision = found.decision
    if not facts.overrides or at >= _sign_ends_at(facts.overrides[-1], facts):
        return decision
    sign = facts.overrides[-1]
    if sign.state == "free":
        by_staff = decision.state == "free"
        return replace(decision, source="manual") if by_staff else decision
    closed = {
        Alert("booked_bay_closed", booking.id)
        for booking in facts.bookings
        if _closes_the_bay(sign)
        and booking.starts_at < sign.until
        and at < booking.ends_at
        and not booking.over_at
        and booking.id != found.parked_now
    }
    return replace(
        decision,
        state=sign.state,
        booking_id=None,
        overstay=False,
        source="manual",
        alerts=decision.alerts | closed,
    )


def _closes_the_bay(sign: Override) -> bool:
    return sign.state not in ("free", "reserved_empty")


def _sign_ends_at(sign: Override, facts: Facts) -> datetime:
    """The end of a staff sign, as far as it is known (SPEC section 4.2, items 11 and 12)."""
    newer = facts.overrides[facts.overrides.index(sign) + 1 :]
    ends = [sign.until, sign.ended_at or sign.until, *(each.set_at for each in newer)]
    if sign.state == "free":
        # Also the scan of a driver who booked another bay: she stands here, so a car may be here.
        ends += [c.at for c in facts.check_ins if c.method != "app"]
        was_there = False
        for reading in facts.readings:
            # After a restart the sensor has looked again, so its "car" is news (R45).
            if reading.occupied and not (was_there and reading.time_known):
                ends.append(reading.at)
            was_there = reading.occupied
    return min(end for end in ends if end >= sign.set_at)


def _as_staff_saw_it(facts: Facts, at: datetime) -> tuple[Reading, ...]:
    """The readings, corrected by staff: from the moment they say "free", no car is here."""
    readings = facts.readings
    for sign in facts.overrides:
        if sign.state != "free":
            continue
        end = _sign_ends_at(sign, facts)
        before = [reading for reading in readings if reading.at < sign.set_at]
        after = [reading for reading in readings if reading.at >= end]
        no_car = Reading(sign.set_at, sign.set_at, occupied=False, time_known=True)
        # When the sign is over, we believe the sensor again.
        car = Reading(end, end, occupied=True, time_known=True)
        believed = end <= at and _car_there_at(end, facts.readings)
        readings = (*before, no_car, *([car] if believed else []), *after)
    return readings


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


def _empty_since(readings: tuple[Reading, ...]) -> datetime:
    since = readings[-1].at
    for reading in reversed(readings):
        if reading.occupied:
            break
        since = reading.at
    return since


def _car_there_at(at: datetime, readings: tuple[Reading, ...]) -> bool:
    seen = [reading.occupied for reading in readings if reading.at <= at]
    return bool(seen) and seen[-1]


def _car_seen_since(at: datetime, readings: tuple[Reading, ...]) -> bool:
    later = any(reading.occupied for reading in readings if reading.at > at)
    return later or _car_there_at(at, readings)


@dataclass(frozen=True)
class _Car:
    """The car that is there now. After a blink of the sensor it is still the same car.

    After a gap of unknown length ("car ?", "empty ?") in which the bay was not seen empty for long
    enough, it may be a new car or still the old one. Then `since` is the new time and `earliest`
    the old one.
    """

    since: datetime  # its driver's 10 minutes run from here
    earliest: datetime  # it is certainly not here for longer than this
    emptied_at: datetime | None  # when the bay became empty before `earliest`
    left_at: datetime | None  # the last time a car really left; ends older check-ins


def _car(facts: Facts, rules: Rules) -> _Car:
    staff_looked = [sign.set_at for sign in facts.overrides if sign.state == "free"]
    since = next(reading.at for reading in facts.readings if reading.occupied)
    car = _Car(since, since, emptied_at=None, left_at=None)
    empty: Reading | None = None
    seen_empty_until = since
    for reading in facts.readings:
        if not reading.occupied:
            empty = empty or reading
            seen_empty_until = reading.at
        elif empty:
            # Only what was seen counts: a car whose time is not known may have come earlier (R46).
            if reading.time_known:
                seen_empty_until = reading.at
            seen_empty = (seen_empty_until - empty.at).total_seconds()
            emptied = seen_empty >= rules.emptied_after_s
            if emptied or any(empty.at <= at <= reading.at for at in staff_looked):
                car = _Car(reading.at, reading.at, empty.at, empty.at)
            elif not (empty.time_known and reading.time_known):
                car = replace(car, since=reading.at, left_at=empty.at)
            empty = None
    return car


def _opens_at(booking: Booking, rules: Rules) -> datetime:
    """The start of the check-in window."""
    early = timedelta(minutes=rules.check_in_window_before_min)
    return max(booking.starts_at - early, booking.made_at)


def _runs_out_at(
    booking: Booking, bay_since: datetime, facts: Facts, rules: Rules
) -> datetime:
    """The end of the driver's 10 minutes to check in. They wait while staff close the bay."""
    grace = timedelta(minutes=rules.check_in_grace_min)
    runs_out_at = max(booking.starts_at, booking.made_at, bay_since) + grace
    for sign in facts.overrides:
        if _closes_the_bay(sign) and sign.set_at < runs_out_at:
            runs_out_at = max(runs_out_at, _sign_ends_at(sign, facts) + grace)
    return runs_out_at


def _warns_at(booking: Booking, car: _Car, facts: Facts, rules: Rules) -> datetime:
    """When staff hear that an unknown car stands in this driver's bay (SPEC 4.2, item 9)."""
    warn_at = booking.starts_at - timedelta(minutes=rules.warn_before_start_min)
    was_there_before = car.earliest < _opens_at(booking, rules)
    if was_there_before and booking.made_at <= warn_at:
        return warn_at
    return _runs_out_at(booking, car.since, facts, rules)


def _open_booking(facts: Facts, at: datetime, rules: Rules) -> Booking | None:
    """The booking whose time it is now, from its check-in window until it is over."""
    for booking in reversed(facts.bookings):
        if not booking.over_at and _opens_at(booking, rules) <= at < booking.ends_at:
            return booking
    return None


def _checked_in(facts: Facts, car: _Car, rules: Rules) -> Booking | None:
    """The booking whose driver checked in for the car that is there now. The latest one wins."""
    for check_in in reversed(facts.check_ins):
        if check_in.for_this_bay and _counts(check_in, facts, car, rules):
            return _booking_of(check_in, facts)
    return None


def _booking_of(check_in: CheckIn, facts: Facts) -> Booking:
    return next(b for b in facts.bookings if b.id == check_in.booking_id)


def _in_time(check_in: CheckIn, booking: Booking, rules: Rules) -> bool:
    """A check-in counts only from the start of the window until the booking is over."""
    window = _opens_at(booking, rules) <= check_in.at < booking.ends_at
    return window and not booking.over_at


def _scans_at_the_bay(booking: Booking, facts: Facts, rules: Rules) -> list[CheckIn]:
    """The check-ins that keep the bay: somebody was there. A tap can come from anywhere."""
    return [
        check_in
        for check_in in facts.check_ins
        if check_in.for_this_bay
        and check_in.booking_id == booking.id
        and check_in.method != "app"
        and _in_time(check_in, booking, rules)
    ]


def _counts(check_in: CheckIn, facts: Facts, car: _Car, rules: Rules) -> bool:
    """Does this check-in belong to the car that is there now? (SPEC section 4.2, items 4, 5, 17)"""
    booking = _booking_of(check_in, facts)
    if not _in_time(check_in, booking, rules):
        return False
    if car.left_at and check_in.at < car.left_at:
        return False
    if car.since >= booking.ends_at:
        return False
    if check_in.method == "staff" and _car_there_at(check_in.at, facts.readings):
        return True  # a person looked at the car that was there
    before = facts.bookings[: facts.bookings.index(booking)]
    # "Park now" while this car was there already: she parked first and booked second (R35).
    # A tap does not show that: it can come from anywhere.
    parked_first = (
        check_in.method != "app"
        and booking.starts_at <= booking.made_at
        and car.since <= booking.made_at
    )
    return all(
        _not_the_car_of(earlier, facts, car, rules, parked_first) for earlier in before
    )


def _not_the_car_of(
    booking: Booking, facts: Facts, car: _Car, rules: Rules, parked_first: bool
) -> bool:
    """Is it certain enough that this is not the car of that earlier booking?"""
    if car.earliest >= min(booking.ends_at, booking.over_at or booking.ends_at):
        return True
    emptied = car.emptied_at and car.emptied_at >= _opens_at(booking, rules)
    if not emptied and not parked_first:
        return False
    # There is a good reason to think so, unless its driver checked in for this very car.
    return not any(
        check_in.booking_id == booking.id and _counts(check_in, facts, car, rules)
        for check_in in facts.check_ins
        if check_in.for_this_bay
    )
