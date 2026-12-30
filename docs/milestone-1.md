# Milestone 1 — One bay, end to end, no hardware

**Version:** 0.1 draft — 15 Nov 2026
**Status:** In progress: slice 1 done 22 Dec 2026, slice 2 done 25 Dec 2026, slice 3 done 30 Dec 2026; changes arrive by pull request. The prerequisites (Git plan, Claude Code setup, tooling setup) are done. Assumes hardware is weeks to months away.

---

## 1. Goal

A simulated sensor node publishes an occupancy change over MQTT; the backend turns it into a bay state; a driver's reservation and check-in make that state `occupied_verified`; a WebSocket client sees every change within a second — **on Matthew's laptop, from a fresh clone, with no board, no matrix, no cloud.**

Why this and not the app or the firmware first: the backend owns every rule (ADR-003/004). Until it exists, the app has nothing to talk to and the firmware has nothing to prove. The simulator makes the firmware's *contract* real now, so the real firmware later only has to match it.

## 2. Definition of done (all must be true)

1. `git clone` → `cd backend` → copy `.env.example` to `.env` and set `POSTGRES_PASSWORD` (letters and digits only) → `docker compose up` → `uv run python -m pytest` passes on a clean Windows machine and in CI.
2. `uv run python -m tools.sim_node scenario.yaml` (in `backend/`) drives bays through `free → occupied_unverified → occupied_verified → free` and the states appear on a WebSocket client and on the retained MQTT `state` topic.
3. Every ADR-008 transition row has a passing unit test; `domain/` coverage is 100 %.
4. `GET /healthz`, `GET /lots/{lot}/bays`, `POST /reservations`, `PATCH /reservations/{id}`, `POST /check-ins`, `POST /bays/{id}/override` work with JWT auth and RBAC; a driver hitting the override endpoint gets 403.
5. FastAPI's generated OpenAPI matches `docs/openapi.yaml` for the implemented paths (CI diff, with unimplemented paths listed in an allow-list that shrinks every milestone).
6. CI is green on `main`; every change arrived through a branch and a PR that Matthew opened, reviewed and merged himself.
7. `docs/` updated: decisions, interfaces (if anything changed), CLAUDE.md pruned, this file's status set to done with lessons learned.

## 3. Out of this milestone
Flutter app (M2), real firmware on the board (M3), operator console (M4), free-tier deployment and 14-day bench run (M5), notifications, invites, stats, retention job (M4), device provisioning UI (M4; the seed script provisions `nd-0001` for now).

## 4. Slices

> These are outlines on purpose. The detailed plan (`SPEC.md`) of a slice is written right before it is built: `grilling` asks questions, Claude writes, Matthew approves.

Each slice is one branch, one PR, one thing that runs. Order matters; each builds on the previous. "Verify" is the command or action that proves the slice; "Learn" is the system-design idea the slice teaches, explained before building (ADR-005 condition).

