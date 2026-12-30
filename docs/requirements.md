# Smart Parking v2 — Requirements

**Version:** 0.1 draft — 15 Nov 2026
**Status:** In use; changes arrive by pull request (until 22 Dec 2026 this line said "For Matthew's review"). Every requirement traces to an ADR (`← ADR-nnn`). Items marked **[OPEN]** are not yet decided. Items marked **[PROPOSED]** are Claude's defaults; Matthew confirms or changes them. Items marked **[TUNE]** have a default number that will be adjusted on the bench run (ADR-003 definition of done).

---

## 1. How to read this document

Each requirement is one testable sentence with an ID. The wording follows **EARS** (Easy Approach to Requirements Syntax), four patterns:

| Pattern | Shape | Example |
|---|---|---|
| Ubiquitous | The system shall … | The system shall store plates in uppercase without spaces. |
| Event-driven | **When** [trigger], the system shall … | When a sensor reports occupied, the system shall record an occupancy event. |
| State-driven | **While** [state], the system shall … | While a device is offline, the indicator shall show the "unknown" pattern. |
| Unwanted behaviour | **If** [bad thing], **then** the system shall … | If a token has an invalid signature, then the API shall reject the request with 401. |

"The system" means the backend unless a component is named (driver app, operator console, sensor node, indicator node). IDs: `FR-` functional, `NFR-` non-functional; the middle part names the area. IDs are never reused once published; a dropped requirement is marked *withdrawn*.

## 2. Actors and components

| Actor / component | Who or what | Source |
|---|---|---|
| Driver | A registered person with one or more vehicles; uses the Android app | ADR-003, 006 |
| Operator — owner | The tenant's main administrator; full control of one building | ADR-005 |
| Operator — staff | Invited by the owner; runs the lot day to day; cannot manage owners or billing | ADR-005 |
| Platform admin | Matthew; creates tenants | ADR-005 |
| Sensor node | ESP32-S3 reading N bay sensors, publishing over MQTT | ADR-001, 007 |
| Indicator node | ESP32-S3 driving per-bay indicators from server state | ADR-007 |
| Backend | FastAPI service + Postgres + MQTT broker; owns every rule | ADR-004 |
| Driver app | Flutter, Android (iOS not blocked) | ADR-006 |
| Operator console | Flutter Web | ADR-006 |

## 3. Default parameters

All values are per-tenant settings (`tenant.settings`), shown here as defaults. Rationale: comparable workplace/residential systems (Wayleadr, Parkable, Gable, Awaio, checked 15 Nov 2026) all use *book ahead → check in on arrival → auto-release no-shows*, with booking windows and daily limits set by the operator; numbers below sit inside that norm and v1 behaviour.

