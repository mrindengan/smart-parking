# Smart Parking v2 — Test Plan

**Version:** 0.1 draft — 15 Nov 2026
**Status:** In use; changes arrive by pull request (until 22 Dec 2026 this line said "For Matthew's review"). Covers all of v2.0; `milestone-1.md` says which parts run first. Every test names the requirement it checks (`requirements.md` IDs), so a red test leads back to a rule and a rule forward to its tests.

---

## 1. Terms (also in glossary.md)

- **Unit test** — tests one function with plain values, no database or network. Fast (milliseconds), runs thousands of times a day.
- **Contract test** — replays recorded messages (MQTT payloads, HTTP requests) against the real service and checks the exact response shape. Proves the interface, not the logic.
- **Integration test** — several real parts together (API + Postgres + broker in Docker). Slower; proves they are wired right.
- **Host test (firmware)** — firmware logic compiled for the laptop instead of the chip, run with Unity. No board needed.
- **HIL (hardware-in-the-loop)** — the real board with real or scripted inputs. Manual checklist in Bandung.
- **Fixture** — prepared test data (a tenant, four bays, a device) that tests start from.
- **CI (continuous integration)** — GitHub Actions runs the automated levels on every pull request; red blocks merge.
- **Coverage** — the share of code lines executed by tests. A floor, not a goal.

## 2. Test levels

| Level | Where it runs | What it proves | Tooling | Gate |
|---|---|---|---|---|
| L1 Unit — backend | laptop + CI | State machine, reservation rules, plate normalisation, RBAC decision, retention selection | `pytest`, plain functions | every PR |
| L2 Contract — API | laptop + CI | Each endpoint's request/response matches `openapi.yaml`; error codes; auth 401/403 | `pytest` + FastAPI `TestClient` + `openapi-spec-validator` diff | every PR |
| L3 Contract — MQTT | laptop + CI | Recorded payloads from `interfaces.md` §A are accepted; bad payloads rejected; retained state published with correct `sv` | `pytest` + Mosquitto in Docker + `paho-mqtt` | every PR |
| L4 Integration | laptop + CI | Full chain: simulated node → broker → API → Postgres → WebSocket client, timed | `docker compose`, `pytest-asyncio`, `tools/sim_node.py` | every PR (nightly if > 3 min) |
| L5 Firmware host | laptop + CI | Hysteresis/hold logic, buffer order and overflow, payload builders, NVS config parsing | PlatformIO `native_test` env, Unity | every PR touching `firmware/` |
| L6 Firmware build | CI | Firmware compiles for `node_s3` with pinned libs | PlatformIO | every PR touching `firmware/` |
| L7 Widget — app | laptop + CI | Flutter screens render states; generated client matches spec | `flutter test`, `flutter analyze` | every PR touching `app/` |
| L8 Security | CI + manual | Dependency scanning; "route without `require_role`" lint; token-tamper tests | `pip-audit`/`uv` audit, `dart pub outdated`, custom pytest | every PR + before deployment |
| L9 HIL smoke | Bandung, manual | Boot, provision, TLS connect, publish, indicator < 2 s, Wi-Fi pull → unknown, restore → flush | checklist (`hardware-spec.md` §10) | before bench run |
| L10 Bench run | Bandung, 14 days | Unattended operation on free tier; one observed outage/recovery | logs, `/healthz`, manual log | ADR-003 definition of done |
| L11 Operations drills | manual | Backup restore; migration + rollback; secret rotation; staff removal | runbooks | before bench run |

## 3. Traceability — what tests which requirement

