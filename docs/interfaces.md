# Smart Parking v2 — Interface Contracts

**Version:** 0.1 draft — 15 Nov 2026 · **2 Jan 2027:** part A for slice M1-04 (start number, stopwatch, `occ`, the topic `server`); no device exists yet, so `v` stays 1
**Status:** In use; changes arrive by pull request (until 22 Dec 2026 this line said "For Matthew's review"). Source: ADR-008 (topics, tables, endpoints), ADR-005 (auth), ADR-007 (device behaviour), `requirements.md`. This file is the human-readable contract. The machine-readable REST contract is **`docs/openapi.yaml`**; when the two disagree, the YAML wins and this file is fixed.

Three interfaces, three formats — each the industry default for its layer:

| Interface | Between | Format | Why this format |
|---|---|---|---|
| A. MQTT | devices ↔ backend | JSON payloads on named topics, documented here with a `v` field | MQTT has no schema standard in wide use (AsyncAPI exists; overkill for 5 topics) |
| B. REST | apps ↔ backend | **OpenAPI 3.1** (`openapi.yaml`) | FastAPI emits it; the Dart client is generated from it; CI diffs it |
| C. WebSocket | apps ↔ backend (live) | Typed JSON messages, documented here | Small, fixed set |

---

## 0. How to read this (explained properly when we build it)

- **Resource** — a kind of thing the API exposes: a reservation, a bay, a vehicle. Each has a URL: `/v1/reservations/{id}`.
- **Method** — what you want to do with it: `GET` read, `POST` create, `PATCH` change part, `DELETE` remove. Same URL, different verb.
- **Status code** — the three-digit answer: `200` ok, `201` created, `204` done with nothing to return, `400` your request is malformed, `401` who are you, `403` you may not, `404` no such thing, `409` conflicts with current state (bay already reserved), `422` the data is well-formed but breaks a rule.
- **Schema** — the exact shape of a JSON object: which fields, which types, which are required. OpenAPI holds them under `components/schemas`.
- **Bearer token** — the JWT from Supabase Auth, sent as `Authorization: Bearer <token>` on every request.
- **Problem details (RFC 9457)** — one error shape for every error: `{type, title, status, detail, code}`. The `code` is ours and stable (`reservation_overlap`); clients switch on it, never on the English text.
- **Versioning** — `/v1` in the URL. Adding a field is not a breaking change; removing or renaming one is, and bumps to `/v2`.
- **Idempotency** — sending the same create twice (phone retried on bad signal) must not create two reservations. The client sends an `Idempotency-Key` header (a random UUID per attempt); the server remembers it for 24 h and replays the first answer.
- **Cursor pagination** — lists return `items` plus `next_cursor`; pass it back to get the next page. Stable even when rows are added meanwhile.

## 1. Conventions (all interfaces)

- Timestamps: ISO 8601 UTC with `Z` in REST/WS (`2026-11-15T09:03:12Z`); **Unix seconds** on MQTT (smaller payloads, easy on the ESP32).
- IDs: UUIDv7 strings. Device ids are short human-typeable strings (`nd-7f3a`) because they are typed into a captive portal.
- Enums are lowercase snake_case strings exactly as in ADR-008: bay states, reservation statuses, sources.
- Every MQTT payload carries `"v": 1` (schema version). Every WS message carries `"type"`. The REST version is the URL prefix.
- Unknown fields are **ignored, never rejected** (lets a newer device talk to an older server).

---

## A. MQTT contract (devices ↔ broker ↔ backend)

### A.1 Connection
- Broker: EMQX Serverless, `mqtts://…:8883`, TLS 1.2+, server certificate verified against the CA bundle compiled into firmware.
- Client id = `device_id`. Username = `device_id`. Password = device secret (shown once at provisioning, stored hashed server-side).
- `clean_session = false`, keep-alive 30 s, QoS as per topic. Last Will: topic `…/status`, payload `{"v":1,"boot_id":"3f9a1c07","event":"lwt","ts":0}` so the server learns of an ungraceful disconnect immediately. It carries the start number of this start, but no `uptime_s`; it is saved and changes no sign.
- ACL (broker-side, ADR-005): a device may publish only under `lots/{lot}/devices/{device_id}/#` and subscribe only to `lots/{lot}/bays/+/state`, `lots/{lot}/server` and `lots/{lot}/devices/{device_id}/cmd`. The backend service credential may do everything under `lots/#`.