| Parameter | Default | Why | Tag |
|---|---|---|---|
| Check-in grace period | 10 min after the latest of: reservation start, the moment the booking was made ("park now"), the bay becoming occupied. The clock does not run while the driver's bay is blocked or closed by staff | ADR-008, ADR-012, slice 3 | [TUNE] |
| Check-in window opens | 15 min before reservation start, never longer than the gap | Lets early arrivals check in without two drivers having a right to the bay | ADR-012 |
| Maximum advance booking | 7 days | Residential/office users plan a week; comparable systems allow 2–4 weeks for allocations, but a short window keeps no-show churn low for a first lot | [PROPOSED] |
| Time blocks | 15 min; bookings start and end on :00, :15, :30, :45 | Simple choice, fewer unusable leftovers; timers still use exact minutes | ADR-012 |
| Gap between bookings on a bay | 15 min; a building may choose 15, 30, 45 or 60 | Time to warn and move the next driver; saved per booking | ADR-012 |
| Minimum / maximum reservation length | 30 min (ADR-012) / 12 h [PROPOSED] | Below 30 min the grace period dominates; above 12 h is a permit, not a reservation | see cell |
| Active or upcoming reservations per vehicle | 1 | ADR-008: one plate, one active reservation | ADR-008 |
| Upcoming reservations per account | 3 | One per vehicle plus headroom for a household; stops hoarding | [PROPOSED] |
| Cancellation | Free until the grace period ends; after that the reservation is `missed` | Matches auto-release behaviour in comparable systems | [PROPOSED] |
| Extension | Allowed while checked in, in 15-min steps, until the gap before the next reservation, up to the 12 h maximum | ADR-008 `PATCH /reservations`, ADR-012 | ADR-012 |
| Overstay grace | 10 min after `ends_at` | Symmetric with check-in grace | ADR-012 [TUNE] |
| Blocked bay: move the next driver | 5 min before his start, or when he scans | Warns him before he arrives | ADR-012 [TUNE] |
| No new booking on a bay blocked by an overstaying or unbooked car | starts within the next 60 min | The bay may not be empty in time | ADR-012 [TUNE] |
| End-of-booking reminder | 10 min before end | Prevents most overstays | ADR-012 [TUNE] |
| Reminder notification | 30 min before start | v1 had reminders; 30 min is enough to leave | [PROPOSED] |
| Sensor hysteresis | occupied below 60 cm, free above 90 cm | Glossary example; depends on mounting | [TUNE] |
| Sensor hold time (debounce) | 3 s | Filters a person walking through | [TUNE] |
| Bay counts as emptied | 30 s between "empty" and the next "car" | A shorter gap is a blink of the sensor: still the same car | slice 3 [TUNE] |
| A state set by staff ends after | 60 min, if staff choose no time | A forgotten sign must not stay for days | slice 3 (O-5) |
| The app asks "is it yours?" | 2 min after a car came into the driver's bay without a check-in | Sooner, it would disturb every driver who is just walking to the QR code (milestone 2) | slice 3 [TUNE] |
| Heartbeat interval | 15 s | ADR-007 | ADR-007 |
| Server marks bay `unknown` | 60 s without heartbeat | ADR-008 | [TUNE] |
| Indicator shows local "unknown" | 30 s without broker contact | ADR-007 | [TUNE] |
| Offline buffer on sensor node | last 50 state changes | ADR-007 | [TUNE] |
| Retention | see §5.3 | ADR-008 | — |

## 4. Functional requirements

### 4.1 Accounts and vehicles (ACC) ← ADR-005, ADR-008

- **FR-ACC-01** The driver app shall let a person sign up and sign in through the identity provider (Supabase Auth); the system shall never store or handle passwords itself.
- **FR-ACC-02** When a user signs in for the first time, the system shall create an `app_user` row mirroring the identity-provider id and email.
- **FR-ACC-03** The driver app shall let a driver add, edit and remove vehicles; each vehicle shall have a plate (required), kind (car/motorcycle) and optional colour.
- **FR-ACC-04** The system shall store plates normalised (uppercase, spaces and hyphens removed) and shall reject a plate already registered to another active vehicle.
- **FR-ACC-05** The driver app shall let a driver delete their own account; when a driver deletes their account, the system shall purge their personal data within 30 days and anonymise, not delete, their past reservations (statistics stay honest).
- **FR-ACC-06** The system shall decide what a user may do from roles stored in its own database (`tenant_operator`), never from a flag sent by a client. (v1 `isAdmin` retired.)
- **FR-ACC-07** When a staff member is removed from a tenant, the system shall refuse their next request, not wait for their token to expire.

### 4.2 Reservations (RES) ← ADR-003, ADR-008