| # | Slice | Builds | Verify | Learn |
|---|---|---|---|---|
| 1 | **Skeleton** ✅ done 22 Dec 2026 | `backend/` with `pyproject.toml` (uv), FastAPI app factory, `/healthz`, `Dockerfile`, `docker-compose.yml` (api + postgres:16 + eclipse-mosquitto:2), `.env.example`, ruff config, first pytest; **small CI** `.github/workflows/backend.yml`: install, ruff, pytest (moved here from slice 10, 11 Dec) | PR shows a green check; `docker compose up` → `curl /healthz` → `{"status":"degraded"}` (broker not wired yet); `uv run python -m pytest` 1 passing | What a container is; why compose; health endpoints |
| 2 | **Schema v1** ✅ done 25 Dec 2026 | SQLAlchemy models + Alembic migration 001: `tenant, lot, bay, device, device_bay, app_user, tenant_operator, vehicle, reservation, check_in, occupancy_event, bay_state, audit_log`; `tools/seed.py` loads the fixtures | from `backend/`: `uv run python -m alembic upgrade head` then `downgrade -1` then `upgrade head`; `uv run python -m tools.seed` → `SELECT count(*) FROM bay` = 4 | Tables, keys, migrations as versioned history; why `bay_state` is separate from `occupancy_event` |
| 3 | **State machine (pure)** ✅ done 30 Dec 2026 | `domain/state_machine.py`: `decide(facts, now)` works out the state, the alerts and the missed bookings from the saved facts; `effects(before, after)` says what is new. `domain/rules.py` has the numbers. One story per rule of the SPEC (R1 to R45, E1 to E5), 500 made-up stories for four rules that must always hold, one planted mistake per rule; `tools/bay_story.py` plays a story by hand | `uv run python -m pytest tests/unit/test_state_machine.py` — all stories green; 100 % of the lines and branches of `app/domain/` | State machines; pure functions; why effects are returned, not performed |
| 4 | **MQTT ingest → state → publish** | `mqtt/ingest.py` (paho, subscribes `lots/+/devices/+/occupancy|heartbeat|status`), `(device,ch)→bay` lookup, `occupancy_event` insert, state machine call, `bay_state` upsert, retained publish of `bays/{bay}/state` with `sv`; `tools/sim_node.py` v0 (heartbeat + scripted occupancy) | run sim with "B2 occupied" → `mosquitto_sub -t 'lots/+/bays/+/state'` shows `occupied_unverified`, `sv` increments; `/healthz` now `ok` | Pub/sub; QoS; retained messages; idempotent upserts; what "the server owns the rules" looks like in code |
| 5 | **Auth + RBAC** | `auth/jwt.py` (JWKS verify; `AUTH_MODE=dev` local key for tests), `auth/rbac.py` `require_role()`, `tenant_operator` lookup; AST lint test "every route declares a role" | pytest: no token 401, bad signature 401, driver on staff route 403; lint test green | JWT anatomy; authn vs authz; why roles live in our DB |
| 6 | **Bays + reservations API** | `GET /lots/{lot}/bays`, `POST /reservations` (all FR-RES-02 rules incl. 15-min blocks and the gap, `Idempotency-Key`), `PATCH /reservations/{id}` cancel/extend; problem-details errors with `code`; grace-timer job (`jobs/grace.py`, fake-clock friendly) | contract tests for each error code; fake clock: 15 min before the start (check-in window opens) → `reserved_empty`; 10 min after the start, no car → `missed`, bay `free`; a car from 09:02 to 10:30 without a check-in → "not confirmed", not `missed` (FR-RES-04) | REST shapes; validation vs rules; idempotency; schedulers with injected time |
| 7 | **Check-in + override** | `POST /check-ins` (window rules, bay seen empty first, wrong-bay), `POST /bays/{id}/override` (audit row, `source=manual`) | sim: B2 occupied + driver check-in → `occupied_verified`; check-in for B3 while scanning B2 → `wrong_bay`; staff override → audit row; driver override → 403; staff override on a bay with a checked-in driver, not confirmed → refused, the bay stays `occupied_verified`; confirmed → set (FR-OPS-04) | Correlating two independent inputs (sensor, human); audit logs written by the server |
| 8 | **WebSocket stream** | `ws/hub.py`: first-message auth, snapshot, deltas on state change, ping/pong, 4401 | `tools/ws_client.py` prints snapshot then each delta; sim scenario → deltas arrive ≤ 1 s | Push vs poll; fan-out; why snapshot-on-connect beats replay here |
| 9 | **Resilience tests** | L4 tests: broker down 60 s → bays `unknown` → up → recompute; API restart with 20 queued events → all ingested in `seq` order; sim "lose Wi-Fi" → buffer flush | `uv run python -m pytest tests/integration -m resilience` green | Failure modes as tests; QoS 1 + persistent sessions; ordering by `seq` |
| 10 | **Full CI + contract diff** | extend `.github/workflows/backend.yml` with a Mosquitto service container and pip-audit (the Postgres service and the test guard step moved to slice 2); export OpenAPI from FastAPI and diff against `docs/openapi.yaml` with an allow-list of not-yet-implemented paths | PR shows green checks; break the spec on purpose in a branch → red | CI as the gate; contract-first; path filters |
| 11 | **Demo + close-out** | `tools/demo.ps1` / `demo.sh` running the whole story; `docs/milestone-1.md` status → done, lessons learned; CLAUDE.md pruned; decisions log updated | Matthew runs the demo from a fresh clone and narrates what happens | Writing down what changed — the habit that makes the next milestone cheaper |

Estimated size: slices 1–2 small, 3–4 medium, 5–8 medium, 9–10 small-medium, 11 small. No dates (no promised hours); the order is the plan.

## 5. The Git loop for every slice (Matthew types all of it; Claude drafts messages and checks)

