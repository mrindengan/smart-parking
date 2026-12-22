# SPEC: slice M1-01, the skeleton

**Status:** approved by Matthew, 19 Dec 2026, after a spec attack (12 findings, all handled)
**Sources:** `docs/milestone-1.md` §4 row 1, ADR-004, ADR-010, ADR-013, `docs/edge-cases.md`

## In plain words

We build an almost empty backend. It cannot book or park anything. It proves three things:

1. The program starts and answers when you ask "are you OK?" (the health check).
2. One command starts the backend, the database and the message broker on the laptop.
3. GitHub checks every change by itself and shows green or red.

Everything after this slice is added to this skeleton, and later slices copy its files as examples. That is why the small things matter here.

**What you will see when it is done:** a page in your browser with `"status": "degraded"`, and a pull request with a green check.

## 1. Goal

A backend skeleton that runs on the laptop and in Docker, with one check command that is the same on the laptop and in CI.

Two pull requests, in this order:

| Part | Branch | What |
|---|---|---|
| A | `chore/m1-01-remove-v1` | Removes the v1 app from `main`; adds the licence files and a `.gitignore` for v2 |
| B | `feat/m1-01-skeleton` | Builds the backend skeleton and the CI |

## 2. Check command

From `backend/`:

```
uv run ruff check . && uv run ruff format --check . && uv run python -m pyright && uv run python -m pytest
```

CI runs the same four commands as separate steps, after `uv sync --locked`.

## 3. Rules and examples

**Rule A: the health check tells the truth.**

| # | WHEN | THEN | Proved by |
|---|---|---|---|
| A1 | `GET /healthz` is called and nothing is connected | 200 with `{"status": "degraded", "db": false, "broker": false, "last_event_age_s": null}` | test |
| A2 | database and broker are both connected | the status is `ok`; if either one is missing, it is `degraded` (all four combinations) | test of the status function |
| A3 | the Postgres container is stopped | the API keeps running and `/healthz` still answers 200 | by hand |
| A4 | an unknown address is called, for example `/nope` | 404, and the API keeps running | test |
| A5 | `GET /v1/healthz` is called | 404: the health check has no version prefix | test |

The API never sends `down`: an API that is down cannot answer.

**Rule B: one command starts everything, only for this laptop.**

| # | WHEN | THEN | Proved by |
|---|---|---|---|
| B1 | `.env` has a password and `docker compose up --build` runs in `backend/` | `api`, `postgres` and `mosquitto` run, and `http://localhost:8000/healthz` gives the answer of A1 | by hand |
| B2 | `.env` is missing, or the password is empty | Compose stops before starting anything, and the message names `POSTGRES_PASSWORD` and `.env.example` | by hand |
| B3 | another device on the Wi-Fi tries port 8000, 5433 or 1883 | no connection: every port is published on `127.0.0.1` only | `docker compose ps` shows `127.0.0.1:` before every port |
| B4 | one of these ports is already in use | Compose stops with an error that names the port; nothing picks another port by itself | by hand, once, for port 8000 |
| B5 | daily work: `docker compose up -d postgres mosquitto`, then `uv run python -m uvicorn app.main:create_app --factory --reload` | the same answer as A1, and a saved code change restarts the API | by hand |

**Rule C: bad code turns the check red.** Each row is a test that gives ruff a small piece of bad code.

| # | WHEN | THEN |
|---|---|---|
| C1 | a file in `app/domain/` imports `fastapi`, `starlette`, `sqlalchemy` or `paho`, or reads the clock (`time.time`, `time.monotonic`, `datetime.now`, `datetime.utcnow`, `date.today`) | TID251, and the message says where the code belongs, or "pass `now` in as an argument" |
| C2 | the same code is in another folder, for example `app/api/` | no TID251 |
| C3 | code has a bare `except:` / an `except Exception` that hides the error / `except ValueError: pass` | E722 / BLE001 / S110 |
| C4 | code has `# type: ignore` or `# noqa` without a rule code | PGH003 / PGH004 |
| C5 | an argument or return value has the type `Any` | ANN401 |
| C6 | a suppression has no reason on the same line | our own test fails and names the file and line |
| C7 | a suppression has a reason, for example `# noqa: BLE001  # why: the last guard before the thread ends` | accepted |

