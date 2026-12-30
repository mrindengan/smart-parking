# SPEC: slice M1-03, State machine (the bay rules)

**Status:** approved by Matthew on 29 Dec 2026 (provisional), including the two packages of §5. O-5 and Q1 to Q9 decided; spec attack by the Plan agent: 19 findings (5 blocking, 11 should-fix, 3 notes), all worked in (§13).
**Changed during the build, 29 and 30 Dec 2026:** R41 to R45 are new; H3, H4, §4.2 (items 5, 11, 12 and 16 to 20) and §4.5 are more exact; Hypothesis is replaced by our own story maker (§5).
**Sources:** `docs/milestone-1.md` §4 row 3, ADR-008 part 2, ADR-012, `docs/requirements.md` (FR-OCC, FR-RES, FR-CHK, FR-NTF-03), `docs/interfaces.md`, `docs/edge-cases.md` (EC-4, EC-8, EC-9, EC-11, EC-12, EC-16), `docs/process/lessons.md`.
**Everything here is provisional (P-1).** Matthew expects to change rules once he has tried them himself. §12 has a checkpoint and a signal for each decision.

## In plain words

This slice decides **what the sign above a bay shows**. Nothing else: no network, no database, no app. It is one function. You give it everything we know about a bay and the time, and it answers with the sign, and with whom to tell.

```
what we know                                         the answer
 ├─ what the sensor reported, and when     ┐
 ├─ bookings of this bay                   │
 ├─ check-ins at this bay                  ├─ decide(facts, now) ──► sign + alerts + "this booking was missed"
 ├─ what staff set by hand                 │
 └─ when we last heard from the sensor     ┘
```

| Sign | Name in code | Meaning |
|---|---|---|
| green | `free` | no car, no booking now |
| amber | `reserved_empty` | kept for a booked driver |
| red | `occupied_verified` | a car is there and the booked driver checked in |
| red, "whose car?" | `occupied_unverified` | a car is there, we do not know whose |
| red, wrong bay | `wrong_bay` | a car is there and its driver booked another bay |
| blue | `unknown` | the sensor is silent |

**The main idea: look at the diary, not at the whiteboard.** The function does not remember anything. Each time, it reads the saved facts again and works out the sign from the start. So a restart, a late message or a rebuild (FR-OCC-08) gives the same answer, and there is no stored timer that can be lost (EC-4).

**One principle behind many rows:** a wrong red sign costs one unused bay; a wrong green sign sends a driver to a taken bay. When in doubt, never green.

**What you will see when it is done:** `uv run python -m tools.bay_story` plays a story you type yourself and prints the sign after every line (§4.4).

## 1. Goal

`app/domain/` holds every rule of §3 as a pure function, each rule has a test that was seen to catch a planted mistake, and Matthew can try any story himself.

## 2. Check command

From `backend/` (Postgres running, as in slice 2):

```
uv run ruff check . && uv run ruff format --check . && uv run python -m pyright && uv run python -m coverage run -m pytest && uv run python -m coverage report
```

New: `coverage` runs the tests and `coverage report` fails when a line or branch of `app/domain/` was never run (100 %, `docs/test-plan.md` §6). CI runs the same two commands instead of plain `pytest`.

**The slice's own Verify:** `uv run python -m pytest tests/unit/test_state_machine.py` (no Postgres needed).

## 3. Rules and examples

**The story all rows use, unless they say otherwise:** Ani booked B2 at 08:00 for 09:00 to 11:00. The sensor is heard all day and reads empty since 07:00. Nobody else booked. "Budi" means a second booking, 11:15 to 12:15.

Where a THEN comes from: **(ADR)** decided in ADR-008 or ADR-012; **(O-5)**, **(Qn)** Matthew's answers, 27 to 29 Dec; **(new)** proposed by Claude while writing this SPEC, for Matthew to accept.

### 3.1 A normal day

| # | WHEN | THEN |
|---|---|---|
| R1 | no booking; 08:00 a car | `occupied_unverified`, no alert (ADR, Q4) |
| R2 | 08:44:59 / 08:45:00 | `free` / `reserved_empty` for Ani (ADR) |
| R3 | 09:02 car, 09:04 scan | 09:02 still `reserved_empty`; 09:04 `occupied_verified`. The other order (08:55 scan, 09:02 car): `occupied_verified` at 09:02 (ADR) |
| R4 | 09:05 car, no check-in | 09:14:59 `reserved_empty`; 09:15:00 `occupied_unverified` and alert `unverified`. Car at 08:50: the same at 09:10:00 (ADR, Q4) |
| R5 | no car, no check-in | 09:09:59 `reserved_empty`; 09:10:00 `free` and Ani's booking is `missed`. "Park now", booked at 09:07 for 09:00: the same at 09:17:00 (ADR) |
| R6 | R4, then Ani scans at 09:20 | `occupied_verified` (ADR) |
| R7 | R4, then at 09:20 Cici scans, who booked B3 | `wrong_bay` and alert `wrong_bay`. If Ani scans after that: `occupied_verified` (ADR; the last part is new) |
| R8 | Ani is verified; 10:00 empty | `reserved_empty` until 11:00:00, then `free`; with Budi's booking `reserved_empty` for Budi. No `check_sensor` alert, and a stranger who parks from 10:20 to 10:25 does not make her `missed` (ADR, Q2) |
| R9 | Ani is verified and still there | 11:09:59 no flag; 11:10:00 still `occupied_verified`, `overstay` true, alert `overstay`. 11:12 empty: the flag is gone (ADR) |
| R10 | the sensor was last heard at 10:00:00 | 10:00:59 unchanged; 10:01:00 `unknown`. Heard again but no new reading yet: still `unknown`. New reading: worked out again (ADR) |

