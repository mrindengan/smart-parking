# smart-parking v2

IoT smart-parking system for one real lot (~20 bays): ESP32-S3 sensor/indicator nodes → MQTT → FastAPI + Postgres → Flutter driver app (Android) and operator console (Flutter Web). Rebuild of a 2025 college project. Owner and sole developer: Matthew. Start with `docs/README.md`.

## Layout

- `backend/` — Python 3.14 + FastAPI service, Postgres, MQTT subscriber, WebSocket. Managed with `uv`.
- `app/` — not here yet, comes in M2. One Flutter project: `lib/driver/`, `lib/operator/`, `lib/shared/`. No cross-imports between driver and operator.
- `firmware/` — not here yet, comes in M3. PlatformIO (pioarduino platform, Arduino-ESP32 3.x). One firmware, `sensor` and `indicator` roles.
- `docs/` — requirements, architecture, ADRs, interface contracts, test plan, milestones.
- `.github/` — CI workflows and PR template.

## Commands (run from the folder named)

```
backend/   uv sync · uv run python -m coverage run -m pytest · uv run python -m coverage report · uv run ruff check . · uv run ruff format . · uv run python -m pyright
           docker compose up -d   (Postgres + Mosquitto + API for local dev)
app/       flutter pub get · flutter analyze · flutter test · flutter run
firmware/  pio run -e node_s3 · pio test -e native_test · pio run -e node_s3 -t upload
```

Every task has a verification command from this list. Run it before reporting done.

## Decisions are constraints

`docs/decisions.md` indexes accepted ADRs. Read it before proposing an alternative to anything listed there. Accepted ADRs are never edited; propose a new ADR that supersedes, and wait for Matthew's decision. Interface contracts in `docs/interfaces.md` are the source of truth for MQTT topics and REST/WebSocket payloads.

## Ask before

- Adding or upgrading any package (Python, Dart, PlatformIO library) — every one, including dev-only tools.
- Adding an MCP server, plugin or skill (rules in ADR-013 part E).
- Changing wiring, GPIO pins, power assumptions, or anything that touches the physical install.
- Changing firmware offline behaviour, provisioning, or TLS settings.
- Changing the broker, database, hosting, or auth provider.
- Editing a protected path (see below). Say which file and why; Matthew unlocks it.

## Stop and ask (loops, ADR-013)

- The same failure comes back a third time.
- You want to change or delete an existing test. Tests are the check; Matthew decides if a test is wrong.
- `docs/interfaces.md` and the slice's `SPEC.md` disagree.
- A case the SPEC does not cover. Matthew chooses: into this slice (SPEC.md updated, test first) or later (an open item).
- Anything hits an ask or deny rule, or the Git guard.
- A task has no check command yet: ask for one before building.

## Protected paths

The enforced lists live in `.claude/settings.json`. **Never** (`deny`): `docs/decisions/` and real `.env*` files. **Ask first** (`ask`): new migrations, `firmware/platformio.ini`, the pin map, CI files, `docker-compose.yml`, `pyproject.toml`, hooks and settings. **Never, although no rule there blocks it:** editing an applied migration, other credential files, the `v1` branch.

## Git

- Matthew runs every `git add`, `git commit`, `git push` and opens every PR himself. Claude never runs them. Claude gives **one Git command per message**, says what output to expect, and waits for the pasted result. Commit and PR texts go in `private/` files.
- Claude may only read with Git (`status`, `diff`, `log`, `show`). The Git guard blocks other Git command text in a Bash command, even inside `echo`: write notes with the Write tool.
- One branch per vertical slice; PRs into `main`; no direct commits to `main`.
- Conventional Commits, scope = folder: `feat(backend): …`, `fix(firmware): …`, `docs(decisions): …`, `chore: …`.
- No secrets, keys, or `firebase_options`-style config in any commit.

## Scale guard

One service, one database, one broker, 20 bays. If a change needs a message queue beyond MQTT, a second service, Kubernetes, or a cache layer, stop and ask — the answer is probably "not for this lot".

## Working style

- **Everything is provisional** (learning project). Reason each recommendation on its merits: the need, what production teams do and why, then the fit for this project's users and usage. "Already planned" is never a reason. Give a checkpoint and a signal that would change it. Be ready for big and small changes: one place per rule and number, save the raw facts, no switches nobody asked for.
- **Plain words, one question at a time** (in `grilling` too), about what Matthew wants to see. A "yes" may hide "I don't understand": then show it live. No quiz questions. Reviewing a slice: `docs/process/workflow.md` §2c.
- **Think first.** State assumptions before coding. If the request has two readings, show both. If something is unclear, stop and ask; do not fill gaps.
- **Simplicity.** Only what was asked. No speculative abstractions, no unrequested configurability. If it could be half the lines, rewrite it.
- **Surgical = the smallest change that fixes the cause.** If the cause is outside the task, stop and ask; don't patch around it. Do not "improve" nearby code or comments. Remove only the dead code your own change created.
- **Goal-driven.** Turn each task into a check that can be run: a test, a build, a replayed message. Plan as `step → verify`.
- Explain what each change does and the design idea behind it in a few lines; Matthew is learning system design, not Dart or C syntax.
- Small, reviewable diffs. Delete scratch files and temporary code before finishing.
- English everywhere: code, comments, commits, docs, UI strings.
- **Borrowed skills** (`grilling`, `tdd`, `codebase-design`, `diagnosing-bugs`) are unchanged copies, so some lines do not fit this project. This file wins: ask before deleting an existing test, stop at the third repeat of a failure, and give Matthew any Git command that changes something (`git bisect` included). In `tdd`, the approved SPEC.md is the yes for where tests go: list the places, do not ask.
- Where a borrowed skill says `GLOSSARY.md`, read `docs/glossary.md`.
- When a borrowed skill asks for sub-agents, only `Explore` and `Plan` are allowed. Look a fact up yourself when a few reads will do; start a helper only for a wide search. Run the parallel designs in `DESIGN-IT-TWICE.md` only when Matthew asks for them.

## Keep this file short

Under 80 lines. Only facts Claude cannot derive from the code. Procedures and domain knowledge go in `.claude/skills/`; folder-specific rules go in `.claude/rules/` with a `paths:` filter (ADR-013). Prune at the end of every milestone.