How these tests run ruff: `[sys.executable, "-m", "ruff", "check", "--output-format", "json", "--stdin-filename", "app/domain/x.py", "-"]` with `backend/` as the working folder, so the real `pyproject.toml` is tested and no bad file is ever written. Each test first checks that the exit code is 0 or 1 (2 means ruff itself failed), then compares the exact set of codes.

**Rule D: GitHub checks every pull request.**

| # | WHEN | THEN | Proved by |
|---|---|---|---|
| D1 | a test fails | the pull request shows a red cross | Matthew breaks one test on purpose in part B, pushes, sees red, then fixes it |
| D2 | a pull request changes only docs | the check still runs and can be green (so it can be made required) | no path filter in the workflow |
| D3 | a file in `app/` has a type error | the Pyright step is red | seen once on the laptop, then undone |

## 4. What to build

### Part A: remove v1

Matthew types the removal, because Claude may not run it: `git rm -r lib android ios web windows macos linux assets test .github/prompts pubspec.yaml pubspec.lock analysis_options.yaml devtools_options.yaml firebase.json diagram.puml .metadata Could coreLibraryDesugaring`

- **Remove:** `lib/`, `android/`, `ios/`, `web/`, `windows/`, `macos/`, `linux/`, `assets/`, `test/`, `pubspec.yaml`, `pubspec.lock`, `analysis_options.yaml`, `devtools_options.yaml`, `firebase.json`, `diagram.puml`, `.metadata`, `Could`, `coreLibraryDesugaring`, `.github/prompts/`. All of it stays on branch `v1` and tag `v1.0-capstone`.
- **Keep:** `.claude/`, `docs/`, `CLAUDE.md`, `README.md`, `.vscode/settings.json`.
- **Add:** `LICENSE` (MIT, `Copyright (c) 2025-2026 Matthew Rindengan`), `docs/LICENSE` (CC-BY-4.0: download `https://creativecommons.org/licenses/by/4.0/legalcode.txt`, never write it from memory), one licence line in `docs/README.md`.
- **`.gitignore`, rewritten:** keeps `private/` and `.claude/settings.local.json`; adds `.env`, `.env.*` (but not `.env.example`), `*.key`, `*.jks`, `*.keystore`, `key.properties`, `google-services.json`, `firebase_options.dart`, and the Python folders (`.venv/`, `__pycache__/`, `.pytest_cache/`, `.ruff_cache/`). The Flutter lines return with M2.
- **`README.md`:** the status note and the licence section no longer say that v1 is in this folder or that the licence files are missing.

### Part B: the skeleton