- **FR-RES-01** The driver app shall show the live state of every active bay in the lot before a driver reserves.
- **FR-RES-02** When a driver submits a reservation, the system shall accept it only if: the bay is active; start and end fall on 15-minute blocks; the window plus its gap does not overlap another reservation plus its gap on that bay; the bay is not blocked by an overstaying or unbooked car when the start is within the next 60 min; the vehicle has no other active or upcoming reservation; the account has fewer than the maximum upcoming reservations; and the window respects §3 limits. If any check fails, then the API shall return a problem-details error naming the failed rule.
- **FR-RES-03** When a reservation's check-in window opens and the bay is empty, the system shall set the bay to `reserved_empty`.
- **FR-RES-04** When the grace period after a reservation start passes with neither a car nor a check-in by QR code or staff, the system shall mark the reservation `missed` and the bay `free` (auto-release). A tap ("I'm here") without a car does not keep the bay. Nothing is marked `missed` while the bay is `unknown` or closed by staff. A driver who was `occupied_verified` once keeps the bay until the reservation ends. If a car came into the bay for this reservation but nobody checked in, the bay is released in the same way, but the reservation is saved as "not confirmed" instead of `missed` (slice 6; Matthew, 29 Dec 2026).
- **FR-RES-05** The driver app shall let a driver cancel an upcoming reservation at any time before the grace period ends.
- **FR-RES-06** While checked in, the driver app shall let the driver extend the reservation in 15-minute steps, up to the gap before the next reservation on that bay and within the maximum length.
- **FR-RES-07** When a reservation ends and the driver has checked out or the sensor reads empty, the system shall mark it `completed`.
- **FR-RES-08** When a reservation's `ends_at` plus overstay grace passes and its car is still in the bay, the system shall keep the bay `occupied_verified`, set its `overstay` flag, notify the driver and alert the operator. The flag clears when the bay is empty. ← ADR-012
- **FR-RES-10** When a driver books a bay for now, the system shall start the reservation at the current 15-minute block and count the check-in grace from the moment of booking.
- **FR-RES-11** When a driver checks out early or a reservation becomes `missed` or `cancelled`, the system shall end that reservation's gap at once.
- **FR-RES-12** When the next reservation starts in 5 min, or its driver scans at the bay, and the bay has not been empty since the previous reservation, the system shall move the next reservation once to the best suitable bay, hold that bay, and tell the driver. Suitable: same kind, empty, sensor online, free for the whole reservation plus the gap.
- **FR-RES-13** The system shall sort suitable bays by the driver's setting: near the same access point (default), same floor, or closest to the booked bay.
- **FR-RES-14** If the bay was seen empty and a new car is in it, then the app shall ask the driver whether it is his before any move. If the sensor is offline, then the system shall not move him automatically.
- **FR-RES-15** If no suitable bay exists, or the new bay is blocked too, then the system shall alert the operator and let the driver wait or cancel without a `missed` mark.
- **FR-RES-16** When a driver answers that the car in her bay is not hers, the system shall hold the best suitable bay (FR-RES-12, FR-RES-13) for her until her reservation ends, also in the middle of a reservation, and tell her which one; she keeps it even if her old bay becomes free. If there is none, the alert to staff shall say that she has no other bay, the app shall tell her so, and FR-RES-15 applies. (Milestone 2; Matthew, 29 Dec 2026)
- **FR-RES-09** The driver app shall show the driver's active reservation, upcoming reservations and history for the retention period.

### 4.3 Check-in and check-out (CHK) ← ADR-002 rung 1, ADR-008

- **FR-CHK-01** Each bay shall carry a printed QR code encoding its bay id; the driver app shall check a driver in by scanning it or by tapping "I'm here" on the active reservation.
- **FR-CHK-02** The system shall accept a check-in only from the opening of the check-in window (15 min before start, or the moment of booking if that is later) until the reservation is over: ended, checked out, cancelled or `missed`. A `missed` reservation stays `missed`.
- **FR-CHK-03** When a check-in arrives for the bay of the driver's own reservation, the sensor has seen the bay emptied (§3) since the previous driver's car, and it now reads occupied, the system shall set the bay to `occupied_verified` (either order of the two events). A check-in belongs to one car: once the bay was emptied, the driver checks in again. A staff check-in counts for the car that is there, whatever the sensor saw before. A car that arrives after the reservation ended does not belong to it.
- **FR-CHK-04** When a check-in arrives whose reservation is for a different bay than the one scanned, the system shall tell the driver which bay is theirs; only if an unknown car is there shall it also set that bay to `wrong_bay` and flag the operator. A car whose driver checked in for this bay is not unknown; on a reserved bay, that driver's grace period runs out first.
- **FR-CHK-05** The driver app shall let a checked-in driver check out; when a driver checks out, the system shall end the reservation and recompute the bay state from the sensor.
- **FR-CHK-06** The system shall record every check-in and check-out with method (`qr`, `app`, `staff`) and time.
- **FR-CHK-07** When a car comes into a bay during a driver's reservation and she has not checked in 2 min later (§3), the driver app shall ask her "A car just parked in B2. Is it yours?", as a push message and on its main screen. This also holds when she was parked before and drove away. "Yes" counts as "I'm here". On "No" the system shall at once set the bay to `occupied_unverified`, alert staff without waiting for the grace period, and look for another bay for her (FR-RES-16). Without an answer, staff are alerted when the grace period ends, as always. While the car is there, she can change her answer. It uses no phone location (NFR-PRV-03). (Milestone 2; Matthew, 29 Dec 2026)
- **FR-CHK-08** When a driver scans at her bay while staff are already alerted about an unknown car there, the app shall ask "Is this your car?" before the scan counts; "No" works as in FR-CHK-07. (Milestone 2; Matthew, 29 Dec 2026)