### A.2 Topics

| Topic | Dir | QoS | Retained | Who publishes |
|---|---|---|---|---|
| `lots/{lot}/devices/{dev}/occupancy` | dev → srv | 1 | no | sensor role |
| `lots/{lot}/devices/{dev}/heartbeat` | dev → srv | 0 | no | both roles |
| `lots/{lot}/devices/{dev}/status` | dev → srv | 1 | no | both roles |
| `lots/{lot}/bays/{bay}/state` | srv → dev | 1 | **yes** | backend |
| `lots/{lot}/devices/{dev}/cmd` | srv → dev | 1 | no | backend |
| `lots/{lot}/server` | srv → dev | 0 | no | backend |

`{lot}` and `{bay}` are ids, not labels such as "B2".

### A.3 Payloads

The examples of `occupancy`, `heartbeat`, `status`, `state` and `server` are also test files, word for word (`backend/tests/contract/mqtt/`). With the longest values a status is 229 bytes and a heartbeat with 8 channels 200 (without the topic).

**In every message of a device**
- `boot_id`: the start number, text of 1 to 16 characters. Never the same for two starts of one device.
- `uptime_s`: the device's stopwatch, in seconds since its start. It never goes back during one start.
- `ts`: the device's own clock, Unix time, just as the device has it, right or wrong. The server works out the real time with `uptime_s` and only checks it with `ts` (SPEC m1-04 §4.2 item 3).

**occupancy** — one message per *debounced change* per channel (never raw samples):
```json
{"v":1,"boot_id":"3f9a1c07","seq":1042,"ch":2,"occupied":true,"dist_cm":48,"ts":1763197392,"uptime_s":86400}
```
- `ch` 0–7 channel index (hardware spec pin map); `dist_cm` integer, `-1` = no echo/timeout; `ts` and `uptime_s` are those of the moment of the change.
- `seq` starts at 1 at every start and counts only change messages, so the server sees when one is missing. Device + `boot_id` + `seq` names one change: the same one twice counts once.
- Messages that waited in the device while it was offline keep their own `ts`, `uptime_s` and `seq`.
- What a channel sees first after a start is not a change: no message, only `occ` in the heartbeat.

**heartbeat** — every 15 s, and at once after a start or a reconnect, **after** the saved messages:
```json
{"v":1,"boot_id":"3f9a1c07","seq":1042,"occ":[0,1,0,0],"fw":"0.3.1","role":"both","uptime_s":86400,"rssi":-61,"heap":148000,"ip":"192.168.1.42","ts":1763197392}
```
- `seq`: that of the last change message, 0 if there was none.
- `occ`: what every channel sees now, one 0 (empty) or 1 (car) per channel, starting at channel 0. Empty (`[]`) for a device that is only a sign.
- The first heartbeat goes out when every channel has been measured.
- `role` ∈ `sensor | indicator | both`, the same words as in the REST API.

**status** — on events:
```json
{"v":1,"boot_id":"3f9a1c07","event":"boot","detail":"reset_reason=power_on","ts":1763197392,"uptime_s":2}
```
`event` ∈ `boot | reconnected | config_error | ota_result | lwt | sensor_fault | cmd_result`. `detail` free text ≤ 120 chars.

**state** (retained; one per bay; the only thing an indicator ever shows):
```json
{"v":1,"state":"occupied_unverified","since":1763197392,"sv":3}
```
`state` ∈ the six ADR-008 states; `sv` = state version, increments on every change, so an indicator ignores an older retained message arriving after a newer live one.

**server** — "I'm alive, and I can write": every 15 s, and as the answer to `boot` and `reconnected`:
```json
{"v":1,"ts":1763197392}
```
A sign first subscribes to `lots/{lot}/server`, and only then says `boot` or `reconnected`. Otherwise it misses the answer.

**cmd**:
```json
{ "v": 1, "id": "c-0192f3", "cmd": "identify", "args": { "seconds": 10 } }
```
`cmd` ∈ `identify` (blink), `reboot`, `set_config` (`args` = subset of NVS keys: thresholds, hold_ms, brightness_cap ≤ 40), `ota` (`args.url`, `args.sha256`). Device answers on `status` with `event: "cmd_result"`, `detail: "<id>:ok|error:<reason>"`.

