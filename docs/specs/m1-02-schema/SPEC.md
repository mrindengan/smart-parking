# SPEC: slice M1-02, Schema v1 (the database)

**Status:** draft for Matthew's approval, 22 Dec 2026. Grilling Q1 to Q14 done; spec attack by the Plan agent: 20 findings (5 blocking, 11 should-fix, 4 notes), all accepted by Matthew as Q15 and worked in.
**Sources:** `docs/milestone-1.md` §4 row 2 and §2, ADR-008 (data model), ADR-011 (`tenant_operator`), ADR-012 (gap, `blocked_until`, `overstay`), `docs/interfaces.md`, `docs/openapi.yaml`, `docs/test-plan.md` §4 and §5, `docs/edge-cases.md` (EC-5, EC-6, EC-9, EC-11, EC-12, EC-16, EC-17), `docs/process/lessons.md`.
**Everything here is provisional (P-1).** Each decision has a checkpoint and a signal in §12.

## In plain words

Today the backend has no memory. This slice gives it a database: 13 tables, like the tabs of a spreadsheet, each holding one kind of thing (buildings, lots, bays, sensor nodes, drivers, cars, bookings, check-ins, sensor events, the current state of each bay, and a log of staff actions).

```
tenant (the building)
 ├─ lot ──── bay ──┬── bay_state        ← whiteboard: ONE row per bay, "what is it now"
 │                 ├── occupancy_event  ← diary: a NEW row every time a sensor says something
 │                 └── reservation ── check_in
 ├─ device ── device_bay                ← "sensor channel 2 watches bay B3"
 ├─ tenant_operator ── app_user ── vehicle
 └─ audit_log                           ← "staff member X changed Y"
```

Four ideas are new:

1. **Keys.** A row can point to a row in another table, and the database refuses a pointer to nothing.
2. **Rules inside the database.** The database itself refuses two overlapping bookings of one bay, even when two phones book at the same second. (Seen live on 22 Dec: without the rule both got the bay; with it, the second one waited and was refused.)
3. **Migrations.** A numbered script builds the tables. Migration 001 builds them from nothing; later changes become 002, 003 and so on, and 001 is never edited after it is merged.
4. **One action, one transaction.** An action is saved completely or not at all, so v1's "checked in on the user but not on the booking" cannot happen.

**What you will see when it is done:** one command builds the tables, one removes them, one builds them again. The seed script fills in the test lot, and `SELECT count(*) FROM bay` answers **4**. `/healthz` says `"db": true` while Postgres runs.

## 1. Goal

The database of milestone 1, built by migration 001, with the rules of §3 enforced by Postgres itself, a unit of work that every later write uses, a repeatable seed, and tests that run against real Postgres on the laptop and in CI.

Two pull requests, as in slice 1 (the plan first, then the build):

| Part | Branch | What |
|---|---|---|
| A (docs) | `feat/m1-02-schema` (now) | This SPEC, plus the docs fixes of 22 Dec (stale status lines, the lessons rows, `CLAUDE.md` working habits, the Supabase skill). No code |
| B (build) | `feat/m1-02-schema`, created again from `main` after part A is merged (GitHub deletes the merged branch; Matthew deletes his local copy first) | Everything in §4 |

**Part B runs with the panel in Manual mode from start to end** (Q15, F16): every edit and command asks Matthew, so the protection of high-risk files does not depend on the ask rules that S1-1 showed may not act. Read the mode label before the first message.

## 2. Check command

From `backend/`, unchanged from slice 1:

```
uv run ruff check . && uv run ruff format --check . && uv run python -m pyright && uv run python -m pytest
```

**Postgres must be running** for `pytest` (`docker compose up -d postgres`). Without it, the database tests fail with one clear message (T1).

**The slice's own Verify** (milestone row 2, written with `python -m` because of Smart App Control, W-4), from `backend/`:

```
uv run python -m alembic upgrade head
uv run python -m alembic downgrade -1
uv run python -m alembic upgrade head
uv run python -m tools.seed
docker compose exec postgres psql -U postgres -d smart_parking -c "SELECT count(*) FROM bay"
```

The last command answers `4`.

## 3. Rules and examples

Where each THEN comes from: **(Qn)** = Matthew's answer in the grilling, 22 Dec; **(accepted)** = proposed by Claude and accepted in Q14; **(Fn)** = from the spec attack, accepted in Q15.

**Rule A: the health check tells the truth** (slice 1, extended)