| File | What |
|---|---|
| `backend/pyproject.toml` | `requires-python = ">=3.14,<3.15"`, `[tool.uv] package = false`, packages (§5), ruff, pyright (standard mode, `app` and `tests`), pytest (`testpaths`, `filterwarnings = ["error"]`) |
| `backend/uv.lock`, `backend/.python-version` | exact versions; `3.14` |
| `backend/app/main.py` | `create_app()`: makes the FastAPI app and adds the health router. No module-level app, no lifespan yet |
| `backend/app/obs/health.py` | the `Health` model (fields as in `openapi.yaml`; `status` is `Literal["ok", "degraded"]`; without the optional `version`), the status function, the router |
| `backend/app/domain/__init__.py` | empty; the folder exists so that its rule exists. `app/` and `app/obs/` also get an `__init__.py` |
| `backend/tests/contract/test_healthz.py` | A1, A4, A5 |
| `backend/tests/unit/test_health_status.py` | A2 |
| `backend/tests/unit/test_code_rules.py` | C1 to C7 |
| `backend/Dockerfile`, `backend/.dockerignore` | `python:3.14-slim-trixie`; `uv` copied from `ghcr.io/astral-sh/uv:0.13.16`; `uv sync --locked --no-dev`; runs as a normal user, not root. `CMD` uses the installed environment directly: `["/app/.venv/bin/python", "-m", "uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]`, not `uv run`, which would try to install again at start. `.dockerignore` lists at least `.venv`, `.env*`, `__pycache__`, `.pytest_cache`, `.ruff_cache`, so the Windows environment and the password never enter the image |
| `backend/docker-compose.yml` | `api`, `postgres` (`postgres:16`, named volume), `mosquitto` (`eclipse-mosquitto:2`). Ports: `127.0.0.1:8000:8000`, `127.0.0.1:5433:5432`, `127.0.0.1:1883:1883`. Postgres uses 5433 on the laptop because another Postgres (a Windows service) already uses 5432. Password as `${POSTGRES_PASSWORD:?…}`. `api` does not wait for the others (A3) |
| `backend/mosquitto.conf` | `listener 1883`, `allow_anonymous true`, with a comment: laptop only; slice 4 adds the login |
| `backend/.env.example` | `POSTGRES_PASSWORD=` with no value (NFR-SEC-01) |
| `.github/workflows/backend.yml` | on every pull request and on push to `main`; `contents: read`; a time limit of 10 minutes; one job named `backend`; `actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1` (v7.0.1) and `astral-sh/setup-uv@1db35dd8eee11c5894872e0b383ae6c406cf738d` (v10.4.0) with uv `0.13.16`; uv installs Python from `.python-version`; the four checks |
| `.claude/rules/backend.md` | the Windows line also names uvicorn: start it with `python -m` |
| `.github/pull_request_template.md` | the text from `docs/process/git-plan.md` §5 |
| `.claude/settings.json` | one ask rule corrected: `./docker-compose.yml` → `./backend/docker-compose.yml` (Matthew approved it on 19 Dec; the edit still asks) |

**Ruff settings (note N-5).** Add to ruff's default rules: `I`, `E722`, `BLE001`, `S110`, `PGH003`, `PGH004`, `ANN401`, `TID251`, `RUF100`. Also `flake8-bandit.check-typed-exception = true`, so that `except ValueError: pass` is caught too. The `domain/` ban is `banned-api` for the whole project plus `"!app/domain/**" = ["TID251"]` in `per-file-ignores`. Tried on 19 Dec 2026 with ruff 0.17.8: every rule fired on bad code, and the ban worked only inside `app/domain/`.

**The reason marker (C6, C7).** Ruff has no rule that asks for a reason, so a small test does it. A suppression is any comment that contains `noqa`, `type: ignore`, `pyright:` or `ruff:`, in any capitals, and with any spaces after the colon (`# NOQA`, `# type:ignore` count too; ruff and Pyright accept those spellings). *Added 22 Dec 2026 after the reviewer found that the exact-text match could be dodged; Matthew chose "this slice".* It needs `# why: ` and some text after it on the same line. The test reads comments with `tokenize`, so text inside strings does not count, and it checks every `.py` file in `backend/` outside `.venv`.

**Docs changed in part B**

| File | Change |
|---|---|
| `docs/openapi.yaml` | `/healthz` gets its own `servers` entry without `/v1`; `down` leaves the `status` list, because it is never sent |
| `docs/interfaces.md` §B | one sentence: `/healthz` has no `/v1` prefix |
| `docs/architecture.md` §7.1 | the API in Docker has no hot reload; daily work uses uvicorn on the laptop; ports are laptop-only for now, and opening them for a phone or a node is decided in M2 and M3 |
| `docs/test-plan.md` §5 | the backend workflow has no path filter, and why |
| `docs/milestone-1.md` | definition of done 1 gets the `.env` step; `uv run python -m pytest`; row 1 done |
| `README.md` | status, and "Run it": copy `.env.example`, set a password, `docker compose up --build` |

## 5. Packages (approved by Matthew, 19 Dec 2026)

