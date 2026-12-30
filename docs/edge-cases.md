# Edge cases: what went wrong before, and what to check next time

**Started:** 19 Dec 2026, from v1 (the 2025 college project) · **Grows with:** the lessons lines of every slice (`docs/process/workflow.md`)
**Who reads it:** the `grilling` skill, before it asks questions about a slice; Matthew, when he reviews a SPEC.

**How to use it:** for each entry ask "can this happen in the slice we are planning?" If yes, it becomes an example in SPEC.md (WHEN … THEN …). An example without a clear THEN is a question for Matthew.

**Where the v1 facts come from:** part 1 is Matthew's own list; part 2 was found by reading the v1 code on 19 Dec 2026 (branch `v1`, folder `lib/`; the test of EC-17 is only under the tag `v1.0-capstone`). The code was read, not run. "**Open**" means no v2 document answers the case yet.

---

## Part 1. How we worked

### EC-1 The architecture followed the deadline
- **v1:** the phone app talked straight to the database. There was no API and no server, so every rule lived in the phone. EC-4, EC-6, EC-12 and EC-14 all come from this.
- **Check next time:** does this slice put a rule somewhere other than the backend?
- **Example:** WHEN a client sends a request that breaks a rule, THEN the backend refuses it, whatever the client's screen allowed.
- **v2:** the backend owns every rule (ADR-003, ADR-004).

### EC-2 Cases were found while building
- **v1:** no cases and no tests were written before the code, so nearly every case arrived late, as a bug. Part 2 is the result.
- **Check next time:** does every rule in SPEC.md have at least one normal example and one example where something goes wrong?
- **Example:** WHEN a case appears during the build that SPEC.md does not cover, THEN the build stops and Matthew chooses: this slice or later.
- **v2:** `grilling` with an Example Mapping pass, then a spec attack (`docs/process/workflow.md`).

### EC-3 Features were cut because the work started late and stayed vague
- **v1:** serious building began one month before the final presentation. The computer vision idea was never narrowed down (read plates, recognise model and colour, or detect bays) and never properly started. The web dashboard for operators was cut; only an admin screen inside the phone app was built.
- **Check next time:** can each item in this slice be described in one sentence with a check? If not, it is not ready to build. What is out of scope, and where is it written down?
- **Example:** WHEN an idea has no one-sentence goal and no check, THEN it goes to "out of scope" with a place to come back to, not into the slice.
- **v2:** camera work is out of v2.0 and has its own later track (requirements §6, FR-ACX-01); the web console is milestone 4.

---

## Part 2. Cases found in the v1 code

### Time

**EC-4 A timed job that only runs while somebody has the app open**
- **v1:** missed check-ins, overdue check-outs and bay updates ran on a 5-second timer inside the phone app. With no app open, nothing happened. With ten apps open, the same job ran ten times at once (`utils/app_state.dart`).
- **Check next time:** who runs this job, what happens if it was down at that moment, and what if it runs twice?
- **Example:** WHEN the server was down while a grace period ended, THEN after the restart the reservation is marked `missed` once, not zero times and not twice.
- **v2:** grace timers are rebuilt from the database at start (architecture §6, F3). **Open:** running the same job twice (slice 6).

**EC-5 Time stored as screen text**
- **v1:** times were saved as text like `2:30 PM`, in the phone's own format. At check-in the same field was overwritten in a different format, which the app's own reader could not read. On a phone set to 24-hour time, the conflict check fails with an error, because it expects AM or PM.
- **Check next time:** is every time stored as one type, in UTC, and turned into text only on the screen? Does a field ever change its meaning?
- **Example:** WHEN a phone uses 24-hour time or another time zone, THEN the stored reservation is the same moment.
- **v2:** ISO 8601 UTC in REST and WebSocket, Unix seconds in MQTT (`interfaces.md` §1).

### Booking

