# ADR-014 — Bay rules: what the sign shows, and when staff are told

**Status:** ACCEPTED — 30 Dec 2026 (provisional: Matthew judges the rules by using them; a later ADR replaces what does not hold up)
**Date:** 30 Dec 2026
**Deciders:** Matthew (decision), Claude (options and recommendation)
**Amends:** ADR-008 (Part 2: the transition table, how `bay_state` is rebuilt, the staff override), ADR-012 (section 5: check-in, section 6: moving a driver)
**Related:** `docs/specs/m1-03-state-machine/SPEC.md` (all rules with examples), `requirements.md` FR-OCC-04/05/08, FR-RES-04, FR-CHK-02/03/04, FR-NTF-03

## The problem, as a story

Ani's sensor flickers for five seconds while she is parked. The Wi-Fi drops for 20 minutes. Staff close a bay that she has booked. She scans, but the sensor never sees her car. The table in ADR-008 has eleven rows and no answer to any of these.

## Decisions

### 1. Work the sign out from the saved facts, each time
`decide(facts, now)` reads what the sensor, the drivers and the staff did, and gives the sign, the alerts and the missed bookings. It remembers nothing. A restart, a late message and a rebuild all give the same answer.

This replaces the idea of "one move per event" in ADR-008. The six states stay. The rebuild also needs the heartbeat times of the sensor.

### 2. When in doubt, never green
A wrong red sign costs one unused bay. A wrong green sign sends a driver to a taken bay.

### 3. A check-in belongs to one car
- The bay counts as **emptied** after 30 seconds without a car. A shorter gap is a blink: still the same car.
- After "emptied", the next driver, or the same one coming back, checks in again.
- A power cut does not cancel a check-in.
- A staff check-in counts for the car that is there, because a person looked.
- A check-in counts only from 15 minutes before the start until the booking is over. A car that comes after that does not belong to the booking.
- A driver who parked first and then books "park now" may check in for that car. If the car was already there during an earlier booking, a tap is not enough: she scans, or staff check her in.

### 4. Who keeps the bay
- A driver who was parked and checked in keeps the bay until her booking ends, also when she drives away.
- A QR scan or a staff check-in keeps it too, even if the sensor saw no car. A tap ("I'm here") without a car does not.
- `missed` is final. Nothing becomes `missed` while the sensor is silent, or while staff or an unknown car block the bay.

### 5. A state set by staff
- It ends at its end time (60 minutes if staff choose none), or when staff end it.
- `free` means "no car is here". It also ends when a car arrives, when a driver scans at the bay or is checked in by staff, or when the sensor is restarted and says "car" again. The booking rules go on underneath it.
- Any other staff sign stays, also while the sensor is silent.
- If a driver is parked there and checked in, the system asks staff first whether they have looked at the bay (built in slice 7). It does not refuse for good: a sensor stuck on "car" looks exactly the same, and then a staff sign is the only help.

### 6. When staff hear something
Once per cause, and only when somebody has to act:

| Alert | When |
|---|---|
| `unverified` | an unknown car stands in a **booked** bay: 10 minutes after it came, or 5 minutes before the start if it was there first |
| `wrong_bay` | the driver of the car booked another bay |
| `overstay` | the car is still there 10 minutes after the end |
| `check_sensor` | a driver scanned, but the sensor saw no car in time |
| `booked_bay_closed` | staff close a bay that somebody booked |

An unknown car on a bay that nobody booked: red sign, no alert.

**From milestone 2, ask the driver first.** Two minutes after a car came into her bay without a check-in, the app asks her whether it is hers. "No" alerts staff at once and keeps another bay for her until her booking ends. This extends ADR-012 section 6, which moves a driver only before the start.

### 7. Where the rules live
All rules, each with an example, are in the SPEC of slice 3, section 3 (R1 to R45, E1 to E5). The tests carry the same numbers. A small new rule changes the SPEC and gets a test first. A change to one of the decisions above needs a new ADR.

## What this costs, and what we do about it

The last column is the plan. Each measure is confirmed, changed or dropped when its slice is planned.