| Area | Requirements | Level | Test ideas (one line each; each becomes a test name) |
|---|---|---|---|
| State machine | FR-OCC-04/05/06/07/08, ADR-008 Part 2 | L1 | one story per rule of the slice 3 SPEC §3; 500 made-up stories: looking after every line or once at the end gives the same answer; one planted mistake per rule was caught |
| Reservations | FR-RES-02…08 | L1, L2 | overlap → 409 `bay_overlap`; vehicle busy → 422; 4th upcoming → 422; 20-min window → `window_too_short`; 8 days ahead → `too_far_ahead`; cancel after grace → 409; extend blocked by next; missed after grace; overstay flag keeps `occupied_verified` |
| Gap and blocked bay (ADR-012) | FR-RES-02/03/06/08/10…15, FR-CHK-03/04 | L1, L2 | 10:07 start → `not_on_time_block`; start inside the gap → `bay_overlap`; changed gap leaves old bookings alone; early check-out frees the gap; "park now" at 10:52 gives until 11:02; scan while the previous car is still there → `bay_not_seen_empty`, state unchanged; blocked 5 min before start → moved once; sorted three ways; disabled stays disabled; sensor offline → no move; no bay free → operator alert, no `missed` |
| Check-in | FR-CHK-02…06 | L1, L2 | before window → 409; matching → verified; other bay → `wrong_bay` + flag; check-out recomputes; `method` recorded |
| Accounts | FR-ACC-04/05/06/07 | L1, L2 | plate `b 1234 xyz` → `B1234XYZ`, duplicate → 409; delete → 202 and purge job; removed staff → 403 on next call |
| Auth | NFR-SEC-02/03 | L2, L8 | no token 401; expired 401; wrong signature 401; driver on staff route 403; every route has `require_role` (AST lint) |
| Devices / MQTT | FR-DEV-01/02/03/06/07, FR-OCC-02/03 | L3, L4 | secret shown once, hash stored; publish outside ACL refused (broker config test); heartbeat → `last_heartbeat_at`; 50 buffered messages replay in `seq` order; gap in `seq` logged |
| Indicators | FR-IND-01/03/04, NFR-OFF-01 | L5, L9 | unknown after 30 s (host timer test); retained state consumed on connect (HIL) |
| Firmware logic | FR-OCC-01, FR-DEV-05/07/10 | L5 | hysteresis 60/90 with jitter; hold 3 s; buffer overflow drops oldest; config parse rejects brightness > 40 |
| WebSocket | FR-OCC-09, interfaces §C | L4 | auth within 5 s else 4401; snapshot then delta ≤ 1 s after event; reconnect gets fresh snapshot |
| Operator | FR-OPS-04/05/07/09/12 | L2 | override writes event + audit; staff-action notifies; invite accept creates operator role; settings out of range → 422 |
| Retention / privacy | NFR-PRV-01/02 | L1, L4 | job deletes 91-day-old events, keeps 89; anonymises reservations of deleted users; consent timestamp stored |
| Resilience | NFR-OFF-02/03/04 | L4 | stop broker 60 s → bays unknown → restart → recomputed; stop API, send 20 events, start → all ingested |
| Offline replay | NFR-OFF-02 | L4 | scripted outage: end state equals no-outage run |
| Performance | NFR-PRF-01 | L4 | 100 events in 10 s → all WS deltas within 1 s each |
| Portability | NFR-POR-01 | L4 | fresh clone + `docker compose up` + smoke script passes on a clean machine (CI does exactly this) |
| Backups | NFR-OBS-03 | L11 | restore last night's dump into an empty DB; smoke script passes |

## 4. Test data and simulators

- **Fixtures:** `tests/fixtures/`: 1 tenant, 1 lot "Bench", 4 bays B1–B4, 1 device `nd-0001` with channels 0–3 → B1–B4, 2 drivers with 1 vehicle each, 1 owner, 1 staff. Loaded by a seed script used by both tests and the local dev stack.
- **`backend/tools/sim_node.py`** — a Python MQTT client that behaves exactly like a node per `interfaces.md` §A: heartbeat every 15 s, scripted occupancy changes (`scenario.yaml`: "B2 occupied at +5 s, free at +90 s"), buffer-and-flush when told to "lose Wi-Fi", Last Will. Used by L3/L4 and by Matthew for demos until the board is in hand.
- **Recorded payloads:** `tests/contract/mqtt/*.json`, `tests/contract/http/*.http` — the examples in `interfaces.md` are copied here verbatim; changing the contract means changing these files in the same PR.
- **Time control:** the state machine gets the time as a value (`now`), so a test names any moment it wants; schedulers take a `now()` function so tests advance a fake clock (no sleeping 10 minutes for a grace test).
- **Dev auth:** `AUTH_MODE=dev` lets tests mint JWTs with a local key; `AUTH_MODE=supabase` verifies real JWKS. Same verification code path, different key source — tests never bypass the check.