| # | WHEN | THEN | Proved by |
|---|---|---|---|
| A1 | nothing is connected: the `client` fixture's app gets a database address where nothing answers (`127.0.0.1`, port 1) | 200 with `{"status": "degraded", "db": false, "broker": false, "last_event_age_s": null}`, **the same expected answers as today** (Q7) | test (existing). **Only the inside of the `client` fixture changes**, to `create_app(Settings(database_url=NOTHING_ANSWERS))`; no `def test_` or `assert` line changes (F7). A4 and A5 use the same fixture, so they no longer depend on `.env` |
| A4, A5 | unchanged from slice 1 | unchanged | tests (existing, unchanged) |
| A6 | Postgres runs and the app has the test database's address | `"db": true`; `status` stays `degraded`, because `broker` is still false (Q7) | test (new, with its **own** fixture, F7) |
| A7 | the Postgres container is stopped while the API runs | `/healthz` still answers 200, within about 2 seconds, with `"db": false` (Q7) | by hand |
| A8 | Postgres was restarted while the API runs, so the API holds a dead connection | the next call still answers `"db": true` (added 24 Dec, seen by hand at A7; Matthew's word) | test |

The database check is `SELECT 1` with a connect timeout of 2 seconds; only a connection error (`sqlalchemy.exc.OperationalError`) means `false`, so no catch-all `except` is needed (F20).

**Rule M: migrations are versioned history** (proved in their own empty database, `smart_parking_test_migrations`, F4)

| # | WHEN | THEN | Proved by |
|---|---|---|---|
| M1 | `upgrade head` runs on an empty database | the tables are **exactly** the 13 of §4.2 plus `alembic_version`, and each table's columns are exactly those of §4.2: the test holds the explicit list (Q1, F18) | test, and the Verify by hand |
| M2 | `downgrade -1` runs after that | none of the 13 tables and no `btree_gist` remain; `upgrade head` builds everything again | test, and the Verify by hand |
| M3 | `upgrade head` runs on a database that is already up to date | `alembic_version` is unchanged and a snapshot of the schema (columns from `information_schema`, rules from `pg_constraint`, indexes from `pg_indexes`) is identical before and after (accepted, F18) | test |
| M4 | a model in `app/db/models.py` changes without a new migration | a test fails, saying that the models and the migrations disagree (Alembic's `check`) (accepted). **Known blind spot:** Alembic's check does not see changed `CHECK` rules, the exclusion rule, or the `WHERE` of a partial unique index; those are covered by K-tests and by reading the migration (F18; the last one and comparing database defaults added 24 Dec, found in review) | test; seen red once by adding a column to a model on purpose, then undone |
| M5 | the tests connect to a Postgres whose major version is not 16 | a test fails and names both versions (Q3) | a small function `major_version(server_version_num)` tested with a table of numbers (160004 → 16, 170002 → 17), plus one live call (F18) |

**Rule K: the database itself refuses bad rows.** One table of cases; the THEN is "refused" (an integrity error from Postgres, or a Python error for K13) or "accepted".

| # | WHEN | THEN |
|---|---|---|
| K1 | two **active** bookings (status `pending` or `active`) of one bay overlap, counting each one's range from `starts_at` to `blocked_until` (the end plus the gap) | the second is refused (Q5; seen live 22 Dec) |
| K2 | a booking starts exactly at another booking's `blocked_until` | accepted: touching is not overlapping (half-open ranges) (Q5; seen live) |
| K3 | the earlier booking is `cancelled` or `missed` (or `completed`, `expired`) | the overlapping booking is accepted: only active bookings count (Q5, FR-RES-11; seen live) |
| K4 | the same vehicle gets a second booking while it already has one that is `pending` or `active` | refused (Q5, FR-RES-02) |
| K5 | two different bays are booked for the same time | accepted (normal case) |
| K6 | a booking names a bay that does not exist | refused (foreign key) |
| K7 | a booking has `ends_at` not after `starts_at`, or `blocked_until` before `ends_at` | refused (accepted) |
| K8 | a row's `tenant_id` differs from the `tenant_id` of the row it points to, for every building-owned link of §4.2: bay → lot, device → lot, device_bay → device and bay, reservation → bay, check_in → reservation and bay, occupancy_event → bay and device, bay_state → bay and reservation | refused: two-column keys (accepted, F10; FR-PLT-02). One case per link |
| K9 | two bays in one lot get the same label | refused (accepted) |
| K10 | one device channel with one function is mapped to two bays | refused (accepted) |
| K11 | a bay that has bookings, events or a state row is deleted | refused; a bay is switched off with `is_active = false`, never deleted, so history stays (accepted) |
| K12 | a plate is registered while another vehicle that is not deleted has the same plate | refused; once the old vehicle has `deleted_at` set, the plate may be registered again (accepted) |
| K13 | code tries to save a time without a time zone (a "naive" `datetime`) | refused in Python, before it reaches the database, with an error that says the time needs a time zone (accepted; EC-5) |
| K14 | a fixed word that is not on its list, for example status `booked` or state `busy` | refused (F17) |
| K15 | `device_bay.channel` 8, or `bay_state.confidence` 1.5 | refused (F17) |
| K16 | a plate that is not normalised, for example `d 1234-abc` | refused by the database (not empty, `plate = upper(plate)`, no space, tab or hyphen; empty and tab added 24 Dec, found in review); normalising is the code's job (slice 6), the database is the backstop (F17) |
| K17 | a driver whose account was deleted (`deleted_at` set) signs up again with the same email | accepted: email is unique only among accounts that are not deleted (F17, Matthew's word in Q15). Capitals do not count: a living account `one@…` refuses `One@…` (Q17) |

The overlap rule is proved with rows in sequence. Postgres's waiting behaviour for two at the same moment is its documented guarantee (manual §8.17.10), shown live on 22 Dec; no timing-based test, because timing tests are flaky.

**Rule U: one action, one transaction** (Q6)

| # | WHEN | THEN |
|---|---|---|
| U1 | inside one `unit_of_work`, step 1 inserts a valid row and step 2 breaks a rule | the error reaches the caller, and **nothing** of the action is saved: step 1's row is not in the database |
| U2 | all steps succeed | everything is saved together when the block ends, before the caller continues (so a route answers only after the commit) |
| U3 | any `.py` file in `backend/` other than `app/db/session.py` calls `.commit(` | a code-rule test fails and names the file and line (F17; same style as C6 of slice 1) |

**Rule S: the seed** (Q11, Q13)

| # | WHEN | THEN |
|---|---|---|
| S1 | the seed runs on a migrated database | `SELECT count(*) FROM bay` = 4; also 1 tenant, 1 lot "Bench", 1 device `nd-0001` with channels 0 to 3 sensing B1 to B4, 2 drivers with 1 vehicle each, 1 owner, 1 staff (`docs/test-plan.md` §4) |
| S2 | the seed runs twice | still exactly 4 bays and the same fixture rows; rows that are not fixtures are untouched; **existing `bay_state` rows are never overwritten**, so `sv` is never reset (F12). A fixture that was switched off, deleted or given admin rights is put back (added 24 Dec, found in review; Matthew's word) |
| S3 | `DATABASE_URL` points to a host other than `127.0.0.1`, `localhost`, `::1` or `postgres` (the Compose service) | the seed refuses before writing anything, and the message names the host. The same for an address with any setting after `?`, which can overrule the host; the message names the setting, never its value. The same when the machine has `PGHOSTADDR` or `PGSERVICE` set (added 24 Dec, found in review; Matthew's word) |
| S4 | the seed creates a bay | its `bay_state` row has state `unknown`, `occupied`, `source` and `confidence` empty, `sv` 0 |
| S5 | a vehicle that is not a fixture already holds a fixture's plate (or a user holds a fixture's email) | the seed stops before writing anything, and names the plate or email (F12) |

**Rule C: configuration** (Q8)

| # | WHEN | THEN |
|---|---|---|
| C1 | `DATABASE_URL` is missing from the environment and from `backend/.env` | the app, the seed and Alembic stop at start with one message that names `DATABASE_URL` and `.env.example`, through one function, `load_settings()` (F14) |
| C2 | `DATABASE_URL` exists but Postgres is down | the app runs; `/healthz` says `db: false` (A7) |
| C3 | `backend/.env` holds other lines, such as `POSTGRES_PASSWORD` | they are ignored, and **no setting value is ever printed**, not even in an error (F1: seen on 22 Dec that pydantic's default error prints the value) |
| C4 | `DATABASE_URL` has no port | refused with the C1-style message: a port is required, so nothing ever reaches Matthew's Windows Postgres on 5432 by accident (F20) |
| C5 | the tests or the app start from the repo root instead of `backend/` | `.env` is still found (its path comes from the code's own location, not the current folder) (F1) |

There is **no default address**.

**Rule T: the tests and the test guard** (Q9, Q10, Q12)

| # | WHEN | THEN | Proved by |
|---|---|---|---|
| T1 | Postgres is not reachable and `pytest` runs | every database test fails with the same one-line message: "Postgres is not reachable at <host>:<port>. Start it with `docker compose up -d postgres`. If it is already running, check the password in backend/.env." (second sentence added 24 Dec: a wrong password fails the same way; Matthew's word) The tests that need no database run normally. Nothing is reported as skipped | by hand, once |
| T2 | a pull request changes or removes an existing `assert`, `pytest.raises` or `def test_` line, or adds a skip | the CI step "test guard" is red and the merge is blocked | by hand, once, on a throwaway branch after part B is merged (P5) |
| T3 | Matthew adds the label `test-change-approved` to that pull request | the step passes and prints "test change approved by label" | same throwaway branch |
| T4 | in a `tests/` file, a line on `main` that is **inside a module-level list whose name is in capitals** (from `CASES… = [` to the closing `]`), or **a module-level assignment to a capitals name** (such as `ONLY_TID251 = {"TID251"}`), is changed or removed | the guard reports it, in the hook and in CI. This covers multi-line rows, where the expected answer sits on its own line (F8, seen in `test_code_rules.py`) | guard tests in `.claude/hooks/test-test-guard.sh`, written first and seen red |
| T5 | only new tests, new rows or new constants are added | green, no label needed | guard tests, and the CI run of part B itself |

## 4. What to build (part B)

### 4.1 Order of the first steps

1. **Matthew types `docker compose down`** in `backend/` (F5): the containers of the old project name must stop before the `name:` line is saved, or the new Postgres cannot get port 5433. Afterwards he may remove the old, empty volume with `docker volume rm backend_postgres_data`.
2. **Matthew edits his own `backend/.env`** (Claude cannot read it) and adds the line from `.env.example`.
3. P2 (§9) before any migration work.
4. Tests first for every rule (`tdd`), each seen red, then the code.

### 4.2 Files

| File | What |
|---|---|
| `backend/pyproject.toml`, `backend/uv.lock` | the packages of §5; Pyright's `include` gets `tools` (F2) |
| `backend/app/settings.py` | `Settings` (pydantic-settings) with one required field, `database_url`; config: `extra="ignore"`, `env_file` = the `backend/.env` path built from this file's location (F1). `load_settings()` is the only caller of `Settings()` (one suppression with a `# why:` reason for Pyright, F14); it turns any validation error into the C1 or C4 message **without echoing values** (C3) |
| `backend/app/db/__init__.py` | empty |
| `backend/app/db/models.py` | SQLAlchemy 2 typed models of the 13 tables (§4.3). `UtcDateTime`: a `TypeDecorator` over `timestamptz` that refuses naive times (K13), with `cache_ok = True` (F13) |
| `backend/app/db/session.py` | `make_engine(url)` (psycopg, connect timeout 2 s) and `unit_of_work(engine)`: a context manager that yields a session (`expire_on_commit=False`, F20) inside a transaction, commits when the block ends, rolls back and re-raises on any error, and always closes. **The only place in the code that commits** (U3) |
| `backend/app/db/local.py` | `require_local(url)`: the S3 host check, used by the seed and by the test setup (F11) |
| `backend/app/obs/health.py` | `db` comes from `db_reachable(engine)` (`SELECT 1`; `OperationalError` → `False`); the rest unchanged |
| `backend/app/main.py` | `create_app(settings=None)`: settings are passed in by tests, or come from `load_settings()`. A lifespan creates the engine at start and disposes of it at shutdown |
| `backend/alembic.ini`, `backend/app/db/migrations/env.py`, `script.py.mako` | Alembic setup. `env.py` uses the connection a caller passes in `config.attributes["connection"]` (the tests do), and otherwise `load_settings()`. The address is never written into `alembic.ini` and never turned into text (`str()` of an address hides the password, and `%` in a password breaks the ini format) (F3) |
| `backend/app/db/migrations/versions/0001_schema_v1.py` | migration 001: `CREATE EXTENSION btree_gist`, the 13 tables, their checks, keys, indexes and the two booking rules; `downgrade` removes all of it, the extension last. Draft made by Alembic from the models, then finished and read by hand (the exclusion rule). Run `alembic check` by hand right after the draft and write down any warning before M4 is written (F13) |
| `backend/tests/fixtures/__init__.py`, `backend/tests/fixtures/bench.py` | the fixture data of S1 as plain Python data with fixed ids |
| `backend/tools/__init__.py`, `backend/tools/seed.py` | `seed(engine)`, used by tests and by `uv run python -m tools.seed` (F2). `require_local` first; then the S5 check; then upserts inside one `unit_of_work`. Conflict target per table: `id` for tables with an id; (`user_id`, `tenant_id`) for `tenant_operator`; (`device_id`, `channel`, `function`) for `device_bay`; `bay_state` uses `ON CONFLICT DO NOTHING` (S2). Each update sets `updated_at = now()` (F12) |
| `backend/tests/conftest.py` | the database setup (F4, F11): `require_local`; connect to the maintenance database `postgres` with autocommit; `DROP DATABASE IF EXISTS smart_parking_test WITH (FORCE)`, then create it, and the same for `smart_parking_test_migrations`; nothing else is ever dropped. The test addresses are made from `load_settings().database_url` with only the database name replaced (`URL.set(database=…)`, never text). `upgrade head` once on `smart_parking_test`. An `engine` fixture that is disposed at the end (F13). An autouse fixture for `tests/integration/` that empties all 13 tables (`TRUNCATE … CASCADE`) before each test. On a connection failure: the T1 message |
| `backend/tests/contract/test_healthz.py` | A1: the inside of the `client` fixture changes (§3, F7; **approved by Matthew in Q7**); new A6 with its own fixture |
| `backend/tests/integration/test_migrations.py` | M1 to M5, in `smart_parking_test_migrations` |
| `backend/tests/integration/test_constraints.py` | K1 to K17 as one table of cases where the shape allows it |
| `backend/tests/integration/test_unit_of_work.py` | U1, U2 |
| `backend/tests/integration/test_seed.py` | S1 to S5 |
| `backend/tests/unit/test_settings.py` | C1, C3, C4, C5 |
| `backend/tests/unit/test_code_rules.py` | **new** test U3 added at the end; the existing tests are not changed |
| `backend/docker-compose.yml` | top-level `name: smart-parking` (S1-5; a new volume, so Postgres starts fresh, after step 1 of §4.1); `postgres` gets `POSTGRES_DB: smart_parking`; `api` gets `DATABASE_URL: postgresql+psycopg://postgres:${POSTGRES_PASSWORD}@postgres:5432/smart_parking`. Still no `depends_on` (A7) |
| `backend/.env.example` | adds `DATABASE_URL=postgresql+psycopg://postgres:${POSTGRES_PASSWORD}@127.0.0.1:5433/smart_parking`: the password is written once, in `POSTGRES_PASSWORD`, and filled in from there (tried on 22 Dec, F15). A comment: use letters and digits only in the password, because `@ : / % # $` break the address |
| `.github/workflows/backend.yml` | (F6) `on.pull_request.types: [opened, synchronize, reopened, labeled, unlabeled]` (writing only the label types would stop CI on new pushes); a `postgres:16` service with a throwaway password (not a secret: it exists only inside the CI run), port 5432, and health options (`pg_isready`, interval, retries) so tests start only when it is ready; `DATABASE_URL` for the steps; checkout with `fetch-depth: 0`. **Last step** "test guard": `if: always() && github.event_name == 'pull_request'`, `working-directory: .`, passes with the T3 message when `contains(github.event.pull_request.labels.*.name, 'test-change-approved')`, otherwise runs `bash .claude/hooks/test-guard.sh --all` with `TEST_GUARD_BASE=origin/main` |
| `.claude/hooks/test-guard.sh`, `.claude/hooks/test-test-guard.sh` | T4. New guard tests first, seen red, then the change |
| `.claude/rules/backend.md` | writes go through `unit_of_work` only; Alembic runs as `uv run python -m alembic`; helpers run as `uv run python -m tools.<name>` (F2) |

`backend/Dockerfile` stays unchanged: it copies `app/`, so the migrations are in the image; running them from the image is a milestone 5 question.

### 4.3 The tables (only milestone 1 columns, Q1)

**Conventions** (settled by Claude in Q14, extended by F20):
- Ids are UUIDv7 from Python's own `uuid.uuid7()`. Two exceptions: `device.id` is a short text such as `nd-0001` (`interfaces.md` §1), and `app_user.id` is `text`, holding the login provider's user id (`openapi.yaml` types `user_id` as a string).
- Times are `timestamptz` through `UtcDateTime`. `created_at`, `updated_at`, `received_at`, `at` and `since` default to the database clock (`now()`).
- Fixed word lists are `text` plus a `CHECK` with the exact words of `openapi.yaml`.
- Every foreign-key column has an index (Postgres does not add one; Supabase skill `schema-foreign-key-indexes`). Foreign keys refuse deletes (the default, K11); nothing cascades.
- Names are lowercase snake_case.
- `created_at` is on every table; `updated_at` is on every table whose rows change (not on `occupancy_event`, `check_in`, `audit_log`, which only grow).
- **Building-owned rows** carry `tenant_id`, kept consistent by two-column keys (K8). Each target table has a unique (`id`, `tenant_id`) for this.

| Table | Columns (beyond `created_at` / `updated_at`) | Rules |
|---|---|---|
| `tenant` | `id`, `name`, `settings` jsonb, default `{}` | `settings` holds only a building's **own overrides**, under the names of `TenantSettings` in `openapi.yaml` (`check_in_grace_min`, `booking_gap_min`, `unknown_after_s` …). The defaults live in one place in code, written by the first slice that reads them (EC-16; F9). The seed writes `{}` |
| `lot` | `id`, `tenant_id`, `name`, `timezone` (for example `Asia/Jakarta`) | — |
| `bay` | `id`, `tenant_id`, `lot_id`, `label`, `kind` (`car` / `motorcycle` / `disabled`), `is_active` (default true) | (`lot_id`, `tenant_id`) → `lot`; unique (`lot_id`, `label`) (K9) |
| `device` | `id` text, `tenant_id`, `lot_id`, `role` (`sensor` / `indicator` / `both`), `firmware_version` (nullable), `last_heartbeat_at` (nullable), `status` (`provisioned` / `online` / `offline` / `disabled`) | (`lot_id`, `tenant_id`) → `lot` |
| `device_bay` | `device_id`, `bay_id`, `tenant_id`, `channel` (0 to 7, K15), `function` (`sense` / `indicate`) | primary key (`device_id`, `channel`, `function`) (K10); (`device_id`, `tenant_id`) → `device`; (`bay_id`, `tenant_id`) → `bay` |
| `app_user` | `id` text, `email`, `display_name`, `is_platform_admin` (default false), `deleted_at` (nullable) | unique `lower(email)` where `deleted_at` is null (K17, Q17); the email is stored as typed. Not building-owned: one driver account works in any building |
| `tenant_operator` | `user_id`, `tenant_id`, `role` (`owner` / `staff`) | primary key (`user_id`, `tenant_id`) |
| `vehicle` | `id`, `owner_user_id`, `plate` (normalised: uppercase, no spaces or hyphens), `plate_display` (as typed), `kind` (`car` / `motorcycle`), `colour` (nullable), `deleted_at` (nullable) | unique `plate` where `deleted_at` is null (K12); `CHECK` that `plate` is normalised and not empty (K16). Not building-owned |
| `reservation` | `id`, `tenant_id`, `bay_id`, `vehicle_id`, `user_id`, `starts_at`, `ends_at`, `blocked_until` (end plus the gap, saved per booking, ADR-012), `status` (`pending` / `active` / `completed` / `cancelled` / `missed` / `expired`) | `starts_at < ends_at <= blocked_until` (K7); (`bay_id`, `tenant_id`) → `bay`; **exclusion rule** `EXCLUDE USING gist (bay_id WITH =, tstzrange(starts_at, blocked_until, '[)') WITH &&) WHERE (status IN ('pending', 'active'))` (K1 to K3); **unique `vehicle_id` where status in (`pending`, `active`)** (K4). No `checked_in_at` column: the API derives it from `check_in`, so the fact is stored once (EC-9) |
| `check_in` | `id`, `tenant_id`, `reservation_id`, `bay_id`, `kind` (`in` / `out`), `method` (`qr` / `app` / `staff`), `at` | (`reservation_id`, `tenant_id`) → `reservation`; (`bay_id`, `tenant_id`) → `bay` |
| `occupancy_event` | `id`, `tenant_id`, `bay_id`, `occupied`, `source` (`sensor` / `camera` / `manual` / `reservation`), `device_id` (nullable), `device_seq` (nullable; the MQTT `seq`), `actor_user_id` (nullable), `device_ts` (nullable), `received_at`, `payload` jsonb | (`bay_id`, `tenant_id`) → `bay`; (`device_id`, `tenant_id`) → `device`; index (`bay_id`, `received_at`) |
| `bay_state` | `bay_id` (primary key), `tenant_id`, `state` (the six states of ADR-008), `occupied` (empty while `unknown` before any input), `overstay` (default false), `reservation_id` (nullable), `since`, `source` (empty before any input), `confidence` (empty, or 0 to 1, K15), `sv` (state version, default 0) | (`bay_id`, `tenant_id`) → `bay`; (`reservation_id`, `tenant_id`) → `reservation` |
| `audit_log` | `id`, `tenant_id`, `actor_user_id`, `action`, `target_type`, `target_id` text, `before` jsonb, `after` jsonb, `at` | — |

**Not in migration 001** (Q1): `lot.layout`, `bay.position`, `bay.floor`, `bay.access_point`, `reservation.moved_from_bay_id`, `app_user.move_preference` (all M2); `device.secret_hash` and `device.name` (provisioning, M4; `name` is optional in `DeviceCreate`); the tables `invite`, `notification`, `access_event` and push tokens (their own slices). A device watching a bay of *another lot* of the same building is not refused by the database (only buildings are); the device API in M4 checks it. If slice 3 needs "the previous state" for `unknown`, it adds a column in its own migration.

### 4.4 Docs changed in part B

| File | Change |
|---|---|
| `docs/interfaces.md` §D and `docs/openapi.yaml` `BayState` | `occupied`, `source` and `confidence` may be empty (`null`) while a bay is `unknown` and has had no input yet (Q15, F9; Matthew's word). The fields stay in every message; only their value may be empty. No app uses the contract yet (M2), so nothing else changes |
| `docs/milestone-1.md` | row 2 done, its Verify with `python -m alembic` and `python -m tools.seed`; row 10: the CI Postgres box and the test guard step moved to slice 2; definition of done 1: copy `.env.example` to `.env` and set `POSTGRES_PASSWORD` (letters and digits); M1-5: helpers start with `uv run python -m tools.…` (F2, F15) |
| `docs/test-plan.md` §5 | the backend job now has a Postgres service and the test guard step; why (Q3, Q9) |
| `docs/edge-cases.md` | EC-6 and EC-12: "Open" replaced by what slice 2 decided; EC-12 keeps an open part for slice 4 (§11) |
| `docs/process/lessons.md` | the lessons lines; "Provisional decisions of slice 2" (§12) |
| `docs/process/workflow.md` §2 | one line: Postgres must run before the check command |
| `README.md` | "Run it": `.env`, the migration and seed commands |

## 5. Packages (approved by Matthew, 22 Dec 2026, Q4 and Q8)

| Package | Kind | Why | Helpers it brings (resolved 22 Dec) |
|---|---|---|---|
| `sqlalchemy` | runtime | tables as typed Python classes; safe queries | `typing-extensions` (already there) |
| `alembic` | runtime | migrations as numbered history, `downgrade`, `check` | `mako`, `markupsafe` |
| `psycopg[binary]` | runtime | the Postgres driver (sync and async) | `psycopg-binary`, `tzdata` |
| `pydantic-settings` | runtime | settings from the environment or `.env`, with a clear error when one is missing | `python-dotenv` (`pydantic` and `typing-inspection` are already there) |

Versions as resolved on 22 Dec: SQLAlchemy 2.1.10, Alembic 1.20.1, psycopg 3.3.10, pydantic-settings 2.16.4. `uv.lock` pins the exact ones. **Any other package: stop and ask.** No `testcontainers` (Q3), no `pytest-asyncio` (Q2: sync).

**Standard tools used, so nothing is written by hand:** `uuid.uuid7()` (Python 3.14); SQLAlchemy's `ExcludeConstraint`, `TypeDecorator` and `postgresql.insert(...).on_conflict_do_update` / `on_conflict_do_nothing`; `sqlalchemy.engine.make_url` and `URL.set` (the test addresses); Alembic's `command.upgrade`, `downgrade` and `check`; `contextlib.contextmanager` (the unit of work); pydantic-settings' `BaseSettings` and its `.env` support, including `${…}` filling-in; psycopg's `connect_timeout`; `tokenize` for U3 (as C6 in slice 1).

## 6. Pattern files (later slices copy these)

| File | Example for |
|---|---|
| `app/db/session.py` | every database write: `with unit_of_work(engine) as db:` |
| `app/db/models.py` | every table: typed columns, checks with the exact words, two-column keys |
| `app/db/migrations/versions/0001_schema_v1.py` | every migration: generated draft, finished by hand, a real `downgrade` |
| `app/settings.py` | every setting, through `load_settings()` |
| `tests/conftest.py` | every database test: its own test database, empty tables per test, a clear message when Postgres is missing |
| `tests/integration/test_constraints.py` | every database-rule test: one table of cases |
| `tools/seed.py` | every helper script: `python -m tools.…`, refuses a non-local database, can run twice |

Routes stay plain `def` (Q2: sync).

## 7. Out of scope

| Not now | When |
|---|---|
| Any route that reads or writes bookings, bays or users | slices 6 and 7 |
| Turning database refusals into `409 bay_overlap`, `vehicle_busy` and other problem details | slice 6 |
| "At most N upcoming bookings per account" (a counting rule; needs code with a lock, not a constraint) | slice 6 |
| Saving sensor messages; "event first, or all or nothing?" | slice 4 (§11) |
| Async database access | not planned (Q2) |
| Row Level Security as a second wall between buildings | slice 5 or M5 (§11) |
| A limited database user for the app instead of `postgres` | M5 (§11) |
| Running migrations from the Docker image or on Supabase | M5 |
| The M2 and M4 columns and the four extra tables | M2, M4 and their own slices (Q1) |
| A paused (not stopped) Postgres container hanging `/healthz` | later, if seen (F20 note) |
| Mutation testing (`mutmut`) | an idea for the slice 3 review (Q10) |
| The S1-1 ask-rule investigation | its own session; part B uses Manual mode instead (F16) |

## 8. Risk level

**High** for migration 001, `.github/workflows/backend.yml`, `docker-compose.yml`, `pyproject.toml`, `app/settings.py` (it handles the password) and the test guard: Matthew reads every line, and the migration is read once more on another day before it is merged (ADR-013: "a cheaper model may write a migration; it is still reviewed as high risk"). **Medium** for the rest.

## 9. What this slice must also prove

| # | Proof |
|---|---|
| P1 | The panel shows **Manual** at the start of part B (F16). Every edit and command of part B is approved by Matthew |
| P2 | Under Smart App Control: `uv run python -m alembic --help` runs, and `uv run python -c "import psycopg; print(psycopg.pq.__impl__)"` prints `binary` (F19). If either is blocked: stop and ask. **Result, 24 Dec:** Smart App Control blocks the library inside `psycopg[binary]` (3.3.11 and 3.3.10). Matthew chose to keep the packages and set the Windows user variable `PSYCOPG_IMPL=python`: the driver runs in `python` mode with the `libpq` of PostgreSQL 18, and nothing is blocked. CI and Docker (Linux) keep the bundled library |
| P3 | `/context` after the Supabase skill: its real cost is recorded in `docs/process/claude-code-setup.md` §4.5 |
| P4 | M4 seen red once (a column added to a model without a migration), then undone |
| P5 | T2 and T3 on a throwaway branch after part B is merged (the guard compares with `main`), as in slice 1 §9 |
| P6 | The `api` container started with `docker compose up --build` answers `"db": true` (it reaches Postgres by the name `postgres`) |

## 10. Learn note

- **Tables and keys:** a table is one kind of thing; a key links rows, and the database refuses a link to nothing. The database is the last guard that no code path can skip.
- **Why `bay_state` is separate from `occupancy_event`:** the diary (every event, append-only) is the truth and the history; the whiteboard (one row per bay) is a fast answer to "what is it now". The whiteboard can always be rebuilt from the diary (FR-OCC-08); slice 3 tests exactly that.
- **Migrations as history:** like commits for the database. Never edit one that has been applied; add the next one.
- **A rule inside the database beats "check, then save":** two requests can both check before either saves (seen live, 22 Dec). Postgres's exclusion rule saves only one of them (manual §8.17.10). The other is usually refused after waiting, and sometimes gets a deadlock error instead (§11, item 7).
- **Unit of work:** one action is saved all at once or not at all; one small module does it, so no route can forget.
- **Settings never echo secrets:** a helpful error message can leak a password (seen live, 22 Dec, with a fake one).

## 11. Open items raised by this slice (to the handover)

1. Slice 4: a sensor message, save the raw event even if the bay update fails, or all or nothing with the broker resending (architecture F4)? The same message can also arrive twice, and the database saves both; `seq` starts again at every boot, so it cannot be a unique key.
2. Slice 6: the counting rule ("at most 3 upcoming") needs code with a row lock.
3. Slice 5 or M5: Row Level Security as a second wall (Supabase skill `security-rls-basics`).
4. M5: a least-privilege database user for the app (skill `security-privileges`); Supabase's Postgres version and `btree_gist` (`select name from pg_available_extensions`); psycopg's production install form (its docs prefer a locally built one).
5. M2: push messages never inside a request (Q2).
6. M4: the device API refuses mapping a device to a bay of another lot (§4.3).
7. Slice 6: two bookings of one bay at the same moment always save only one, but the other can fail as `OperationalError` (deadlock) instead of `IntegrityError` (9 of 300 races in review). The API must answer 409 `bay_overlap` for both, or try again once.
8. Slice 4 (the first real writers): U3 finds `.commit(` only; also catch `engine.begin()` and `session.begin()` outside `app/db/session.py`, without flagging tests.
9. Slice 3 review: the test guard does not see an expected answer on its own line inside a multi-line `assert`, or a row written inside `@pytest.mark.parametrize`.
10. Own small pull request (needs the label): test C6 misses `# isort: off` and `skip_file`, `# ruff : disable[...]`, `# fmt: off` and `skip`.
11. Slice 6: the database accepts a plate with other signs, such as `D.1003.TST`, so one car could be registered twice (seen live in the second read of migration 001; K16 and FR-ACC-04 name only spaces and hyphens). The API must refuse anything except letters and digits after cleaning; then decide whether the database refuses it too (migration 002).
12. Slice 6: the database accepts a booking with another driver's car, and that car's owner then cannot book (seen live in the same read; FR-RES-02 does not name this check). The API must refuse a vehicle that is not the driver's own.
13. **Fixed 26 Dec, own small pull request:** the test guard missed a repeated line. It asked "is this text still somewhere in the file?", so when the same `assert` line stood twice in a file (`test_healthz.py`, twice `assert response.status_code == 200`), one of them could be weakened or deleted unseen, although T2 promises red. This was true for 15 of the 118 guarded lines, and for a second equal skip marker. Now each of these lines is compared within its own test, so an equal line in another test no longer counts as the same line, and moving a whole test is fine. A test class counts as one test. Renaming a test, or a helper with a check in it, is red. Still not seen: a check that stays in its test but no longer runs, for example under `if False:` or after a `return`. Also not seen: a check that stands below a multi-line string with a `def` at the left edge gets the wrong test name (2 of the 118 lines, in `test_code_rules.py`); changing it is red, unless a full copy of its test is added under a new name. For the slice 3 review, with item 9: let Python's own `ast` read the tests instead of `awk`.

## 12. Decisions of this slice (all provisional, P-1)

| # | Decision | Checkpoint | Signal that it was wrong |
|---|---|---|---|
| Q1 | Migration 001 = 13 tables, milestone 1 columns only | M2 planning | an M1 slice needs a left-out column, or waiting cost more than one migration |
| Q2 | Sync database access | slices 4, 8; M2 (push) | requests wait for a free worker; the sync-to-WebSocket hand-over grows beyond a few lines |
| Q3 | Tests use the Compose Postgres (laptop) and a CI service box, plus a version test | end of the build; slice 4 | "forgot to start Postgres" keeps costing time; leftovers between runs; parallel test runs |
| Q4 | `sqlalchemy`, `alembic`, `psycopg[binary]` | M5 (psycopg form); slice 6 (SQLModel) | a security notice for the bundled client library; fields written twice become a burden |
| Q5 | The database refuses overlapping bookings and a car booked twice | slice 6 | a rule a constraint cannot express; Supabase lacks `btree_gist` |
| Q6 | One `unit_of_work` module, the only place that commits | slices 4, 6 | a path needs to commit halfway; blocks stay open long |
| Q7 | `db` in `/healthz` is real; A1 keeps its answers | slice 4 | `/healthz` gets slow; "db true" while bookings fail |
| Q8 | `pydantic-settings`, one `DATABASE_URL` with a port, no default, values never printed | slice 5 | the class stays at one or two fields through M1; `.env` surprises on Windows |
| Q9 | Test guard in CI, blocking, label `test-change-approved` | slice 3 review (N-7) | the label becomes a reflex, or the guard never fires in M1 |
| Q10 | The guard also watches capitals lists and constants in tests | slice 3 review (N-7) | false alarms from rewrapped rows become common |
| Q11 | Seed: repeatable, refuses non-local, bays start `unknown`, never resets `sv` | slice 4; M4 | a remote bench database must be seeded (then a deliberate flag, never a silent default) |
| Q12 | No Postgres → database tests fail with one message, nothing skipped | end of the build | a quick run without Docker is often needed (then a named quick command) |
| Q13 | `psql` inside the Postgres box, plus the count test | Matthew's review, step 3 | browsing many rows is wanted (then a viewer) |
| Q14 | All examples of §3, including those proposed by Claude | the build (a missing case stops the build) | a case appears that §3 does not cover |
| Q15 / F2 | Helpers run as `uv run python -m tools.<name>` | slice 4 (`sim_node`) | a helper needs to run from outside `backend/` |
| Q15 / F9 | `occupied`, `source`, `confidence` may be empty while a bay is `unknown` (contract change) | M2 (the app reads it) | the app has to special-case empty values often (then a different "no data yet" shape) |
| Q15 / F16 | Part B in Manual mode | end of part B | so many prompts that approving becomes a reflex (then fix S1-1 and go back to ask rules) |
| Q15 / F17 | Email unique only among accounts that are not deleted | M2 (sign-up) | the login provider treats a returning email as the old account |
| Q16 (24 Dec, found in the build) | `pool_pre_ping`: a kept connection is tested before reuse | slice 6 | database calls are measurably slow because of the extra question |
| Q17 (24 Dec, review) | One account per email, capitals ignored | slice 5 (login) | Supabase Auth keeps two spellings as two users, so the second sign-up fails in our database |

## 13. Done when

1. The check command is green on the laptop and in CI, with Postgres.
2. Every example in §3 is proved (test or by hand, as its row says), M4 was seen red, and T2/T3 were seen after the merge.
3. The rows of §9 are proved or written down as open.
4. Matthew reviewed it with `docs/process/workflow.md` §2c and explained it in five sentences.
5. The lessons lines and the provisional decisions are in `docs/process/lessons.md`.