### 3.2 Decided with Matthew, 27 to 29 Dec

| # | WHEN | THEN |
|---|---|---|
| R11 | Ani is verified; 10:00:00 empty; a car at 10:00:29 / at 10:00:30 | `occupied_verified` again / `reserved_empty`, and `occupied_unverified` with an alert at 10:10:30 unless she scans again. If the length of the empty time is not known: as 30 seconds (Q1) |
| R12 | Ani overstays; 11:05:00 empty, 11:05:05 car (a blink); Budi scans at 11:06 | Budi's scan does not count: still `occupied_verified` for Ani. Empty for 30 s or more: Budi's scan counts. Length not known: neither scan counts, `occupied_unverified` (Q2) |
| R13 | Ani is verified; silent from 10:00; heard again at 10:20 with the reading "car" | `occupied_verified` again (Q3) |
| R14 | no booking; 09:00 staff set `occupied_unverified` until 12:00; 09:20 car; 09:25 empty | unchanged until 11:59:59; 12:00:00 `free` (O-5) |
| R15 | no booking; the sensor wrongly reads "car" since 08:00; 09:00 staff set `free` until 12:00 | `free`. 09:30 empty, 10:00 car: `occupied_unverified` at once, and the override is over for good (10:30 empty: `free` because of the sensor). A flicker (09:30:00 empty, 09:30:05 car) ends it too. A repeated "car" without "empty" before it is not an arrival (O-5) |
| R16 | an unbooked car since 08:00 | 08:54:59 no alert; 08:55:00 alert `unverified` for Ani's booking; the sign stays `occupied_unverified` (Q4) |
| R17 | 08:55 Ani scans the QR code; no car | 09:10:00 still `reserved_empty`, not missed, alert `check_sensor`. If she scans at 09:08: the alert comes at 09:18:00. A staff check-in works like the QR code (Q5) |
| R18 | 08:55 Ani taps "I'm here"; no car | 09:10:00 `free` and `missed`. With a car at 09:02: `occupied_verified`; when it leaves at 10:00: `reserved_empty`, never `missed` (Q5) |
| R19 | 08:00 staff set `occupied_unverified` until 10:00 | alert `booked_bay_closed` for Ani at once; 09:10 nothing is missed; 10:00:00 `reserved_empty`; 10:10:00 `free` and `missed`. An override that ends before a booking starts: no alert. Ani is already parked and verified when staff set a red sign: no alert (Q6) |
| R20 | staff set a red sign; the sensor goes silent | the staff sign stays (Q7) |
| R21 | staff set `free`; the sensor goes silent | `unknown` (Q7) |
| R22 | Ani is verified; 10:00 she checks out, the car stays | `occupied_unverified`; an alert only 5 min before Budi's start (Q7) |

### 3.3 New: found while writing this SPEC