## 5. CI pipeline (GitHub Actions)

```
on: pull_request, push to main
jobs:
  backend:   uv sync → ruff check → ruff format --check → pyright (ADR-013 E3) → pytest (L1–L4), run by coverage → coverage report (§6), with services: postgres:16, eclipse-mosquitto:2
             → openapi diff: export FastAPI spec, compare to docs/openapi.yaml (fail on diff)
             → pip-audit
  firmware:  pio run -e native_test (L5) → pio run -e node_s3 (L6)   [only when firmware/** changes]
  app:       flutter pub get → flutter analyze → flutter test (L7) → client regen diff   [only when app/** or openapi.yaml changes]
  docs:      markdown link check; glossary terms referenced exist   [cheap, always]
```
Path filters keep PRs fast. `main` is protected: CI green + Matthew's own review before merge.

**Exception: the `backend` workflow has no path filter** (slice 1). A required check that is skipped by a filter never reports, and the pull request then waits forever. So the backend check runs on every pull request, docs-only ones included.

**Since slice 2** the `backend` job has a `postgres:16` service, because the database rules are tested against a real Postgres of the same major version as Compose. Its last step, **test guard** (pull requests only), is red when an existing `assert`, `pytest.raises`, `def test_` line, or a line of a table or capitals constant in `tests/` is changed or removed, or a skip is added. The label `test-change-approved` lets such a change pass.

## 6. Coverage and quality floors
- Backend `domain/` (state machine, rules): **100 % of the lines and branches** — it is pure logic and small. `coverage report` fails below that, on the laptop and in CI; a test forbids `pragma: no cover` there.
- Backend overall: ≥ 80 %. Firmware host-tested logic: ≥ 80 %. App: widget tests for every state-rendering widget; no coverage number (UI coverage is a poor signal).
- Flaky tests are bugs: a test that fails once without a code change gets fixed or deleted in the same week.

## 7. Manual test sessions (Bandung)
| Session | Prereq | Content | Output |
|---|---|---|---|
| M-A Sensor characterisation | board + 2 sensors | `hardware-spec.md` §10 tests 1–4 | thresholds for option A/B written into tenant settings |
| M-B Indicator power | board + 2 matrices + 10 A PSU | §10 tests 5–7 | brightness cap confirmed; current table in hardware spec |
| M-C HIL smoke | full node | §10 test 8 (L9) | pass/fail checklist signed |
| M-D Bench run | full node + free-tier backend | 14 days (L10); pull Wi-Fi once, restart API once, restore backup once | daily log; ADR-003 DoD item 1 |

## 8. Security test list (L8, before any real deployment)
1. Token tamper: change one byte of the JWT → 401. 2. Expired token → 401. 3. Driver calls `/audit` → 403. 4. Removed staff → 403 within one request. 5. Device A publishes to device B's topic → broker refuses (manual, EMQX console). 6. `.env` in git history → CI secret scan (gitleaks). 7. Rate limit: 100 `POST /reservations` in 10 s → 429. 8. Dependency audit clean or triaged.

## 9. Out of scope for testing in v2.0
Load beyond one lot; iOS; entrance ALPR; gate actuation (no actuator exists — safety discussion deferred until one does).

## 10. Open items
| # | Item |
|---|---|
| T-1 | Nightly vs per-PR for L4 — decide once the suite's runtime is known. |
| T-2 | Whether to run L7 widget tests on an Android emulator in CI (slow) or only locally. |
| T-3 | gitleaks or GitHub's built-in secret scanning (free on public repos only) — Git plan. |