```
git switch main && git pull                       # start from current main
git switch -c feat/m1-04-mqtt-ingest              # one branch per slice: type/m1-NN-name
...work with Claude Code; run the slice's Verify...
git status                                        # see what changed — read it
git add -p                                        # stage hunk by hunk; say no to anything surprising
git commit                                        # paste Claude's drafted message: feat(backend): …
git push -u origin feat/m1-04-mqtt-ingest
gh pr create --fill                               # or on GitHub; CI runs; read the diff yourself
...fix review notes as new commits on the same branch...
gh pr merge --squash                              # one clean commit on main per slice
git switch main && git pull && git branch -d feat/m1-04-mqtt-ingest
```

What to look at after each command (how you "see the result"): `git log --oneline --graph -10`, the PR page's **Files changed** and **Checks** tabs, and `git diff main` before pushing. The full branch/PR/commit rules are in `docs/process/git-plan.md`; this loop is the subset milestone 1 needs.

## 6. Risks specific to this milestone

| Risk | Mitigation |
|---|---|
| Windows + Docker Desktop + WSL2 friction eats the first week | Tooling setup (agenda 11) is done *before* slice 1 and verified with a hello-world compose |
| Simulator drifts from what the real firmware will do | Simulator is written from `interfaces.md` §A only, never from backend code; the firmware host tests (M3) reuse the same recorded payloads |
| Over-building slices 6–7 (the whole API) | Only the six endpoints in the DoD; the allow-list in slice 10 makes the rest explicit |
| Mosquitto locally vs EMQX in the cloud behave differently (auth, ACL) | Local uses the same client credentials and TLS-off; EMQX ACL is an M5 item; the broker contact surface is only paho |
| Learning stalls on auth (slice 5) | ADR-005 promise: each part explained again when built; dev-mode keys keep tests simple |

## 7. Roadmap after M1 (for orientation, not commitment)

| Milestone | Theme | Needs hardware? |
|---|---|---|
| M2 | Driver app: sign-in (Supabase), live bays, reserve, QR check-in, the question "is this your car?" with "Yes" and "No" (FR-CHK-07, FR-CHK-08) and another bay after a "No" (FR-RES-16), history, local reminders, privacy notice with saved consent (NFR-PRV-02, needs an API field) — against the M1 backend | No (Android phone + laptop) |
| M3 | Firmware: PlatformIO project, host tests, simulated-sensor build compiles in CI; flash + HIL smoke when in Bandung, then sensor tests and the mounting decision (test plan M-A to M-C; moved here from M6 on 11 Dec, because the 14-day run needs the results) | Compile: no. Flash/HIL: yes |
| M4 | Operator console: live board, overrides, reservations, invites, audit, settings, device provisioning; retention job; notifications | No |
| M5 | Free-tier deployment, EMQX ACLs, backups + restore drill, monitoring, 14-day bench run | Yes (bench run) |
| M6 | Final tuning with the numbers of the 14-day run, indicator-alternative ADR | Yes |

## 8. Open items
| # | Item |
|---|---|
| M1-1 | Simulator in Python (fast, proposed) vs a PlatformIO `native` build that speaks MQTT (closer to the real thing, more work). Proposed: Python now; PlatformIO native tests in M3 reuse the recorded payloads. |
| M1-2 | Whether slice 5 uses Supabase's local CLI stack or `AUTH_MODE=dev` only. Proposed: dev only in M1; real Supabase in M2 when the app signs in. |
| M1-3 | ADR-012: M1 builds the blocks, the gap, the `overstay` flag and the check-in rule. Moving a driver, the sorting function (Matthew writes it) and push come in M2 with the driver app. Proposed. |
| M1-5 | All Python helper scripts live in `backend/tools/` and start with `uv run python -m tools.…` (11 Dec; the `-m` form since slice 2, so a helper can import the app). Reason: Python is installed by `uv`, so there is no plain `python` command, and the packages belong to the project in `backend/`. |
| M1-6 | **Open:** limits against too many requests (NFR-SEC-08). No numbers and no slice yet. Decide before slice 5. |
| M1-7 | **Open:** saving entry and exit events (FR-ACX-01) has no API path and no milestone. Choose one, or move it out of v2.0. Not urgent. |
| M1-4 | Decide the booking limits (O-7) before slice 6. The override rule (O-5) is done: slice 3. The Python version (W-1) is done: 3.14 (ADR-013 E4). |