| # | WHEN | THEN | Why |
|---|---|---|---|
| R23 | 09:05 a car, 09:06 Cici scans (she booked B3) | `reserved_empty` until 09:14:59, then `wrong_bay`, not `occupied_unverified` | Ani may just have parked, and Cici may have scanned the wrong code |
| R24 | an unbooked car since 08:30; 08:45 Ani's window opens | stays `occupied_unverified`, never amber. Ani scans at 08:46: `occupied_verified` | a red sign must not turn amber while a car is there; she may simply be early (EC-8) |
| R25 | R17, and at 10:30 the sensor reports a car | `occupied_verified` | she scanned at the bay; most likely the sensor sees her only now |
| R26 | silent from 09:05; heard again at 09:30, "empty"; no check-in | 09:10 `unknown`, not missed; 09:30 `free` and `missed` | we cannot say "nobody came" while we cannot see |
| R27 | a stranger's car from 08:00 to 09:30; Ani does not check in | 09:30 `reserved_empty`; 09:40:00 `free` and `missed` | ADR-012: her clock does not run while the bay is blocked |
| R28 | Ani overstays; 11:05:00 empty, 11:05:10 Budi's car; staff check Budi in | `occupied_verified` for Budi | promised in Q2: a person looked |
| R29 | Ani leaves at 10:00 without checking out; Budi's car comes at 10:55; he scans at 11:01 | `occupied_verified` for Budi | the bay was emptied during Ani's booking, so this is not her old car |
| R30 | 08:50 `reserved_empty`; 08:55 Ani cancels | `free` | EC-9 |
| R31 | no reading was ever received | `unknown`, `occupied` and `source` empty | slice 2: bays start `unknown` |
| R32 | Ani leaves at 10:00, is back at 10:40, scans at 10:41 and overstays; Budi scans at 11:01 | still `occupied_verified` for Ani | the story ADR-012 was written for (attack 3) |
| R33 | the same, but Ani does not scan again at 10:40; Budi scans at 11:01 | 10:50:00 `occupied_unverified` and an alert; 11:01 `occupied_verified` for Budi | **known limit:** the system cannot tell this from R29, and his scan is the best evidence there is. In milestone 2 the app first asks "is this your car?" (FR-RES-14; attack 3, Q9) |
| R34 | the sensor is stuck on "car"; 08:30 staff set `free` until 09:30; Ani parks at 09:02 and scans at 09:03 | 08:45 `reserved_empty`; 09:03 `occupied_verified`, and the staff sign is over. If she only taps: 09:10 `free` and `missed`, the same known gap as Q5 | staff meant "no car here", not "ignore her booking"; the sign must not stay green over her car (attack 4, Q8) |
| R35 | Dewi parks at 09:05 and books "park now" at 09:07 for 09:00 (Ani has no booking) | stays `occupied_unverified`; `occupied_verified` when she scans; without a scan the alert comes at 09:17:00. The same when an earlier booking of this bay was cancelled, or checked out, before she booked; **then she has to scan, or staff check her in: a tap does not count.** Not when another driver is checked in for this car | a red sign does not turn amber over a car; her 10 minutes run from the booking (attack 11). The scan: decided by Matthew on 30 Dec, after the second review (Q14): it may still be the earlier driver's car, and a tap can come from anywhere |
| R36 | 09:05 car, 09:12:00 empty, 09:12:05 car, no check-in | the alert still comes at 09:15:00 | a flickering sensor must not restart the 10 minutes for ever (attack 8) |
| R37 | Cici scans B2 while it is empty, or while Ani is verified | the sign does not change | FR-CHK-04 needs an unknown car. `wrong_bay` ends when the car leaves (attack 10) |
| R38 | Ani never comes; Dewi's car at 09:15; the server was down and looks only at 09:20 | Ani `missed`, sign `occupied_unverified`: the same as when it had looked all the time | EC-4 (attack 1) |
| R39 | only the Wi-Fi failed from 10:00 to 10:20; then the saved readings arrive: empty at 10:05, car at 10:15 | 10:20 `reserved_empty`; 10:25:00 `occupied_unverified` and an alert unless she scans | the bay was emptied, so her old scan is over (Q3, attack 5) |
| R40 | a building changes one number of §4.3, for example 5 minutes instead of 10 | the rule follows: R5 happens at 09:05:00. One row per number | EC-16 (attack 16) |
| R41 | R5, then a car at 09:15 and Ani scans at 09:16 | stays `occupied_unverified`, no alert; her booking stays `missed` | decided by Matthew on 29 Dec, during the build (Q10): missed is final, others trusted the green sign |
| R42 | 08:30 a car; Ani scans at 08:31 | the scan does not count: `occupied_unverified`. She scans again at 08:45: `occupied_verified` | FR-CHK-02: the check-in window opens 15 min before the start |
| R43 | Ani is verified; 09:30 Cici scans (she booked B3); 10:00 Ani checks out, the car stays | `occupied_unverified`, no alert, as in R22. The same when Cici scans first and Ani after her (R7) | decided by Matthew on 29 Dec, during the build (Q11): we knew it was Ani's car, so Cici scanned the wrong code |
| R44 | R17, her booking ends at 11:00 (`free`); 11:30 a car | `occupied_unverified`, not "Ani overstays", and alert `check_sensor` for Ani. A car at 11:05: the alert at 11:10:00. No alert after she checked out, or for the next car | decided by Matthew on 29 Dec, during the build (Q12), found in a made-up story: a car that comes after a booking has ended does not belong to it. It may still be her car, seen too late, so staff look, at the moment they would have heard "overstay" |
| R45 | the sensor is stuck on "car"; 09:00 staff set `free` until 12:00; the sensor is restarted and says "car" at 09:40 | `occupied_unverified`, and the staff sign is over. Ani has booked: that car counts as having come at 09:40, so she has until 09:50 to scan. Staff may set `free` again. After a Wi-Fi failure without a restart: still `free` (R15, R21) | decided by Matthew on 30 Dec, after the review (Q13): a sensor that has just started has looked again, and a car may have come while it was off. In doubt never green |

### 3.4 Rules that must hold for any story (random stories)

Each is tested with 500 stories that the computer makes up from the words of §4.4.

| # | Always true |
|---|---|
| H1 | No staff sign, the sensor is heard, and its last reading is "car": the sign is never `free` |
| H2 | No staff sign and `occupied_verified`: there is a check-in for exactly that booking |
| H3 | Looking after every line, or only once at the end, gives the same sign, the same alerts and the same missed bookings (FR-OCC-08, EC-4). In these stories a late reading comes only right after a silence, as in real life, and nobody looks between two late readings of the same silence (§11, item 2) |
| H4 | A booking that was verified, or got a QR or staff check-in before it was over, is never `missed` |

The 500 stories are the same on every run (a fixed starting number for the random numbers), so the check never fails by chance on an unrelated pull request. A story that breaks a rule is first made shorter, by leaving out lines as long as it still breaks the rule. Once at the end of the build, 20,000 fresh stories run by hand (§9, P4).

### 3.5 Telling somebody once

| # | WHEN | THEN |
|---|---|---|
| E1 | the reason for an alert is still there at the next look | it is not sent again |
| E2 | the reason went away and came back | it is sent again. A blink or a silent sensor is not "went away": the bay must be emptied first |
| E3 | nothing changed since the last look | no effects at all |
| E4 | there was no look before | everything counts as new |
| E5 | the sign stays the same, but the booking changes from Ani to Budi, or `overstay` turns on | the effect "changed" is returned |

## 4. What gets built

### 4.1 The interface

```python
def decide(facts: Facts, now: datetime, rules: Rules = DEFAULT_RULES) -> Decision: ...
def effects(before: Decision | None, after: Decision) -> tuple[Effect, ...]: ...
```