### 4.4 Occupancy detection and bay state (OCC) ← ADR-001, ADR-007, ADR-008

- **FR-OCC-01** The sensor node shall measure each connected bay at least once per second and apply hysteresis and hold time (§3) before deciding occupied/free.
- **FR-OCC-02** When a bay's debounced reading changes, the sensor node shall publish an occupancy message carrying channel, occupied flag, distance and device timestamp. Raw readings, not bay states — the server maps channel to bay.
- **FR-OCC-03** When the backend receives an occupancy message, it shall append an `occupancy_event` with `source=sensor` and recompute that bay's `bay_state`.
- **FR-OCC-04** The system shall hold each bay in exactly one of: `free`, `reserved_empty`, `occupied_verified`, `occupied_unverified`, `wrong_bay`, `unknown`, as the bay rules in [`specs/m1-03-state-machine/SPEC.md`](specs/m1-03-state-machine/SPEC.md) §3 say. They extend the transitions in ADR-008 Part 2.
- **FR-OCC-05** When sources disagree (sensor vs reservation vs manual), the system shall let the sensor decide presence. A state set by staff shall stand until its end time (§3), until staff end it, or until staff set another one. A manual `free` means "no car is here": it ends at once when a car arrives, when a sensor that was restarted says "car", or when a driver scans at the bay or is checked in by staff, the reservation rules go on underneath it, and it does not hide a silent sensor (`unknown`).
- **FR-OCC-06** When a bay's device sends no heartbeat for the `unknown` threshold, the system shall set that bay to `unknown` and remember the previous state.
- **FR-OCC-07** When heartbeats resume and a fresh reading arrives, the system shall recompute the bay state from current inputs.
- **FR-OCC-08** The system shall be able to rebuild every `bay_state` row from `occupancy_event`, `reservation`, `check_in` and the heartbeat times of the device (the last one, and the silences) alone; this is the acceptance test for the state machine.
- **FR-OCC-09** The system shall push every bay-state change to connected clients over WebSocket within 1 s of the triggering event under normal conditions.

### 4.5 Indicators (IND) ← ADR-007, ADR-008

- **FR-IND-01** The indicator node shall show server-published bay states only; it shall never derive a colour from a local sensor.
- **FR-IND-02** The indicator node shall display: green = `free`, amber = `reserved_empty`, red = `occupied_verified`, red with a distinct pattern = `occupied_unverified` and `wrong_bay`, blue/"offline" pattern = `unknown`. Exact patterns are a hardware-spec item. **[OPEN]**: whether the two red patterns are distinguishable to a driver or operator-only.
- **FR-IND-03** While the indicator has had no broker contact for 30 s, it shall show the "unknown" pattern rather than the last colour.
- **FR-IND-04** When an indicator node boots or reconnects, it shall subscribe to retained bay-state messages and show correct states within 5 s of connecting.
- **FR-IND-05** The indicator node shall cap brightness and LED count so that the total draw stays within the power budget in the hardware spec.

### 4.6 Devices and firmware (DEV) ← ADR-005, ADR-007

- **FR-DEV-01** Every device shall have its own id and secret, issued by the backend and shown once; the backend shall store only a hash.
- **FR-DEV-02** The device shall connect to the broker over TLS with server-certificate verification on, and shall publish and subscribe only under its own `lots/{lot}/devices/{device}/` topics plus the lot's `bays/+/state` topic (indicator role).
- **FR-DEV-03** If a device presents a wrong credential or publishes outside its ACL, then the broker shall refuse, and the backend shall record a status event when it can observe it.
- **FR-DEV-04** When a device boots with no configuration, it shall open a captive portal (or accept serial commands) to receive Wi-Fi credentials, lot id, device id and secret, and store them in NVS. No credential shall exist in source code.
- **FR-DEV-05** When the reset button is held for 10 s, the device shall wipe its configuration.
- **FR-DEV-06** The device shall send a heartbeat every 15 s with firmware version, uptime, RSSI and free heap.
- **FR-DEV-07** While the network or broker is unreachable, the sensor node shall keep sampling and buffer the last 50 state changes with timestamps; when connectivity returns, it shall publish them in order and send `status: reconnected`.
- **FR-DEV-08** The device shall reboot via hardware watchdog if the firmware hangs for 30 s.
- **FR-DEV-09** The firmware shall ship with two OTA partitions and a manually triggered signed-URL update; the heartbeat shall report the running version. Automated rollout is out of v2.0.
- **FR-DEV-10** The firmware shall build in a simulated-sensor mode that replays a scripted sequence, so the full chain can be tested without hardware.
- **FR-DEV-11** The operator console shall let an owner provision a device, rotate its secret, see its last heartbeat and status, and map channels to bays.