### A.4 Rules
1. Devices publish channel readings, never bay states (ADR-008).
2. A device must tolerate any `state` value it does not know (show "unknown" pattern).
3. Payloads stay under 256 bytes; no nested arrays — the ESP32 parses with a fixed ArduinoJson buffer.
4. Backend treats a heartbeat older than 60 s as offline (FR-OCC-06); indicator treats 30 s without broker contact as unknown (FR-IND-03).
5. An indicator shows a colour only when it heard the server in the last 60 s; otherwise "unknown" (blue). After that, or after switching on, only a new `server` message brings the colour back: a retained `state` can be old (SPEC m1-04, D10).

---

## B. REST contract (apps ↔ backend) — summary; full detail in `openapi.yaml`

Base URL `https://api.<host>/v1`. All endpoints require `Authorization: Bearer <JWT>` except `GET /healthz`, which also has no `/v1` prefix (it is `https://api.<host>/healthz`). Role column = minimum role (ADR-005 RBAC); `driver` = any authenticated user; `staff` includes `owner`.

| Method & path | Role | Purpose | Key rules |
|---|---|---|---|
| `GET /healthz` | — | DB/broker/last-event age | NFR-OBS-01 |
| `GET /me` | driver | profile, operator roles | |
| `PATCH /me` | driver | name, `move_preference` | ADR-012 |
| `PUT` · `DELETE /me/push-tokens/{token}` | driver | push messages on this phone | ADR-012 |
| `DELETE /me` | driver | self-service deletion (FR-ACC-05) | 202; purge ≤ 30 d |
| `GET /vehicles` · `POST /vehicles` | driver | own vehicles | plate normalised; 409 `plate_taken` |
| `PATCH /vehicles/{id}` · `DELETE /vehicles/{id}` | driver | | 409 `vehicle_has_active_reservation` |
| `GET /lots/{lot}/bays` | driver | bays with current `bay_state` | tenant-scoped |
| `POST /reservations` | driver | reserve (FR-RES-02) | `Idempotency-Key`; 409 `bay_overlap`, `bay_blocked_now`, 422 `not_on_time_block`, `vehicle_busy`, `too_many_upcoming`, `window_too_short/long`, `too_far_ahead` |
| `GET /reservations?mine=true&status=` | driver | own list | cursor |
| `GET /reservations/{id}` | driver/staff | | |
| `PATCH /reservations/{id}` | driver | `{action: "cancel" \| "extend", ends_at?}` | 409 `cannot_cancel_after_grace`, `extend_blocked_by_next` |
| `POST /check-ins` | driver | `{reservation_id, bay_id, kind: "in"\|"out"}` | 409 `outside_check_in_window`, `bay_not_seen_empty`, 422 `wrong_bay` (and bay flagged) |
| `GET /lots/{lot}/reservations?from&to&status` | staff | lot-wide list | cursor |
| `POST /reservations/{id}/staff-action` | staff | `{action: "cancel"\|"extend"\|"reassign"\|"check_in", bay_id?, ends_at?, reason}` | audit-logged; driver notified |
| `POST /bays/{id}/override` | staff | `{state, reason, expires_in_s?}` | audit; `occupancy_event source=manual` |
| `POST /bays/{id}/reports` | driver | "my bay is taken" (FR-OPS-13) | |
| `GET /lots` · `POST /lots` · `PATCH /lots/{id}` | owner | | |
| `GET /lots/{lot}/bays` · `POST /lots/{lot}/bays` · `PATCH /bays/{id}` | owner | label, kind, position, is_active | |
| `GET /devices` · `POST /devices` · `PATCH /devices/{id}` | owner | provision; returns secret **once** | |
| `POST /devices/{id}/rotate-secret` | owner | | old secret invalid immediately |
| `PUT /devices/{id}/bays` | owner | channel → bay map (`device_bay`) | 422 `channel_in_use` |
| `POST /devices/{id}/commands` | staff | identify / reboot / set_config / ota | 202 |
| `GET /invites` · `POST /invites` · `DELETE /invites/{id}` | owner | staff invite by email | token hashed, expires 7 d |
| `POST /invites/accept` | driver | `{token}` → operator role | 410 `invite_expired` |
| `DELETE /operators/{user_id}` | owner | remove staff | next request 403 (FR-ACC-07) |
| `GET /audit?from&to&actor&cursor` | owner | audit log | |
| `GET /stats/occupancy?lot&from&to&bucket=hour\|day` | staff | aggregates | |
| `GET /tenant/settings` · `PATCH /tenant/settings` | owner | §3 parameters, retention | validated ranges |
| `POST /tenants` | platform_admin | create tenant + first owner | |
| `GET /notifications?cursor` · `POST /notifications/{id}/read` | driver | | |