**EC-6 Two people book the same bay at the same moment**
- **v1:** the app read the existing bookings, found no overlap, then saved. Two phones doing this together both succeed. The admin screen code even had a "resolve double booking" function.
- **Check next time:** what if this request runs twice at the same time? Does the database itself refuse the second one?
- **Example:** WHEN two drivers book the same bay and time at the same moment, THEN exactly one gets it and the other gets 409 `bay_overlap`.
- **v2:** the overlap rule exists (FR-RES-02). The database enforces it (slice 2): an exclusion rule on the bay's time range saves only one of the two (the other is refused, or now and then gets a deadlock error), and a unique rule stops one car from holding two bookings. The 409 answer, for both errors, is slice 6.

**EC-7 Extending a booking has its own cases**
- **v1:** three mistakes. (a) The check only asked whether the new end falls *inside* another booking, so extending past a whole booking was allowed. (b) The new end was not copied to the bay's own list, so later bookings were checked against the old end. (c) Extending was refused when the bay was "not available", which is always true once the driver has parked there.
- **Check next time:** does a change to something follow the same rules as creating it?
- **Example:** WHEN a driver extends from 10:00 to 12:00 and another booking runs 10:30 to 11:00, THEN the extension is refused. WHEN the only car in the bay is the driver's own and nobody booked after it, THEN it is allowed.
- **v2:** FR-RES-06, 409 `extend_blocked_by_next` (slice 6).

**EC-8 Arriving early for your own booking**
- **v1:** a driver who scanned before the start time was treated as a walk-in, and then refused because the bay had "an upcoming reservation within 2 hours": the driver's own.
- **Check next time:** does a rule that protects somebody's booking also block that same person?
- **Example:** WHEN the driver scans 10 minutes before the start and the bay is empty, THEN the check-in is accepted.
- **v2:** the check-in window opens 15 minutes before (FR-CHK-02, slice 7).

**EC-9 A finished booking leaves something behind**
- **v1:** each booking was stored in two places. When it was missed or closed automatically, only one was cleaned. The leftover blocked every walk-in on that bay from then on.
- **Check next time:** is the same fact stored twice? On *every* way this can end (done, cancelled, missed, by staff), what is cleaned up?
- **Example:** WHEN a reservation becomes `missed`, THEN the bay can be booked again at once, gap included.
- **v2:** FR-RES-11 ends the gap at once (slice 6).

**EC-10 The action lands on the wrong booking**
- **v1:** check-out closed the first booking it found for that bay. A driver with one for today and one for tomorrow on the same bay could lose tomorrow's.
- **Check next time:** is the thing being changed named by its own id, or guessed from something near it?
- **Example:** WHEN a driver has two bookings on the same bay and checks out, THEN only the active one ends.
- **v2:** **Open:** no document has this example yet (slice 7).

### Bay state

**EC-11 "Free" because of the clock, not because the bay is empty**
- **v1:** when a booking's time was over, the bay turned green even if the car was still there. A car parked without a booking also showed green. There were no sensors.
- **Check next time:** does this state say what we *know*, or what we *assume*? What do we show when we do not know?
- **Example:** WHEN a booking ends and the sensor still reads occupied, THEN the bay does not become `free`.
- **v2:** sensors decide presence; `overstay` flag; `unknown` when a sensor is silent (FR-RES-08, FR-OCC-05, FR-OCC-06, slice 3).

**EC-12 Two records disagree about the same thing**
- **v1:** "checked in" was saved on the *user*, but the missed-check-in rule looked for it on the *booking*, where nothing ever wrote it. The rule worked only by accident, because check-in also broke the time field (EC-5). After an automatic check-out, the bay was free and the user was still "checked in".
- **Check next time:** if step 2 of 3 fails, what is left? Is there one place where this fact lives?
- **Example:** WHEN saving fails halfway through a check-in, THEN nothing of it is saved.
- **v2:** one door for every bay change, and `bay_state` can be rebuilt (architecture §4, FR-OCC-08). Every write goes through `unit_of_work`, the only place that commits, so an action is saved completely or not at all (slice 2). **Open:** for a sensor message, whether the raw event is kept when the bay update fails (slice 4).