| Downside | What limits it already | What we add |
|---|---|---|
| Every decision reads the facts again, instead of one stored state | 20 bays; 0.1 s for a day of facts | slice 4 reads one day back, plus the last reading and staff sign before it. The made-up stories check that this gives the same answer as reading everything |
| A driver whose bay was empty for 30 seconds must check in again | she has 10 minutes before staff hear anything | milestone 2: the app asks "Is it yours?" after 2 minutes, and one tap is enough |
| A booked bay can stand empty until the booking ends | checking out frees the bay at once | milestone 2: when she drives away, the app asks "Are you done?" |
| A driver who is a few minutes late loses the booking | she can book again | milestone 2: a message 5 minutes before the bay is released. Slice 6: "park now" is allowed over an unknown car when she scans the code at that bay |
| Staff restart a broken sensor, it still says "car", and their `free` is gone | a wrong red costs one unused bay; a wrong green sends a driver to a taken one | milestone 4: the screen says that the sensor was restarted, with one button to set `free` again |
| Ani checks out by mistake and books again: she has to scan again | the sign stays red; staff hear it only after 10 minutes | "Undo" after a check-out, as long as the car is there and nobody else has booked (API in slice 7, button in milestone 2). The rules need no change |
| `free` set by staff can turn amber | it says "no car", not "ignore the bookings" | milestone 4: the screen says it before staff confirm: "Ani has booked from 09:00, the sign turns amber at 08:45" |

## Known limits

| Limit | What limits it already | What we add |
|---|---|---|
| Ani comes back without checking in again and Budi scans at the bay: the system believes Budi (R33) | staff are told about the unknown car 10 minutes after it came | milestone 2: the app asks Ani after 2 minutes, and asks Budi "Is this your car?" before his scan counts |
| The sensor sees a car only after the booking has ended: it may still be hers (R44) | staff get `check_sensor` 10 minutes after her scan already, so the sensor can be repaired during her booking | milestone 3: the test with a real sensor shows how often a parked car is not seen |
| Ani parks but never checks in: the system cannot know that she came | the bay is released only after her car has left | slice 6 saves "not confirmed", not `missed`; milestone 2 asks her |

## Rejected options
- **One move per event** (`next_state(current, event)`, the plan until December): many rules ask about the past ("empty for how long?"), and a late or repeated message would confuse a stored state.
- **A staff sign ends at the next sensor change:** a stuck or flickering sensor would end it at once, and so would a van that parks in a closed bay and leaves.
- **Alert staff for every unknown car, at once:** every normal arrival is an unknown car until the driver scans, and people stop reading such alerts.
- **A tap keeps the bay like a scan:** a tap can be done from home; the QR code is at the bay.
- **Bring a missed booking back when the driver scans late:** others already saw the green sign and may have booked the bay.

## Checked
Every rule has a test. One mistake per rule was planted on purpose, and all 50 were caught. 20,000 made-up stories broke none of the four rules that must always hold. Two rules (R43, R44) were found by playing and reading stories, one (R45) by the reviewer.

## Open risks

| Risk | What we do about it |
|---|---|
| **The sensor and the server have different clocks.** With a sensor clock that is 4 minutes ahead, a scan can count for the wrong car | slice 4: the server turns every sensor time into its own time. It sees the difference in the heartbeats, every 15 seconds. What remains is a few seconds; in the story that went wrong, one minute did no harm |
| A restart of the sensor is not noticed, because its message is late or lost | slice 4: three signs instead of one: the `boot` message, `seq` starts again, and the running time in the heartbeat drops |
| The numbers (30 seconds, 5, 10, 15 and 60 minutes) are guesses | they are in one place. Because the facts are saved, we can play the days of the 14-day run again with other numbers and compare. For this, slice 4 must also save when a sensor was silent |
| Everything was tried with made-up readings | milestone 3: record one day of a real sensor and play it through these rules, before the 14-day run |
| **The rules were tried by one person, and the 14-day run has no drivers** | before milestone 2: ask two drivers and one parking attendant what they want in the three situations of the review. Milestone 5: one afternoon with about three people who really park and use the app |