| Package | Kind | Why |
|---|---|---|
| `fastapi`, `uvicorn` | runtime | the web framework and the server that runs it |
| `pytest`, `httpx2`, `ruff`, `pyright` | dev | tests, the test client, lint and format, types |

`httpx2`, not `httpx`: with `httpx` the test client gives a deprecation warning, and our tests treat warnings as errors (tried 19 Dec 2026, FastAPI 0.168.3). Any other package: stop and ask.

**Standard libraries used, so nothing is written by hand:** `tokenize` (find comments), `subprocess` and `sys` (run ruff inside a test), `pathlib`. Pydantic, which comes with FastAPI, describes the answer of the health check.

## 6. Pattern files (later slices copy these)

| File | Example for |
|---|---|
| `app/obs/health.py` | every route: a typed response model, a thin route, the rule in a plain function |
| `tests/contract/test_healthz.py` | every API test |
| `tests/unit/test_health_status.py` | every rule test: one table of cases |
| `app/main.py` | how a router is added |

Routes are plain `def`, not `async def`, until slice 2 decides how we talk to the database.

Tests make a new app with `create_app()` each time, so no test depends on another.

## 7. Out of scope

| Not now | When |
|---|---|
| Database connection, settings class, models | slice 2; `db` becomes real there |
| Broker connection and login, scheduled jobs | slice 4; `broker` becomes real there |
| Our own error format (problem-details), roles on routes | slice 5. `/healthz` stays public. Until then a 404 has FastAPI's standard body |
| Sync or async database access | slice 2, a question for Matthew |
| The test guard as a CI step (ADR-013 part C) | slice 2: there is no test on `main` to guard before that. Open: how an approved test change gets through |
| Structured logs, request ids | open: no slice yet (NFR-OBS-01) |
| Building and starting the containers in CI, `pip-audit`, the OpenAPI comparison | slice 10 |
| The `version` field in the health answer | milestone 5 |
| `pytest-asyncio` settings and the paho import (ADR-013 E4 names slice 1) | the slice that first uses them; nothing in slice 1 does |
| `SECURITY.md`, `CONTRIBUTING.md`, `dependabot.yml`, the full portfolio README | after slice 1 / slice 11 |

## 8. Risk level

**High** for the workflow, Dockerfile, Compose file and `pyproject.toml` (CI and deploy files, `docs/process/research/06-recommendation.md` part 1): Matthew reads every line and looks again on another day. **Medium** for the rest of part B. Part A: check the list of removed files, not their content.

## 9. What this slice must also prove

| # | Proof |
|---|---|
| W-4 | `ruff`, `python -m pyright` and `python -m pytest` run from `backend/`'s own environment under Smart App Control. If one is blocked: stop and ask |
| S4-3 | the format hook with that environment: write a badly formatted file and see that the file changed |
| Secrets | Claude cannot read `backend/.env`; Git ignores it and does not ignore `.env.example`. If Claude may not write `.env.example` either, Matthew creates it |
| Ask rule | editing `backend/docker-compose.yml` asks first |
| After the merge: test guard | on a new branch, weaken one line in `backend/tests/`, see the guard stop Claude, undo it. Before the merge it stays silent, because it compares with `main` |
| After the merge (Matthew) | "require status checks" for the backend check on `main`; Dependabot security updates on (`git-plan.md` G-6) |

## 10. Learn note

- **Container:** a box with a program and everything it needs, so it runs the same on any computer. **Compose** starts several boxes together from one file.
- **Health check:** the program reports on itself. It must say what is missing rather than say "fine"; a check that is always green is worse than none.
- **CI:** a computer that is not yours runs the same checks, so "it works on my laptop" is not enough.

## 11. Done when

1. The check command is green on the laptop and in CI.
2. Every example in §3 is proved, and D1 was seen red.
3. The rows of §9 are proved or written down as open.
4. Matthew reviewed it with `docs/process/workflow.md` §2c and explained it in five sentences.
5. The lessons lines are in `docs/process/lessons.md`.