This replaces `next_state(current, event, context, now)` in the milestone table. **Why:** many rules ask about the past ("empty for how long?", "scanned before or after?"). An event-by-event function would have to remember all of that, and a late or repeated message would confuse it. ADR-008 already says the state is derived and can be rebuilt; this makes the rebuild and the normal path the same code. "One door" stays true: every change ends in `decide`.

**Inside, `decide` walks through time:** it stops at every moment something happened or ran out (a booking's 10 minutes, a staff sign), in order, up to `now`. So a booking that ran out while nobody looked is still found (R38). Callers do not need to know this.

| Input (frozen dataclasses) | Fields |
|---|---|
| `Reading` | `at` (the sensor's time), `received_at` (our server's time), `occupied`, `time_known` (false for the first reading after a restart: the sensor cannot know when that began; also false while it has no clock) |
| `Booking` | `id`, `starts_at`, `ends_at`, `made_at`, `over_at` (check-out, cancelled, or already saved as missed; empty otherwise) |
| `CheckIn` | `booking_id`, `for_this_bay`, `at`, `method` (`qr`, `app`, `staff`) |
| `Override` | `state`, `set_at`, `until`, `ended_at` (staff ended it early; empty otherwise) |
| `Silence` | `start` (60 s after the last heartbeat before it) and `end` of a silence that is over |
| `Facts` | the five lists above, in time order (only bookings may come in any order), plus `last_heard_at`, which shows whether the sensor is silent now |

`Effect`: something changed, a booking was missed, or an alert.

| Field of `Decision` | Value |
|---|---|
| `state` | one of the six |
| `occupied` | the last reading, also while silent; empty before the first one |
| `booking_id` | whose bay or car it is: the booking for `reserved_empty` and `occupied_verified`, the scanner's booking for `wrong_bay`, otherwise empty |
| `overstay` | true only with `occupied_verified`; while silent it stays as it was |
| `source` | `manual` while a staff sign shows, `reservation` for `reserved_empty`, otherwise `sensor`; empty before the first reading |
| `alerts` | pairs of kind (`unverified`, `wrong_bay`, `overstay`, `check_sensor`, `booked_bay_closed`) and booking. Also worked out under a staff sign. While silent they stay as they were; only `booked_bay_closed` can be new |
| `missed` | the bookings that ran out, up to `now` |

"Changed" means any field except `alerts` and `missed`.

### 4.2 Exact meanings (so nobody has to guess)

1. **Limits:** a limit is reached at exactly its number (30 s is emptied, 29 s is not). The same everywhere. What runs out at a moment goes before what happens at that moment: a car at exactly 09:10:00 is too late for R5.
2. **Emptied:** the time between "empty" and the next "car" is at least 30 s and both times are known. A shorter time is a **blink**.
3. **The car's stay** starts with "car" and goes on through blinks.
4. **A check-in stops counting** when an "empty" that came **after** it led to "emptied" or to an empty time of unknown length. An empty time that had already begun when she checked in does not matter (R3, R25).
5. **Which car a check-in counts for.** Ani's own: item 4, and the car came before her booking ended (R44). The next driver's: his car also came after the previous booking was over (its end, or `over_at` if earlier), or after the bay was emptied during that booking **and** no check-in of the previous driver counts for this car (R29, R32). The same when he booked "park now" after this car had come and did not only tap: he parked first (R35). No previous booking: it counts. A staff check-in counts for the car that is there when it is made; item 4 applies afterwards. If several count, the latest wins.
6. **The 10 minutes** run from the latest of: the booking's start, the moment it was made, the start of the car's stay or the moment the bay became empty (blinks do not count), the end of a staff closure that began before they had run out (a red sign must not turn amber again over a car, R24). For `check_sensor` also: the check-in.
7. **Kept until its end:** a booking that was `occupied_verified` once, or has a QR or staff check-in. It is never `missed`, also when item 4 says that the check-in no longer counts for the car (Q2, R18). `check_sensor` only if no car was seen since that check-in.
8. **The window opens** 15 min before the start, or when the booking is made if that is later. **Amber with a car in the bay** (waiting for the scan) only when the car came after the window opened (R24, R35).
9. **Alert `unverified`:** the car came after the window opened: when the 10 minutes ran out. It was there before: 5 min before the start, or, for a booking made later than that, when its 10 minutes ran out (R16, R35).
10. **Closed by staff:** a staff sign with any state except `free` and `reserved_empty`. `booked_bay_closed` only for a booking that starts before the staff sign ends and whose driver is not parked there.
11. **A car arrives** (this ends a staff `free`): "car" after "empty", or as the first reading ever, or with a time that is not known (`car ?`, R45: the first reading after a restart, or a sensor without a clock), after the staff sign was set. A blink counts too: a wrong red costs less than a wrong green.
12. **Staff signs:** a newer one replaces an older one. Which states staff may choose stays as in `openapi.yaml` (all six). **A staff `free` means "no car is here":** while it holds, the bay counts as emptied, whatever the last reading says, and the booking rules go on (amber, `missed`). A QR or staff check-in for this bay ends it; if the last reading is "car", that car counts as having come at the check-in. A tap does not end it (R34). Any QR scan ends it, also one that comes too late for her booking, and also one by a driver who booked another bay (if the last reading is "car", the sign is then `wrong_bay`, or first amber while the booked driver still has her 10 minutes, R23): in doubt never green. When it ends in another way and the last reading is "car", that car counts as having come at that moment.
13. **A new reading after a silence** is one received at or after the end of the silence, whatever the sensor's own clock says.
14. **A scan for another bay** gives `wrong_bay` only if it was made while a car was there, that car is still there, and no check-in for this bay counts or has counted for that car since the scan (R43).
15. **Order of the questions in `decide`:** staff sign other than `free` → sensor silent (a staff `free` comes back after the silence if it has not ended) → staff `free`: as "no car" → car there → no car.
16. **Only what was known then.** At each moment on its walk, `decide` uses what had arrived by that moment. So a 5-second blink gives the same answer live and afterwards. Late readings that arrive together count together.
17. **A check-in counts only while its booking is alive:** from the moment the window opens (item 8) until the booking is over: ended, checked out, cancelled or `missed` (R41, R42).
18. **An empty time of unknown length** (`car ?`): the 10 minutes start again, as after 30 s (R11), but for item 5, item 8 and item 9 it may still be the old car (R12).
19. **When the car leaves, its alert ends later than the sign.** The sign and `overstay` follow the sensor at once; the alert ends when the bay is emptied (30 s), so a blink does not send it twice (E2). While the car is there, an alert ends as soon as its reason is gone (R6).
20. **Which alert:** `wrong_bay` names the scanner's booking, comes also when nobody booked this bay (FR-CHK-04), and replaces `unverified`. For `check_sensor`, a car that is there at the moment of the check-in counts as seen, and a second scan does not postpone the alert. It comes back when the first car after the scan arrives only after the booking has ended (R44).

### 4.3 The numbers

One place, `app/domain/rules.py` (EC-16), named as in `TenantSettings` where a name exists: `check_in_grace_min` 10, `check_in_window_before_min` 15, `overstay_grace_min` 10, `unknown_after_s` 60. New: `emptied_after_s` 30 [TUNE], `warn_before_start_min` 5 (ADR-012). The override's default of 60 minutes belongs to the endpoint (slice 7).

### 4.4 Try it yourself: `tools/bay_story.py`

Matthew judges rules by trying them, and this slice has no screen. The same small story language is used by the tests, by the random stories and by this helper, so he can read the tests and turn any surprise into a new test row.

```
uv run python -m tools.bay_story "07:00 empty" "08:00 book Ani 09:00 11:00" "09:02 car" "09:04 scan Ani" "10:00 empty"
```

| Words | Meaning |
|---|---|
| `car`, `empty` | the sensor reports a change (`car ?` = right after a restart: it cannot know since when) |
| `book NAME FROM TO`, `cancel NAME`, `checkout NAME` | bookings of this bay |
| `scan NAME`, `tap NAME`, `staff-checkin NAME`, `scan-other NAME` | check-ins; the last one booked another bay |
| `staff STATE until TIME`, `staff-ends` | a staff sign |
| `silent`, `back` | the sensor stops and starts being heard |
| `late car TIME`, `late empty TIME` | a saved reading that arrives now and was measured at TIME |
| `look` | nothing happens, only show the sign at this time |

Times are `HH:MM` or `HH:MM:SS`, never going back. A line it does not understand stops with one clear sentence that names the line. Under a line, "-> send now" shows who has to hear something new.

### 4.5 Files

| File | What | Risk |
|---|---|---|
| `backend/app/domain/state_machine.py` | the types, `decide`, `effects` | **high** |
| `backend/app/domain/rules.py` | the numbers | high |
| `backend/tests/fixtures/stories.py` | the story language: a line of text → facts | medium |
| `backend/tests/unit/test_state_machine.py` | one table: rule number, story, time, sign, alerts, missed | high |
| `backend/tests/unit/test_any_story.py` | H1 to H4, and the small maker of random stories | medium |
| `backend/tests/unit/test_stories.py` | the story language refuses bad lines | low |
| `backend/tests/unit/test_code_rules.py` | one new test: no `pragma: no cover` in `app/domain/`, so the 100 % cannot be switched off | medium |
| `backend/tools/bay_story.py` | the helper | low |
| `backend/pyproject.toml`, `uv.lock` | one dev package, the coverage settings | high |
| `.github/workflows/backend.yml` | the `pytest` step becomes the two coverage commands | **high** |
| `.gitignore` | `.coverage` | low |
| `.claude/agents/reviewer.md` | one line (S2-20): "Read every changed existing test: does it still check the same thing?" | asks first |
| `.claude/rules/backend.md`, `docs/process/workflow.md` §2, `README.md`, `CLAUDE.md` | the new check command | low |
| docs, below | the documents that now say something else | medium |

**Documents to change in the build pull request**, because they disagree with §3:

| Document | Change |
|---|---|
| `requirements.md` | §3: emptied 30 s, override default 60 min; FR-OCC-05 (O-5); FR-OCC-08 (the rebuild also needs the last heartbeat); FR-OCC-04 (it allows only the moves of ADR-008; R7 and R22 add new ones); FR-RES-04, FR-CHK-02 (never after the booking is over, R41), FR-CHK-03, FR-CHK-04 (R12, R17, R18, R23, R29); FR-NTF-03 (Q4); O-5 closed |
| `interfaces.md` §C | alert kinds `check_sensor`, `booked_bay_closed`; `unverified` only when a booking is affected |
| `openapi.yaml` | `Override.expires_in_s`: default 3600 |
| `architecture.md` §4, §5.3 | `decide`, the diagram, the override rule |
| `decisions.md`, `milestone-1.md` | O-5 closed; row 3 text and done mark |
| `test-plan.md` §4, §6 | `now` is a value, not a function; lines and branches |
| `edge-cases.md` | new cases: a blink of the sensor; a driver without a booking; parking first and booking second; a power cut |
| `glossary.md` | planted mistake (mutation testing), emptied; `unknown` is missing in "Bay state machine" ("Property-based test" is already there) |

**ADR-014, "Bay rules",** is written at the end of the build, after Matthew has tried the rules, and he accepts it (accepted on 30 Dec 2026). Accepted ADRs are not edited; ADR-014 amends ADR-008 and ADR-012.

## 5. Packages (Matthew said yes on 29 Dec, if they are safe)

**Result of P1, 29 Dec: only `coverage` 7.18.0 is installed.** Smart App Control blocked the compiled file inside `hypothesis` 6.173.3 (it has one since 6.156, July 2026), and then no test at all could start on the laptop. The last version without compiled files is 6.155.7 (21 June 2026, no known problems). Matthew chose "whichever is the safest": no package. `tests/unit/test_any_story.py` makes the stories with Python's own `random`. The text below is the plan as it was before P1.

| Package | Why | Brings along |
|---|---|---|
| `coverage` 7.18.0 (dev) | shows rules that no test ever ran | nothing |
| `hypothesis` 6.173.3 (dev) | makes up stories nobody thought of | `sortedcontainers` 2.4.0 |

**Safety check, 29 Dec** (PyPI, the OSV database of known security problems, GitHub; nothing was installed):

| Package | Since | Downloads last month | Known problems, any version | Remark |
|---|---|---|---|---|
| `coverage` | 2009 | 373 million | none | PyPI shows that it was built from its public GitHub project |
| `hypothesis` | 2013 | 91 million | none | no such proof of origin on PyPI; contains compiled files |
| `sortedcontainers` | 2014 | 266 million | none | no proof of origin; plain Python, last release 2021 |

- **No brand-new versions:** the newest ones were 2 and 4 days old. We take versions that are at least 14 days old, because a hijacked release is often found within days.
- **Install exactly these:** `uv add --dev "coverage==7.18.0" "hypothesis==6.173.3"`. Afterwards look at the change in `uv.lock`: exactly three new packages, no other version changed. `uv.lock` keeps a checksum of every file, so a file that is swapped later is refused.
- They are `dev` packages: they run on the laptop and in CI, never in the app. **What remains:** a test package still runs with Matthew's rights on the laptop, and "no known problems" is not a proof.

Not needed: `pytest-cov` (a wrapper around `coverage`), `mutmut` (11 helper packages; we plant by hand), the Trail of Bits skill, `ccusage`.

## 6. Pattern files (later slices copy these)

| File | Pattern for |
|---|---|
| `app/domain/state_machine.py` | every rule: facts and `now` in, an answer and effects out |
| `app/domain/rules.py` | every number a building may change |
| `tests/unit/test_state_machine.py` | rule tests that Matthew can read as stories |

## 7. Out of scope

| Not now | When |
|---|---|
| Reading facts from the database, saving `bay_state`, `sv`, `since`, MQTT | slice 4 |
| Running `decide` on a clock; writing `missed` and `completed` | slice 6 |
| Refusing a check-in with 409 or 422, the check-in window | slice 7 |
| Moving a driver, push messages, "is this you?" | milestone 2 |
| `confidence` | when a second kind of evidence exists (ADR-002) |
| "Always alert" for unbooked cars; marking a visitor as fine | when a real building asks; milestone 4 |
| The trial, a second reviewer, the `code-review` skill | the slice 3 review decides again |
| The dev container | before slice 6 (`/goal`) |

The last two rows differ from ADR-013 (A4, A7, D7, E2). Matthew decided this on 27 Dec; the new ADR of the slice 3 review records it.

## 8. Risk level

**High.** Every later slice relies on these rules, and a mistake here is one that tests may miss. All five steps of `workflow.md` §2c. The build runs in **Manual mode** (S1-1) on **Opus**.

## 9. What this slice must also prove

| # | Proof |
|---|---|
| P1 | **First, before any code:** Smart App Control lets `hypothesis` and `coverage` run on the laptop. If not: stop and ask. **Done 29 Dec:** `coverage` runs, `hypothesis` was blocked and removed (§5) |
| P2 | **One planted mistake per rule** R1 to R45 and E1 to E5: change one line of the rules, run the unit tests, note which test failed, undo. If nothing fails: add a test, then plant again. Matthew plants one himself. The file is the same before and after (compare its checksum). **Done 29 Dec:** all 49 caught, and Matthew's own too; again on 30 Dec with R45: all 50 |
| P3 | The results of P2 are logged in `docs/process/lessons.md`: rule, mistake, which test caught it, and what we learned. **Done 29 Dec** |
| P4 | 20,000 fresh random stories, once, by hand. Every failure becomes a row in §3. **Done 29 Dec,** and again with 20,000 others on 30 Dec after the review: H1 to H4 held in all of them |
| P5 | Matthew plays at least three stories of his own with `bay_story`. A surprise is a spec gap: he chooses this slice or later. **Done 29 Dec,** in another form: Claude described three situations, Matthew said what he wants before he saw the answer. All three differed from the system; he chose later for all three (§11, items 10, 11 and 13) |

## 10. Learn note

- **State machine:** a fixed list of states and the rules for moving between them.
- **Pure function:** the same facts and time always give the same answer. So a test needs no waiting, no database and no sensor.
- **Effects are returned, not performed:** the function says "tell staff"; another part does it. So we can test the decision without sending anything.
- **Derived state:** the diary is the truth and the sign is worked out from it. The price is reading more each time, which 20 bays never notice.
- **Two ways of breaking things:** random stories attack the code; planted mistakes attack the tests.

## 11. Open items raised by this slice (to the handover)

1. Slice 4, contract change: a sensor also sends its current reading after a restart or reconnect; otherwise a bay stays `unknown` until the next car (R10).
2. Slice 4: when is a sensor's time "known"? **The first reading after a `boot` message is always `time_known` = false,** also when the sensor has its clock back already (R45). `boot` comes on another topic, so it can be late or lost; a `seq` that starts again and an `uptime_s` that drops are two more signs of a restart. How far back must the readings go? Proposed: one day, plus the last reading and staff sign before it; the made-up stories check that the answer is the same as with all facts. Sort them before `decide`. After a silence, decide only when all saved readings are in (the sensor then sends `reconnected`, FR-DEV-07). Example: Wi-Fi off from 09:01 to 09:20; Ani parks at 09:03, drives out at 09:08 and is back at 09:15. A look after "empty 09:08" and before "car 09:15" would wrongly mark her `missed`. **Two clocks:** a scan has the server's time, a reading the sensor's, and `interfaces.md` accepts a difference of up to 5 minutes. Example: a stranger leaves at 08:58, Ani parks at 09:00 and scans at 09:01; with a sensor clock that is 4 minutes ahead her scan does not count. **Proposed:** the server turns every sensor time into its own time, with the difference it sees in the heartbeats (the smallest of the last few, because a message can be slow). One minute of difference did no harm in this story. The story language cannot tell such a story.
3. Slices 4 and 6: the silences, the alerts already sent and `over_at` (when a booking was checked out, cancelled or missed) are not stored anywhere yet (migration 002, or worked out).
4. Slice 6: "park now" refuses a driver who parked first, because of his own car (FR-RES-02, EC-8). **Proposed:** allow "park now" over an unknown car when the driver scans the code at that bay. It also helps a driver who came a few minutes too late (R41). The rules already give the right sign.
5. Slice 6: no booking may start before the bay's staff sign ends (O-5).
6. Slice 7: the API cannot end an override early; `occupancy_event.occupied` may not be empty, but a staff sign can be `unknown`; staff see the affected booking when they close a bay (Q6).
7. Milestone 2: push "are you done?" (Q2), "is your car still there?" after a power cut (Q3), "we don't see your car, please scan" (Q5); a bay closed by staff counts as blocked and its driver is moved (Q6).
8. Slice 6 or milestone 2: is it fair that an empty bay stays booked? Count it from the saved events (Q2, O-7).
9. Milestone 4: a visitor without the app cannot be marked as fine (Q4).
10. Slice 6: Ani parks from 09:02 to 10:30 and forgets to scan. `decide` calls her booking missed at 10:40; that releases the bay, which is right, but the booking must be saved as "not confirmed" (FR-RES-04; Matthew, 29 Dec). To work out then: which cars count (not a stranger who was there first), and the name in the database.
11. Milestone 2: ask her "A car just parked in B2. Is it yours?" (FR-CHK-07, FR-CHK-08, FR-RES-16; Matthew, 29 Dec). "Yes" is a tap and needs no new rule (R18). **"No" is a new fact for `decide`:** the alert and the red sign come at once instead of after 10 minutes. Until then: a stranger in Ani's bay is reported after 10 minutes, and if she scans there anyway, his car counts as hers.
12. After the 14-day run: does the QR code stay the main way to check in? Count the check-ins per method (FR-CHK-06). Two things only a scan can do: show that a driver is in the wrong bay, and keep the bay when the sensor does not see the car.
13. Slice 7: staff press "free" on the wrong bay while Ani is parked there and checked in. The API refuses until staff confirm that they looked (FR-OPS-04; Matthew, 29 Dec). Not a full ban: with a sensor stuck on "car" after Ani left, the state is exactly the same, and a staff sign is the only way to let Budi in. The rules need no change; the API needs a field for "confirmed" and an error code, in `interfaces.md` and `openapi.yaml` first. If staff confirm by mistake, a staff check-in for Ani repairs it.
14. Slice 4: a check-in whose booking is not among the facts stops `decide` with an unclear error, so always read both. The `alert` message has no booking field, but one bay can have two alerts for two bookings (R19).
15. Milestone 3, test with a real sensor: a false "car" of a few seconds (the sensor itself filters 3 s). It gives Ani 10 new minutes each time, and it cancels a scan she made before parking, so she has to scan again. It never gives a wrong green. Signal: false cars longer than 3 s in the bench test.
16. Slice 7 (API) and milestone 2 (button): "Undo" after a check-out, as long as the car is there and nobody else has booked the bay. It only empties `over_at`, so the rules need no change.
17. Milestone 2: a message 5 minutes before an empty booked bay is released: "Your bay is released at 09:10."
18. Milestone 4: after a restart of the sensor, one button to set `free` again; and before staff confirm `free`, the screen names the next booking.
19. Milestone 3: record one day of a real sensor and play it through `decide`. Milestone 5: play the saved days of the 14-day run again with other numbers (§4.3). Both need the silences (item 3).
20. **People:** the 14-day run is a test set-up without drivers. Before milestone 2, ask two drivers and one parking attendant about the three situations of P5. In milestone 5, one afternoon with about three people who really park and use the app.

## 12. Decisions of this slice (all provisional, P-1)

Where a checkpoint says "the 14-day run" and the signal is about drivers or staff, it means the afternoon with people (§11, item 20).

| # | Decision | Checkpoint | Signal that it was wrong |
|---|---|---|---|
| O-5 | An override ends at its end time, when staff end it, or, for `free`, when a car arrives, a sensor that was restarted says "car", or somebody scans or is checked in by staff | slice 7 | staff keep ending overrides early; signs show an old state |
| Q1 | After "emptied" (30 s) she scans again | the 14-day run | parked drivers are often asked to scan again |
| Q2 | The bay stays hers until the end; ask by push | milestone 2 | booked bays often stand empty while others find no place |
| Q3 | A power cut does not cancel a scan | the 14-day run | drivers report a stranger in their bay |
| Q4 | Alert only when a booking is affected | milestone 4 | staff find strangers too late |
| Q5 | A scan keeps the bay, a tap alone does not | milestone 2 | drivers lose bookings while parked |
| Q6 | Her 10 minutes wait while staff close the bay | slice 7 | bays often stay reserved for drivers who never come |
| Q7 | R20 to R22 | Matthew's own stories (P5) | a story surprises him |
| Q8 | A staff `free` does not switch off a booking; a scan ends it (R34) | slice 7 | staff set `free` and are surprised that the sign turns amber |
| Q9 | The next driver's scan counts when the previous driver did not scan again (R33) | milestone 2 | drivers check in to a bay with somebody else's car in it |
| Q10 | A missed booking stays missed, also when she scans a few minutes later (R41). She needs a new booking; "park now" still refuses her because of her own car (§11, item 4) | slice 6 | drivers who are a few minutes late often lose their bay |
| Q11 | A scan for another bay does not count when the car was verified at that moment or later (R43). If Ani leaves and Cici parks within 30 s, the sign does not name Cici after Ani's check-out; it stays red | the 14-day run | staff find a driver in the wrong bay whom the sign did not name |
| Q12 | A car that comes after a booking has ended does not belong to it; staff are asked to look when that driver scanned and was never seen (R44). A stranger who parks there costs staff one look | the 14-day run | staff keep being sent to cars that are not hers |
| Q13 | A restarted sensor that says "car" ends a staff `free` (R45). If it is still broken, an empty bay is red until staff set `free` again | the test with a real sensor (milestone 3) | staff have to set `free` again and again for the same broken sensor |
| Q14 | "Park now" over a car that was there during an earlier booking needs a scan or a staff check-in; a tap does not count (R35). Ani, who checked out by mistake and books again, also has to scan: the rules do not know that she is the same driver | milestone 2 (the app can ask her) | drivers who check out by mistake often cause an alert |
| D1 | `decide` from all facts, not event by event | slice 4: how far back to read. One answer took about 0.1 s for one day with 40 readings, and 2 s for a week of such days | reading the facts needs many queries, or is slow |
| D2 | The story language and `bay_story` | slice 4 (`sim_node`) | nobody uses it after this slice |
| D3 | Random stories from our own small maker, not from Hypothesis (changed 29 Dec, §5) | slice 3 review | it found nothing; a failing story is too long to understand; we keep repairing the maker |
| D4 | Planted mistakes by hand | slice 3 review | every mistake was caught and the list taught nothing |
| D5 | Coverage of `app/domain/` in CI | slice 6 | tests are written only to reach 100 % |

## 13. Spec attack

The Plan agent read this SPEC on 29 Dec, walked R1 to R31 through §4.2 by hand and reported 19 findings.

**Decided by Matthew:**

| Question | Finding | Decision |
|---|---|---|
| 1 | 4 | **Decided 29 Dec (Q8):** the sensor is stuck on "car", staff set `free`, and Ani has booked: the booking rules still apply (amber at 08:45), and her scan ends the staff sign (red at 09:03) |
| 2 | 3 | **Decided 29 Dec (Q9):** Ani comes back without scanning again, and Budi scans at the bay: Budi's scan counts, written down as a known limit (R33) |

**Worked in, technical:** 1 (R38, `decide` walks through time), 2 (§4.2-7), 3 (R32), 5 (`received_at`, R39), 6 (§4.2-15), 7 (§4.2-4 and 5), 8 (R36), 9 and 10 (§4.2-5 and 14, R37), 15 (the table in §4.1, E4, E5), 16 (R40), 17, 18 (H4), 19.

**Worked in, because Matthew's earlier answers already decide it:** 2 (a staff check-in keeps the bay, Q5), 11 (R35, Q4), 12 (a flicker ends a staff `free`, O-5), 13 (E2: no second alert after a blink, Q3 and Q4), 14 (no "closed" alert for a driver who is parked, Q4).

## 14. Done when

1. The check command is green on the laptop and in CI.
2. Every row of §3 has a test, and P1 to P5 are done or written down as open.
3. Matthew reviewed it with `workflow.md` §2c. The five sentences and the three predictions were left out at his wish; three situations took their place (P5).
4. The documents of §4.5 are changed, and he accepted ADR-014.
5. The lessons lines and the planted-mistake list are in `docs/process/lessons.md`.