### People

**EC-13 A message reaches the wrong person**
- **v1:** every phone went through *everybody's* bookings and showed the reminders itself, so one driver's "your reserved slot" could appear on another driver's phone. It also means every app had to read all bookings of all users.
- **Check next time:** whose data does this read, and who sees the result?
- **Example:** WHEN driver A has a booking at 09:00, THEN driver B's phone shows nothing about it and B cannot fetch it.
- **v2:** roles are checked in the backend (slice 5). **Open:** an example that a driver sees only their own bookings (slices 5 and 6).

**EC-14 The client decides who is an admin**
- **v1:** the app read an `isAdmin` flag and chose the screens from it. It read the flag only at sign-in, so an admin who reopened the app got the driver's screens.
- **Check next time:** what happens if someone skips the app and sends the request directly?
- **Example:** WHEN a driver calls a staff endpoint directly, THEN the answer is 403.
- **v2:** FR-ACC-06, FR-ACC-07, NFR-SEC-02 (slice 5).

### Engineering

**EC-15 Errors are caught and then nothing happens**
- **v1:** 42 blocks caught every possible error. Many only printed a line on the phone and carried on, so nobody saw the failure.
- **Check next time:** when this fails, who finds out, and how?
- **Example:** WHEN the broker cannot be reached, THEN the health check says so; it does not say everything is fine.
- **v2:** `/healthz` (NFR-OBS-01) and ruff rules against catch-all errors (slice 1).

**EC-16 The same rule written in several places**
- **v1:** seven copies of the function that reads a time. The closing time was 9 PM in two places with different results: booking allowed up to 21:59, extending refused from 21:00.
- **Check next time:** does this rule or number already exist somewhere? Is it a setting or written into the code?
- **Example:** WHEN a building changes its grace period, THEN one value changes and every rule follows it.
- **v2:** one way to do one thing (`docs/process/workflow.md`); numbers are data (NFR-MNT-01).

**EC-17 A test that never ran**
- **v1:** the only test was the Flutter template for a counter app. It named a class that did not exist, so it could not even compile, and nobody noticed.
- **Check next time:** does the check fail when the code is broken? Has anyone seen it red?
- **Example:** WHEN a test is broken on purpose on a branch, THEN the pull request shows a red check.
- **v2:** CI from slice 1.

---

## Part 3. Cases found while building v2

Found during a slice, not in v1. Each says where it was found and whether it was decided.

**EC-18 A web address with a slash at the end**
- **Found:** slice 1, 21 Dec 2026, in Matthew's review (step 3, the behaviour): he opened `/healthz/`.
- **What happens:** FastAPI's default answers `307 Temporary Redirect` to `/healthz`, and then `200 OK`. SPEC.md did not cover it.
- **Check next time:** does a client, monitor or proxy follow a redirect? Behind a hosting proxy, can the redirect point to a wrong address (for example `http` instead of `https`)?
- **Example:** WHEN a monitor calls `/healthz/` and does not follow redirects, THEN it must not report the API as down.
- **v2:** **Open, decided "later" by Matthew on 21 Dec 2026 (provisional).** Nothing changed in slice 1; no test pins the default. **Checkpoint:** the hosting decision in milestone 5 (decide then whether to switch the redirect off). **Signal that "later" was wrong:** a health checker that does not follow redirects reports "down" while the API is fine.

The next five were found in slice 3 (27 to 29 Dec 2026), decided by Matthew and built as rules of `specs/m1-03-state-machine/SPEC.md` §3.

**EC-19 The sensor blinks**
- **What happens:** the sensor says "empty" and a few seconds later "car", although the car never moved.
- **Check next time:** does a short wrong reading cancel something, restart a clock or send a message twice?
- **Example:** WHEN Ani is checked in and the sensor reads empty for 5 seconds, THEN it is still her car, and nobody gets a second alert.
- **v2:** less than 30 seconds is a blink (R11, R12, R36, E2). **Open:** the other way round, a false "car" of a few seconds (SPEC §11 item 15, bench test).