**Error codes** (`code` in problem details) — the full list lives in `openapi.yaml` under `components/schemas/Problem.properties.code.enum`.

---

## C. WebSocket contract (apps ↔ backend, live updates)

- URL: `wss://api.<host>/v1/lots/{lot}/occupancy/stream`
- **Auth:** the first message within 5 s must be `{"type":"auth","token":"<JWT>"}` (tokens are not put in the URL — URLs end up in logs). Server replies `{"type":"auth_ok","server_time":"…"}` or closes with code `4401`.
- After auth the server sends a **snapshot** then **deltas**. Client → server messages are only `auth` and `ping`.

| type | Direction | Payload | When |
|---|---|---|---|
| `auth` | c → s | `{token}` | first message |
| `auth_ok` | s → c | `{server_time}` | |
| `snapshot` | s → c | `{bays: [BayState…], devices: [DeviceStatus…]}` | right after auth, and after any reconnect |
| `bay_state` | s → c | `BayState` (same schema as REST) | on every change, ≤ 1 s |
| `device_status` | s → c | `{device_id, online, last_heartbeat_at, fw}` | on change |
| `alert` | s → c | `{kind: "unverified"\|"wrong_bay"\|"overstay"\|"check_sensor"\|"booked_bay_closed"\|"device_offline"\|"report", bay_id?, device_id?, at}` | operators only (role checked at auth) |
| `ping` / `pong` | both | `{}` | client every 30 s; server closes after 90 s silence |

Alert kinds of the bay rules (FR-NTF-03): `unverified` is sent only when somebody booked the bay; `check_sensor` means that a driver checked in at the bay but the sensor saw no car in time; `booked_bay_closed` means that staff closed a bay somebody booked. Each is sent once per cause.

Reconnect: client reconnects with backoff 1→30 s; the snapshot on reconnect makes missed deltas irrelevant (no replay needed — a deliberate simplification).

---

## D. Shared schemas (abbreviated; authoritative in `openapi.yaml`)

```
BayState   { bay_id, lot_id, label, kind, state, occupied, overstay, reservation_id?, since, source, confidence, sv }
Vehicle    { id, plate, plate_display, kind, colour?, created_at }
Reservation{ id, bay_id, bay_label, vehicle_id, user_id, starts_at, ends_at, status, checked_in_at?, blocked_until?, moved_from_bay_id?, created_at }
CheckIn    { id, reservation_id, bay_id, kind, method, at }
Device     { id, lot_id, role, status, fw, last_heartbeat_at, rssi?, bays: [{channel, bay_id, function}] }
Problem    { type, title, status, detail?, instance?, code, errors?: [{field, message}] }
```

In `BayState`, the fields `occupied`, `source` and `confidence` are always sent, but each is `null` while a bay is `unknown` and has had no input yet.

## E. Change control
- Any change to a payload shape or topic = PR that touches this file **and** `openapi.yaml` **and** the affected tests; the generated Dart client is regenerated in the same PR (NFR-TST-03).
- Adding optional fields: minor, same version. Removing/renaming/retyping: bump `v` (MQTT) or `/v1`→`/v2` (REST).
- Firmware and backend must each accept **one version older** than they emit, so devices can be updated after the server, not in lock-step.

## F. Open items
| # | Item |
|---|---|
| I-1 | `Idempotency-Key` on `POST /reservations` only, or on every POST? (Proposed: reservations and check-ins only.) |
| I-2 | WebSocket snapshot for a 50-bay lot ≈ 15 KB — fine; revisit if lots exceed ~200 bays. |
| I-3 | AsyncAPI document for MQTT — only if a second device vendor ever appears. |