### 4.7 Operator console (OPS) ← ADR-003, ADR-005, ADR-006, ADR-008

- **FR-OPS-01** The operator console shall require sign-in through the identity provider and shall show only the tenants where the user has an operator role.
- **FR-OPS-02** The owner shall be able to create and edit lots and bays (label, kind, floor, nearest access point, position on a simple map, active/inactive) — nothing about bays lives in code.
- **FR-OPS-03** The console shall show a live board of all bays with their six states, updating over WebSocket without page reload.
- **FR-OPS-04** Staff shall be able to override a bay to any state; when they do, the system shall append an `occupancy_event` with `source=manual` and an audit-log entry. If a driver is parked in the bay and checked in, the system shall refuse at first and ask staff, with the name of the bay and the driver, whether they have looked at the bay; until they confirm, nothing changes. (Slice 7 for the API, milestone 4 for the question on the screen; Matthew, 29 Dec 2026)
- **FR-OPS-05** Staff shall be able to list all reservations for the lot and cancel, extend or reassign a reservation to another free bay; each action shall be audit-logged and notify the driver.
- **FR-OPS-06** Staff shall be able to check a driver in on their behalf (`method=staff`).
- **FR-OPS-07** The owner shall be able to invite staff by email; when the invitee accepts a valid, unexpired token after signing in, the system shall create their operator role (`tenant_operator` row). Owners shall not be able to grant platform admin.
- **FR-OPS-08** The owner shall be able to remove staff and transfer ownership.
- **FR-OPS-09** The console shall show the audit log (who, what, when, before/after) filterable by date and actor; the log shall be written by the backend only.
- **FR-OPS-10** The console shall show device status (online/offline, last heartbeat, firmware version, RSSI) and list bays currently `unknown`.
- **FR-OPS-11** The console shall show basic statistics: occupancy per hour and per day, no-show (`missed`) rate, unverified rate, for a chosen date range.
- **FR-OPS-12** The owner shall be able to edit the tenant settings in §3 and the retention periods in §5.3, within the legal maxima.
- **FR-OPS-13** A driver shall be able to report a problem with a bay ("someone is in my spot", "sensor seems wrong") from the app; the report shall appear on the console as a flag with the bay state at that moment. *("My bay is taken", ADR-012.)*

### 4.8 Notifications (NTF) ← ADR-003, ADR-006

- **FR-NTF-01** The driver app shall notify the driver 30 min before a reservation starts and 10 min before it ends (local notifications).
- **FR-NTF-02** When a reservation is marked `missed`, cancelled by staff, reassigned, or flagged for overstay, the system shall record a notification, send it as a push message (FCM, delivery only), and show it on the app's main screen, because push can be off or late.
- **FR-NTF-03** The console shall show an operator alert within 5 s, once per cause, when: an unknown car stands in a reserved bay (after the grace period, 5 min before the start if it was there first, or at once when the driver says that it is not hers, FR-CHK-07); a driver is in the wrong bay; a driver stays too long; a driver checked in at the bay but the sensor saw no car in time; staff close a bay that somebody booked; or a device goes `unknown`. An unknown car on a bay that nobody booked gives no alert. **[OPEN]**: whether operators also get email alerts in v2.0.

### 4.9 Access-control event interface (ACX) ← ADR-002, ADR-003

- **FR-ACX-01** The system shall accept and store `access_event` records (lot, point, plate read, matched vehicle if any, source, time, confidence) through a documented API, even though no camera or gate is attached in v2.0.
- **FR-ACX-02** The system shall not change any bay state from an access event in v2.0; access events are stored for the future CV track only.

### 4.10 Platform (PLT) ← ADR-004, ADR-005

- **FR-PLT-01** The platform admin shall be able to create a tenant and its first owner.
- **FR-PLT-02** Every tenant-owned row shall carry `tenant_id`; no query shall return rows across tenants.
- **FR-PLT-03** The API shall be versioned (`/v1`); breaking changes shall bump the version rather than change existing fields.

## 5. Non-functional requirements