**EC-20 A driver without a booking**
- **What happens:** somebody parks without the app. The system sees a car but cannot say whose it is.
- **Check next time:** who is really affected by this car, and who has to know?
- **Example:** WHEN an unknown car stands in a bay that nobody booked, THEN the sign is red and staff hear nothing. WHEN a booking starts there in 5 minutes, THEN staff hear it.
- **v2:** R1, R16, R27. **Open:** marking a visitor as fine (milestone 4).

**EC-21 Parking first, booking second**
- **What happens:** a driver parks, and only then books that bay with "park now".
- **Check next time:** does a rule expect things in one order only?
- **Example:** WHEN Dewi parks at 09:05 and books at 09:07, THEN the sign stays red and she has until 09:17 to scan.
- **v2:** R35; if somebody else had booked the bay before, she has to scan, a tap is not enough. **Open:** "park now" refuses her because of her own car (slice 6, SPEC §11 item 4).

**EC-22 A power cut, or only the Wi-Fi**
- **What happens:** the sensor is silent for a while. After a power cut nobody knows what happened; after a Wi-Fi failure the saved readings arrive late.
- **Check next time:** what do we say about the time in which we saw nothing? What if old news arrives after we decided?
- **Example:** WHEN the sensor is silent from 09:05 to 09:30, THEN a booking is not marked `missed` during that time.
- **v2:** R13, R26, R39; R45 for a sensor that staff restart. **Open:** slice 4 decides only after all saved readings are in (SPEC §11 item 2).

**EC-23 Something that was true for one car is used for the next**
- **What happens:** a scan, an alert or a name stays behind after the car or the booking it belonged to is gone.
- **Check next time:** when the car leaves or the booking ends, what still points at it?
- **Example:** WHEN Ani's booking ended at 11:00 and a car arrives at 11:30, THEN the sign does not say that Ani stays too long.
- **v2:** R11, R43, R44. The last two were found by playing stories, not by thinking.

**EC-24 The driver came, but forgot to check in**
- **What happens:** the sensor saw a car, but nobody said whose it was. The system then writes down something it does not know: "she never came".
- **Check next time:** does a saved word say more than we know? What would the driver think when she reads it?
- **Example:** WHEN Ani parks from 09:02 to 10:30 without a check-in, THEN her booking is saved as "not confirmed", not as `missed`.
- **v2:** **Open:** slice 6 saves "not confirmed" (FR-RES-04); milestone 2 asks her in the app (FR-CHK-07).

**EC-25 Staff press the wrong button**
- **What happens:** staff want to change one bay and pick the one next to it. A driver who did nothing wrong gets the trouble.
- **Check next time:** what does one wrong click by staff do to a driver? Does the system name what is about to change, and can it be repaired without her?
- **Example:** WHEN staff set B2 to "free" while Ani is parked there and checked in, THEN the system asks first; until staff confirm, the sign stays red and Ani notices nothing.
- **v2:** **Open:** slice 7 (FR-OPS-04). A full ban would take away the only help against a sensor stuck on "car".

**EC-26 A stranger takes the bay while the driver is away**
- **What happens:** Ani drives out for lunch, and a stranger parks in her bay. The system sees a car but cannot know whether she is back.
- **Check next time:** who knows the answer right now? Can the system ask that person instead of waiting or guessing?
- **Example:** WHEN a car comes into Ani's bay at 12:10 and she answers "No, not mine", THEN staff are alerted at once, the sign says "whose car?", and another bay is kept for her until 14:00.
- **Something goes wrong:** WHEN she does not answer, THEN staff are alerted at 12:20. WHEN no other bay is free, THEN staff and Ani are both told so.
- **v2:** **Open:** milestone 2 (FR-CHK-07, FR-CHK-08, FR-RES-16).
