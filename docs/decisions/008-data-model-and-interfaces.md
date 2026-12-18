# ADR-008 — Data model, bay state machine and interface contracts

**Status:** ACCEPTED — 14 Nov 2026 (model, state machine, contracts and retention defaults accepted as proposed; Firebase test data not migrated; 10-minute grace as a per-tenant default)
**Date:** 14 Nov 2026
**Deciders:** Matthew (decision), Claude (options and recommendation)
**Related:** ADR-001 (`source`), ADR-002 (validation ladder, access events), ADR-003 (scope M), ADR-004 (Postgres, MQTT, WebSocket), ADR-005 (tenant/membership/device identity), ADR-007 (topics, heartbeat)

## Terms used in this card (also in glossary.md)

- **Entity / table** — one kind of thing we store (a bay, a vehicle). One table per entity, one row per instance.
- **Primary key (PK)** — the column that uniquely identifies a row. **Foreign key (FK)** — a column that must match a PK in another table; the database refuses rows that point at nothing.
- **Event table vs state table** — an event table is append-only history ("sensor said occupied at 08:03"); a state table holds the current answer ("bay B3 is occupied_verified now"). Keeping both is the standard pattern: history for audit and analytics, state for fast reads.
- **State machine** — a fixed set of states and the allowed transitions between them, with the rule for each transition.
- **Topic (MQTT)** — a named channel like `lots/L1/devices/D7/occupancy`. `+` matches one level, `#` matches the rest.
- **OpenAPI** — a machine-readable description of a REST API; FastAPI generates it automatically and client code can be generated from it.

## Context

v1 stored everything as nested JSON in Firebase RTDB: `users/{uid}`, `parkingSlots/{slotId}` (with `isAvailable`, `reservedBy`, nested `upcomingReservations`), `reservations/{uid}/{id}`, `upcomingReservations/{id}`, `history/{uid}/{id}`. Slot ids were hard-coded (`slot_A1…B7`). There was no notion of lot, tenant, device, vehicle or event. v2 moves to Postgres with the server owning the rules; this card fixes the shape that every later component builds against. Provisional positions carried in from discovery: plate as a vehicle attribute (not identity); retention defaults.

## Part 1 — Entities (relational model)

Conventions: UUIDv7 primary keys; all timestamps `timestamptz` in UTC; `created_at`/`updated_at` on every table; soft delete only where retention requires it (users, vehicles); every tenant-owned row carries `tenant_id` so a second building needs no schema change.

| Table | Purpose | Key columns |
|---|---|---|
| `tenant` | One operator / building | `id`, `name`, `settings` (retention overrides, check-in grace minutes) |
| `lot` | A parking area belonging to a tenant | `id`, `tenant_id` FK, `name`, `timezone`, `layout` (JSON for the map) |
| `bay` | A parking space in a lot | `id`, `lot_id` FK, `label` (e.g. "B3"), `kind` (car/motorcycle/disabled), `position` (x, y for map), `is_active` |
| `device` | An ESP32 node | `id`, `tenant_id` FK, `lot_id` FK, `role` (sensor/indicator/both), `secret_hash`, `firmware_version`, `last_heartbeat_at`, `status` |
| `device_bay` | Which sensor channel watches which bay; which indicator segment shows which bay | `device_id` FK, `bay_id` FK, `channel` (int), `function` (sense/indicate) |
| `app_user` | Mirror of the IdP user | `id` (= IdP user id), `email`, `display_name`, `is_platform_admin`, `deleted_at` |
| `membership` | Operator roles per tenant | `user_id` FK, `tenant_id` FK, `role` (owner/staff) — PK is (user, tenant) |
| `invite` | Pending staff invite | `id`, `tenant_id`, `email`, `role`, `token_hash`, `expires_at`, `accepted_at` |
| `vehicle` | A driver's vehicle | `id`, `owner_user_id` FK, `plate` (**unique, normalised**), `colour` (optional), `kind`, `deleted_at` |
| `reservation` | A booking of one bay by one vehicle for a window | `id`, `bay_id` FK, `vehicle_id` FK, `user_id` FK, `starts_at`, `ends_at`, `status` (pending/active/completed/cancelled/missed/expired) |
| `check_in` | A QR/app check-in or check-out | `id`, `reservation_id` FK, `bay_id` FK, `kind` (in/out), `at`, `method` (qr/app/staff) |
| `occupancy_event` | Append-only: something claimed a bay changed | `id`, `bay_id` FK, `occupied` bool, `source` (sensor/camera/manual/reservation), `device_id` FK nullable, `actor_user_id` nullable, `device_ts`, `received_at`, `payload` JSON |
| `bay_state` | Current state per bay (one row per bay) | `bay_id` PK/FK, `state` (see Part 2), `occupied`, `reservation_id` nullable, `since`, `source`, `confidence` |
| `access_event` | Entry/exit chokepoint events (ADR-002 rung 2, barrier later) | `id`, `lot_id`, `point` (entry/exit name), `plate_read`, `vehicle_id` nullable, `source` (camera/manual/gate), `at`, `confidence` |
| `audit_log` | Operator actions | `id`, `tenant_id`, `actor_user_id`, `action`, `target_type`, `target_id`, `before` JSON, `after` JSON, `at` |
| `notification` | Scheduled/sent driver notifications | `id`, `user_id`, `reservation_id`, `kind`, `due_at`, `sent_at`, `channel` (local/push) |