### 5.1 Portability ← ADR-004 (hard requirement)
- **NFR-POR-01** The backend shall run from one `docker-compose.yml` on a laptop with no cloud account (Postgres + Mosquitto + API).
- **NFR-POR-02** Moving the backend from the free container host to a VPS or another cloud shall require configuration changes only, no code changes.
- **NFR-POR-03** The system shall use only standard interfaces between parts: SQL (Postgres), HTTP/JSON (REST), WebSocket, MQTT 3.1.1/5, JWT. No vendor-specific database features that Postgres elsewhere lacks.
- **NFR-POR-04** The identity provider shall be replaceable: the backend shall verify standard JWTs and keep roles in its own database; user export shall be tested once before a real deployment.

### 5.2 Security ← ADR-005
- **NFR-SEC-01** No secret shall be committed to the repository; `.env.example` holds names only; real values live in the host's secret store.
- **NFR-SEC-02** Every API endpoint shall declare the role it requires and pass through one authorization check; an endpoint without one shall fail CI.
- **NFR-SEC-03** If a request carries no token, an expired token or a token with an invalid signature, then the API shall respond 401; if the role is insufficient, 403.
- **NFR-SEC-04** Device secrets and invite tokens shall be stored hashed; invite tokens shall expire (default 7 days) and be single-use.
- **NFR-SEC-05** All transport shall be TLS: HTTPS for apps, MQTTS (8883) for devices, with certificate verification on in firmware.
- **NFR-SEC-06** CI shall run dependency vulnerability scanning on every PR for backend, app and firmware.
- **NFR-SEC-07** Operator MFA is **not** in v2.0; it shall be enabled before any real deployment (pre-deployment checklist).
- **NFR-SEC-08** The system shall rate-limit authentication-adjacent and write endpoints (defaults set in architecture doc).

### 5.3 Privacy and data retention ← ADR-002, ADR-008; Indonesian PDP Law (UU 27/2022, implementing regulation GR 33/2026 in force 16 Jan 2027)
Verified 15 Nov 2026: the PDP Law sets no fixed retention periods; the controller must define a retention policy per data type, disclose it when collecting data, delete at expiry or on the subject's request, and notify breaches within 3 × 24 hours. Our defaults therefore stand; they must appear in the privacy notice.

| Data | Retention default | Then |
|---|---|---|
| Raw `occupancy_event`, `access_event` | 90 days | aggregated to hourly stats, kept indefinitely |
| Driver's own reservation/check-in history | 12 months | deleted |
| Operator view of per-driver records | 90 days | aggregate only |
| Plate reads with no registered vehicle | 7 days | deleted |
| Audit log | 24 months [PROPOSED] | deleted |
| Account deletion | purge personal data ≤ 30 days | reservations anonymised |
| Per-tenant override | within legal limits | stored in `tenant.settings` |

- **NFR-PRV-01** The system shall run a scheduled retention job daily that enforces the table above and logs what it deleted (counts only).
- **NFR-PRV-02** The driver app shall present a plain-language privacy notice at sign-up stating what is collected (email, name, plates, reservation times), why, how long it is kept, and how to delete the account; consent shall be recorded with a timestamp.
- **NFR-PRV-03** The system shall collect no location data from phones and no images in v2.0.
- **NFR-PRV-04** Operators shall see a driver's plate and name only in the context of a reservation, override or dispute, and every such view of per-driver history shall be audit-logged. **[OPEN]**: whether staff (not owner) may see plates at all.
- **NFR-PRV-05** If a personal-data breach is detected, then the operator and affected drivers shall be notifiable within 72 h; the runbook for this is a pre-deployment item.
- **NFR-PRV-06** Before any real deployment, the retention table shall be re-checked against GR 33/2026 (in force 16 Jan 2027).

### 5.4 Offline and resilience ← ADR-007, ADR-008
- **NFR-OFF-01** A stale colour is worse than an honest "unknown": no indicator shall show a state older than the thresholds in §3.
- **NFR-OFF-02** When connectivity returns after an outage of up to 24 h, the system shall end up in the same bay states it would have reached without the outage, for the buffered events (50 per node) — tested by replay.
- **NFR-OFF-03** When the backend restarts, no device shall need manual intervention to reconnect; devices shall reconnect with exponential backoff (1 s → 60 s).
- **NFR-OFF-04** The backend shall survive broker restarts and database reconnects without losing retained bay states.

### 5.5 Availability and performance ← ADR-003, ADR-004
- **NFR-PRF-01** Sensor change → indicator update ≤ 2 s end to end on the bench; sensor change → app/console update ≤ 1 s after the backend processes it.
- **NFR-PRF-02** The system shall handle one lot of 50 bays and 10 nodes at ≤ 10% CPU of the smallest free container tier (sizing check in the architecture doc).
- **NFR-PRF-03** Free-tier sleep or cold start is acceptable for the bench lot only; a real deployment requires a host that does not sleep (pre-deployment checklist).
- **NFR-PRF-04** Target availability for a real deployment: 99% monthly, excluding planned maintenance — stated so the bench run has a number to measure against.

### 5.6 Observability and operations ← ADR-003, ADR-004
- **NFR-OBS-01** The backend shall expose a health endpoint (DB, broker, last event age) and structured logs with request ids.
- **NFR-OBS-02** When a device is offline for more than 10 min, or the API error rate exceeds 5% over 5 min, the system shall raise an alert a human actually receives (channel **[OPEN]**: email vs chat webhook).
- **NFR-OBS-03** Database backups shall run daily; a restore shall be rehearsed once before the 14-day bench run (ADR-004 non-negotiable).

### 5.7 Testability and quality ← ADR-003, ADR-004, ADR-007
- **NFR-TST-01** Every transition row in ADR-008 Part 2 shall have a unit test; every rule in §4.2 shall have a test; CI shall block merge on red.
- **NFR-TST-02** Firmware logic (hysteresis, buffer order, payload builders, config parsing) shall have host unit tests that run in CI without hardware.
- **NFR-TST-03** A contract test shall replay recorded MQTT payloads and REST calls against the backend; the generated Dart client shall be regenerated in CI and fail on diff.
- **NFR-TST-04** A hardware-in-the-loop checklist shall be executed in Bandung before the 14-day run.

### 5.8 Cost ← ADR-003, ADR-004
- **NFR-CST-01** The bench lot shall run at Rp 0/month on free tiers (Postgres, container host, broker, IdP, console hosting), with limits recorded in the architecture doc and re-verified at setup.
- **NFR-CST-02** The architecture doc shall estimate the monthly cost of a real deployment (VPS or small paid tiers) so the move is planned, not discovered.

### 5.9 Maintainability ← ADR-009
- **NFR-MNT-01** Bays, lots, devices and all tunable numbers shall be data, never constants in code.
- **NFR-MNT-02** `docs/` shall be current at every milestone end (ADR-003 definition of done); CLAUDE.md pruned at the same time.

## 6. Out of scope for v2.0 ← ADR-003
Gate/barrier hardware (interface only); payments and billing; entrance ALPR and any camera; iOS build; multi-tenant self-signup and tenant management UI; public marketing site; waitlists and general dynamic reallocation (only a blocked bay triggers a move, ADR-012); motorcycle bays unless the sensor bench test passes. Each has a named future ADR or track.

## 7. Open items

| # | Item | Where it is decided |
|---|---|---|
| O-1 | Are `occupied_unverified` and `wrong_bay` patterns driver-visible or operator-only? (FR-IND-02) | Hardware spec |
| O-2 | Operator email alerts in v2.0? (FR-NTF-03) | Architecture doc |
| O-3 | May staff (not owner) see plates? (NFR-PRV-04) | Matthew, now or at auth build |
| O-4 | Alert channel: email vs chat webhook (NFR-OBS-02) | Architecture doc |
| O-7 | Remaining §3 [PROPOSED] numbers (7 days ahead, 12 h, 3 upcoming, cancellation, 30-min reminder). Decide before slice 6 | Matthew confirms; [TUNE] values re-set after the bench run |
| O-8 | Exact sensor and board variant | Bandung bench test (ADR-001, ADR-007) |

## 8. Traceability summary

| ADR | Requirements |
|---|---|
| 001 | OCC-01…05 |
| 002 | CHK-01…06, ACX-01…02, OPS-13 |
| 003 | RES-*, OPS-*, NTF-*, §6, PRF, OBS, TST, CST |
| 004 | POR-*, OBS-*, CST-*, PLT-03 |
| 005 | ACC-01…07, DEV-01…03, OPS-01/07/08, SEC-* |
| 006 | ACC-01, RES-01/09, NTF-01 |
| 007 | OCC-01/02, IND-*, DEV-04…10, OFF-* |
| 008 | RES-02…08, OCC-03…09, PRV-*, PLT-02 |
| 009 | MNT-* |