Decisions embedded here (confirming provisional positions):
- **Plate is an attribute of `vehicle`**, unique within the table after normalisation (uppercase, no spaces). One account, many vehicles; one vehicle, one active reservation at a time (enforced by the server, not by the plate being an id).
- **Bays, lots and devices are data, not code.** Nothing like `slot_B1` lives in source.
- **`bay_state` is derived**; it can always be rebuilt from `occupancy_event` + `reservation` + `check_in`. That is the test for whether the state machine is correct.

## Part 2 — Bay state machine

| State | Meaning | Indicator |
|---|---|---|
| `free` | No vehicle, no active reservation | green |
| `reserved_empty` | Active reservation window, sensor says empty | amber/orange (or a reserved pattern) |
| `occupied_verified` | Sensor says occupied **and** a check-in for this bay's reservation exists | red |
| `occupied_unverified` | Sensor says occupied; no reservation, or reservation but no check-in within grace period | red + distinct pattern (operator attention) |
| `wrong_bay` | Occupied, and the check-in that arrived belongs to a reservation for a *different* bay | red + distinct pattern |
| `unknown` | Sensor for this bay offline longer than the threshold | blue / "offline" pattern |

Transitions (the server's rules; each is a unit test):

| From | Event | To |
|---|---|---|
| `free` | reservation window starts | `reserved_empty` |
| `free` | sensor occupied, no reservation | `occupied_unverified` |
| `reserved_empty` | sensor occupied + check-in for this reservation (either order, within grace) | `occupied_verified` |
| `reserved_empty` | sensor occupied, no check-in after grace (default 10 min) | `occupied_unverified` |
| `reserved_empty` | window start + grace passes with no occupancy and no check-in | reservation → `missed`; bay → `free` |
| `occupied_unverified` | matching check-in arrives | `occupied_verified` |
| `occupied_unverified` | check-in arrives for a reservation on another bay | `wrong_bay` |
| any occupied | sensor clear (debounced) | `free` or `reserved_empty` depending on active reservation |
| any | staff override | the chosen state, `source=manual`, audit logged |
| any | device heartbeat missing > threshold | `unknown` (previous state remembered) |
| `unknown` | heartbeat resumes + fresh sensor reading | recomputed from inputs |

## Part 3 — Device ↔ broker contract (MQTT)

Topics (tenant is implicit in broker credentials; lot and device are explicit):

| Topic | Direction | QoS | Retained | Payload (JSON) |
|---|---|---|---|---|
| `lots/{lot}/devices/{device}/occupancy` | device → server | 1 | no | `{ "ch": 2, "occupied": true, "dist_cm": 48, "ts": 1731570000 }` |
| `lots/{lot}/devices/{device}/heartbeat` | device → server | 0 | no | `{ "fw": "0.3.1", "uptime_s": 86400, "rssi": -61, "heap": 148000, "ts": … }` |
| `lots/{lot}/devices/{device}/status` | device → server | 1 | no | `{ "event": "boot" \| "reconnected" \| "config_error", "detail": "…" }` |
| `lots/{lot}/bays/{bay}/state` | server → indicators | 1 | **yes** | `{ "state": "occupied_verified", "since": …, "v": 3 }` |
| `lots/{lot}/devices/{device}/cmd` | server → device | 1 | no | `{ "cmd": "identify" \| "reboot" \| "set_config" \| "ota", "args": {…} }` |

Rules: device publishes raw channel readings, never bay states; the server maps `(device, ch)` → `bay` via `device_bay`. Retained `state` messages let a rebooting indicator show correct colours immediately. All payloads carry a schema version field when they change shape.

## Part 4 — App ↔ backend contract (REST + WebSocket)

Base: `https://api.…/v1`, JSON, JWT bearer from Supabase Auth, errors as RFC 9457 problem details. Resources (roles in brackets):

- `GET /me`, `DELETE /me` [driver] — profile, self-service account deletion
- `GET/POST /vehicles`, `PATCH/DELETE /vehicles/{id}` [driver]
- `GET /lots/{lot}/bays` [any authenticated] — bays with current state
- `POST /reservations`, `GET /reservations?mine`, `PATCH /reservations/{id}` (extend/cancel) [driver]
- `POST /check-ins` [driver] — body: `reservation_id`, `bay_id` (from QR), `kind`
- `GET /lots/{lot}/occupancy/stream` — **WebSocket**; server pushes `bay_state` changes and device status
- Operator: `GET/POST/PATCH /lots`, `/bays`, `/devices` (+ `POST /devices/{id}/rotate-secret`), `GET /reservations` (lot-wide), `POST /bays/{id}/override`, `GET/POST /invites`, `GET /audit`, `GET /stats/occupancy?from&to` [owner/staff as per RBAC table]
- Platform admin: `POST /tenants` [platform_admin]

The OpenAPI document generated by FastAPI is the contract; the Dart client is generated from it and checked into `apps/.../lib/shared/api/`. Breaking changes bump `/v1` → `/v2`.

## Part 5 — Retention and privacy (confirming provisional defaults)

| Data | Default retention | Notes |
|---|---|---|
| `occupancy_event`, `access_event` raw | 90 days | then aggregated into hourly occupancy stats, kept indefinitely |
| Driver reservation/check-in history visible to the driver | 12 months | then deleted |
| Operator view of per-driver records | 90 days | disputes/enforcement; aggregate forever |
| Plate reads of unregistered vehicles (`access_event.plate_read` with no `vehicle_id`) | 7 days | PDP: no basis to keep longer |
| Account deletion | ≤ 30 days to purge personal data | reservations anonymised, not deleted, to keep stats honest |
| Per-tenant override | allowed within legal maxima | stored in `tenant.settings` |

To verify before the requirements doc is final: Indonesian PDP Law retention expectations and any sector guidance for parking operators.

## Sub-decisions (low-stakes, delegated unless Matthew objects)
- UUIDv7 ids; `timestamptz` UTC everywhere; lot timezone used only for display.
- Migrations with Alembic; schema in SQL under version control.
- Plate normalisation rule: uppercase, strip spaces and hyphens; store original for display.
- Grace period default 10 minutes; **server** marks a bay `unknown` after 60 s without its device's heartbeat; the **indicator** shows its own local "unknown" after 30 s without broker contact (ADR-007) — two different timers for two different failures. All per-tenant settings.

## Consequences
- `docs/interfaces.md` is generated from this card and the OpenAPI output; it is the single source of truth for firmware, backend and app.
- Test plan: one unit test per transition row in Part 2; contract tests that replay recorded MQTT payloads; a "rebuild `bay_state` from events" test.
- Hardware spec: `device_bay.channel` is the physical wiring index — the spec must list channel → GPIO → bay.
- Firebase data is not migrated (test data only) — **confirm**.

## Decision

Accepted as proposed. Confirmed: **Firebase v1 data is not migrated** (test data only); plate is a `vehicle` attribute; retention defaults stand pending PDP verification; 10-minute check-in grace is the per-tenant default.

Matthew's standing note, recorded here because this card is the one most likely to change: **every decision is provisional until superseded.** Changes arrive as new ADRs that name what they supersede; accepted ADRs are not edited.

Clarification recorded: *verified* means the server holds evidence that the vehicle in the bay is the one that reserved it — in v2.0 that evidence is a check-in from the reserving driver's account for this bay within the grace period. *Unverified* means presence without that evidence; the system flags rather than guesses. Verification is evidence, not proof; the `confidence` field exists so later rungs (entrance ALPR, ADR-002) can strengthen it.

## Rejected options

- **Current-state-only model (no event log):** cheaper, but no audit trail, no statistics, and no way to prove the state machine correct by rebuilding state.
- **Bay ids / lot layout in source code (as v1):** blocks "any lot" and multi-tenant.
- **Plate as account id:** rejected in discovery; shared/changed vehicles, PII in identifiers.
- **Device publishes bay states:** would move rules to the edge; rejected so the server stays the single rule owner.

## Open risks

1. **State machine completeness** — edge cases (reservation extended while occupied; two reservations back to back; overrides expiring) will surface during build. Mitigation: every new case becomes a transition row and a test before code.
2. **Grace period and offline threshold are guesses** — tune on the bench run; per-tenant settings exist for this reason.
3. **Retention defaults unverified against PDP Law** — to-do before the requirements doc is final.
4. **Generated Dart client drift** — CI must regenerate and fail on diff.
5. **Schema migrations on a live free-tier Postgres** — practise a migration + rollback on the bench before the 14-day run.
