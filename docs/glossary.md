# Glossary — plain-language definitions

Terms as they are used in this project. Added to as they come up; one or two sentences each, with the smart-parking example.

**ADR (Architecture Decision Record)** — One short document per decision: context, options, choice, consequences. Numbered, never edited after acceptance; superseded by a newer one instead.

**ACL (MQTT)** — Broker rules saying which client may publish or subscribe to which topics. Lets device B3 be unable to pretend to be device B4.

**Authentication (authn)** — Proving *who* you are: password, Google login, device secret. Separate from authorization.

**Identity provider (IdP)** — A service whose only job is logins: passwords, verification emails, resets, social login. Hands the app a signed token saying "this is user 123". Supabase Auth, Auth0, Clerk are IdPs.

**JWT (JSON Web Token)** — A signed, time-limited note issued after login. The app sends it with every request; the backend checks the signature and reads the user id. Standardised, so any backend can verify tokens from any IdP.

**MFA** — Multi-factor authentication: a second proof at login, usually a code on a phone.

**mTLS (mutual TLS)** — Both sides present certificates. The strongest way for a device to prove identity; heavier to set up than a username/password.

**RBAC (role-based access control)** — Permissions belong to roles (`driver`, `staff`, `owner`); people get roles. The simplest model that still scales to "one building, a few staff".

**API** — The set of URLs or messages that apps and devices use to talk to the backend. "POST /reservations" is one API call. The API is the backend's public face; everything behind it can change without the apps noticing.

**Backend** — Everything that is not on the phone, in the browser, or on the ESP32: database, rules, API. v1 had a database but no backend logic of its own.

**BaaS (Backend-as-a-Service)** — A vendor product that bundles database, login, realtime and hosting (Firebase, Supabase). Less to write, more dependence on the vendor.

**Broker (MQTT)** — The server in the middle of MQTT: devices publish messages to topics, the backend subscribes. Devices never talk to the database directly.

**Captive portal** — A device opens its own Wi-Fi hotspot with a setup web page for first-time configuration (like a hotel login page). Used to enter Wi-Fi and device credentials without hard-coding them.

**ESP-IDF** — Espressif's official C framework for ESP32 chips, based on FreeRTOS. The Arduino-ESP32 core is built on top of it, so ESP-IDF functions are callable from Arduino code.

**Hardware-in-the-loop (HIL)** — Testing firmware on the real board with real (or simulated) inputs, as opposed to host unit tests that run on the laptop.

**NVS (non-volatile storage)** — A small key-value area in the ESP32's flash for configuration that must survive reboot: Wi-Fi, device id, secret.

**PlatformIO** — A build system in VS Code that manages boards, frameworks, pinned library versions and tests from one `platformio.ini`. The community *pioarduino* fork provides the Arduino-ESP32 3.x platform.

**Toolchain** — Compiler, build system, flasher and editor that turn source code into a binary running on the chip.

**Watchdog** — A hardware timer that reboots the chip if the firmware stops "petting" it, so a hung device recovers on its own.

**Cross-platform framework** — One codebase that builds for several platforms (Flutter, React Native, Kotlin Multiplatform). Opposite: *native* (Kotlin for Android, Swift for iOS).

**PWA (progressive web app)** — A web app the browser can "install" so it opens like a desktop app. Handy for an operator console on a desk PC.

**SEO** — How well search engines can read a page. Irrelevant for anything behind a login, which is why Flutter Web's weakness there does not matter for the console.

**SPA (single-page app)** — A web app that loads once and then updates itself by calling the API. Dashboards are SPAs.

**State management** — How an app keeps and shares its in-memory data (who is logged in, the current bay list). In Flutter: Provider (v1), Riverpod, Bloc.

**Container (Docker)** — Your backend packaged with everything it needs so it runs identically on your laptop, a free host, or a paid server. The main tool for portability.

**Document database** — Stores free-form JSON documents (Firebase RTDB, Firestore). Flexible; relationships and rules must live in your code.

**MQTT** — Lightweight publish/subscribe protocol for IoT. A sensor node publishes `bays/B3/occupancy` with a small payload; anyone subscribed gets it. Standard between devices and backends.

**Relational database (SQL)** — Tables with rows, columns and enforced relationships: a reservation *must* reference a real bay and a real vehicle. Postgres is the standard open-source choice.

**Realtime** — Pushing changes to clients the moment they happen, instead of clients asking every few seconds. Needed for the live occupancy board.

**Audit log** — A record of *who did what, when* in the operator console. Example: "staff Dina overrode bay B3 to free at 14:02". Exists so disputes can be settled and mistakes traced.

**Authorization (authz)** — Deciding what a signed-in user is *allowed* to do. Different from authentication (proving who you are). v1 did it in the phone app by reading an `isAdmin` flag; v2 does it on the server, where the user can't change the answer.

**Bay state machine** — The fixed list of states a bay can be in and the allowed moves between them. v2 states: `free`, `reserved_empty`, `occupied_verified`, `occupied_unverified`, `wrong_bay`, `unknown`. A state machine stops impossible situations ("free but checked in") from existing.

**CI (Continuous Integration)** — A robot that runs your tests automatically every time you push code or open a pull request, and shows a green tick or a red cross. Catches "it worked on my laptop" problems.

**Debounce / hysteresis** — Ignoring a sensor's brief flickers. Debounce: the reading must hold for *N* seconds before the state changes. Hysteresis: use two thresholds (e.g. occupied below 60 cm, free above 90 cm) so a value hovering at the edge doesn't flip back and forth.

**Device identity / per-device credentials** — Each ESP32 node has its own name and its own secret, so the server knows *which* node is talking and can shut one off without affecting the others. v1 had none: any device could read anything.

**Entity / table** — One kind of thing we store (a bay, a vehicle). One table per entity, one row per instance.

**Event table vs state table** — An event table is append-only history ("sensor said occupied at 08:03"); a state table holds the current answer ("bay B3 is occupied_verified now"). Keep both: history for audit and analytics, state for fast reads.

**Foreign key (FK)** — A column that must match a primary key in another table. The database refuses a reservation that points at a bay that does not exist.

**OpenAPI** — A machine-readable description of a REST API. FastAPI generates it automatically; client code (Dart) can be generated from it so app and backend never disagree on field names.

**Primary key (PK)** — The column that uniquely identifies a row. We use UUIDv7 (time-ordered random ids).

**Topic (MQTT)** — A named channel such as `lots/L1/devices/D7/occupancy`. `+` matches one level, `#` matches everything below.

**Free tier** — The amount of a cloud service you can use for Rp 0 per month. Fine for a bench lot; limits (requests, storage, idle shutdown) must be known before relying on it.

**Heartbeat** — A tiny "I'm alive" message a device sends every few seconds. When heartbeats stop, the server marks the device offline and the indicator can show "unknown" instead of a stale colour.

**Interface contract** — A written agreement on exactly what messages two parts exchange (field names, types, meanings). Example: the sensor node sends `{bay: "B3", occupied: true, distance_cm: 48, ts: ...}`. Lets firmware and backend be built separately and still fit.

**Manual override** — An operator forcing a bay's state by hand. Recorded as an occupancy event with `source = manual` so it's visible in the audit log.

**Monitoring** — Something that tells a human when the system is unhealthy (a device offline for 10 minutes, errors rising). Different from logging, which just records.

**Multi-tenant** — One running system serving several separate customers (buildings) whose data never mixes. v2.0 is single-tenant but the data model keeps a `tenant` so a second building doesn't force a rewrite.

**Non-functional requirement (NFR)** — A requirement about *how* the system behaves rather than *what* it does: portability, uptime, response time, privacy. "Must migrate off free tier without a rewrite" is an NFR.

**OTA (over-the-air update)** — Updating firmware on a device over the network instead of plugging in a cable. v2.0 only *designs* the path (versioning, where binaries live); automating it can come later.

**Portability** — How easily the system moves from one hosting provider or database to another. Achieved by using standard interfaces (SQL, HTTP, MQTT) rather than one vendor's proprietary features.

**Pull request (PR)** — A proposal to merge changes from a branch into `main`, with a description and a diff others (or future you) can review. The unit of work in Git-based teams.

**Retention** — How long data is kept before it's deleted automatically. Example: driver history 12 months. A privacy requirement, not just housekeeping.

**Server owns the rules** — Business logic (conflicts, state changes, permissions) runs on a server you control, not inside the phone app or the device. v1 ran missed-check-in handling inside the phone app, so it only worked while someone had the app open.

**Source (of an occupancy event)** — Which thing claimed a bay changed state: `sensor`, `camera`, `manual`, `reservation`. Lets you trust some sources more than others and add new ones later.

**Unattended** — Running for days with nobody fixing it by hand. The real test of "production-quality".

**CLAUDE.md** — A markdown file Claude Code reads at the start of every session in a repo: commands, conventions, rules. It is *context, not enforcement* — Claude follows it like a new hire follows a team wiki. Anything that must be guaranteed is a hook, not a CLAUDE.md line.

**Nested CLAUDE.md** — A second CLAUDE.md inside a subfolder (`backend/CLAUDE.md`). Loaded only when Claude first touches a file in that subfolder, so firmware rules cost no context while working on the backend.

**Path-scoped rule** — A file in `.claude/rules/` with a `paths:` header listing file patterns; loads only when Claude works on a matching file. Same idea as a nested CLAUDE.md, keyed on file names instead of folders.

**Hook** — A shell command Claude Code runs automatically at a fixed moment (before a file edit, after a commit, at session start). Hooks are enforcement: "never edit accepted ADRs" is a wish in CLAUDE.md and a guarantee as a PreToolUse hook.

**Skill** — A folder with a `SKILL.md` describing one procedure or body of knowledge (how to write a migration, the MQTT contract conventions). Loaded only when invoked or judged relevant, so it costs nothing until used. Domain knowledge belongs in skills, not CLAUDE.md.

**Subagent** — A separate Claude instance with a fresh context, started for one job (explore the codebase, review a diff adversarially). Keeps the main conversation small and gives a second opinion that has not seen the work being produced.

**Monorepo** — One Git repository holding several sub-projects (`backend/`, `app/`, `firmware/`) instead of one repo each. Ours is a monorepo.

**AGENTS.md** — The tool-neutral open-standard equivalent of CLAUDE.md (Linux Foundation, 60k+ repos). Claude Code can read it, or a one-line `@AGENTS.md` import in CLAUDE.md shares one file across tools. Not used in v2 for now.

**Conventional Commits** — A commit-message format `type(scope): summary`, e.g. `feat(backend): add bay state machine`, `fix(firmware): reconnect backoff`. Types: feat, fix, docs, test, refactor, chore, ci. Machine-readable and self-explaining in `git log`.

**Progressive disclosure** — Give the agent a short file that *points* to detail ("for migrations read docs/migrations.md") instead of embedding the detail. The agent reads more only when the task needs it.

**Instruction budget** — The rough number of standing instructions a model follows reliably (commonly cited as 150–200). Claude Code's own system prompt uses part of it, so every CLAUDE.md line competes with the task itself.

**uv** — A fast Python package and project manager that pins exact dependency versions in a lockfile and runs commands in the right environment (`uv run python -m pytest`; the `python -m` form because Smart App Control blocks the `.exe` launchers on Matthew's laptop, W-4). Replaces pip + venv (+ poetry) in one tool.

**ruff** — A Python linter and formatter: flags likely mistakes and unused code, and formats files consistently. One tool instead of flake8 + isort + black.

**Linter** — A program that reads source code and reports probable errors, style violations and dead code without running it. Runs in CI so problems are caught before review.

**Spec Kit / constitution** — GitHub's spec-driven-development toolkit: a `constitution.md` of project principles the agent must respect, plus one `specs/NNN-feature/` folder per feature holding `spec.md`, `plan.md`, `tasks.md`. Our ADRs play the constitution role; our per-slice `SPEC.md` matches the per-feature folder.

**EARS (Easy Approach to Requirements Syntax)** — Four sentence shapes for requirements so each one is testable: *The system shall …* (always), *When X, the system shall …* (event), *While X, the system shall …* (state), *If X, then the system shall …* (unwanted case). Used throughout `requirements.md`.

**Functional vs non-functional requirement** — Functional: what the system does ("when a check-in arrives, set the bay to verified"). Non-functional: how well it does it (portable, secure, under Rp 0/month, recovers from outages).

**No-show / auto-release** — A driver reserves but never arrives. After the grace period the reservation is marked `missed` and the bay goes back to `free` for others. Standard behaviour in workplace parking apps.

**Overstay** — A car still in the bay after the reservation ended plus a grace period. The bay stays `occupied_verified` and gets an `overstay` flag; driver and operator are told (ADR-012).

**Emptied** — The bay was empty for at least 30 seconds, so the next car counts as a new one and its driver checks in again. A shorter gap is a **blink** of the sensor: the same car.

**Booking gap** — Empty time kept between two bookings on the same bay (default 15 min), so the next driver can be warned and moved if the first car is still there (ADR-012).

**Push notification / FCM** — A message the server sends to a phone even when the app is closed. FCM (Firebase Cloud Messaging) is Google's free delivery service for it. We use it only to deliver, not to store data or rules.

**Traceability** — Every requirement names the ADR it comes from, and every test names the requirement it checks, so a failing test leads back to a decision and a decision forward to its tests.

**Retention policy** — The written list of how long each kind of data is kept and when it is deleted. The Indonesian PDP Law sets no fixed periods; the controller (us) must define, publish and enforce its own.

**GR 33/2026** — Government Regulation No. 33 of 2026, the implementing regulation of the PDP Law, enacted 16 July 2026, in force 16 January 2027. Re-read before any real deployment.

**C4 model** — A way to draw software at four zoom levels: Context (the system and its users), Containers (the separately running parts), Components (inside one part), Code. `architecture.md` draws the first three.

**Container (C4 sense)** — A thing that runs on its own: the Flutter app, the FastAPI process, the Postgres database, the firmware on a node. Not the same as a Docker container, though our API service is also one of those.

**Sequence diagram** — A diagram reading top to bottom: who sends what to whom, in order. Used for "sensor change → indicator" and "reserve → check in".

**State diagram** — Boxes are states, arrows are allowed transitions with the event that causes each. The bay state machine from ADR-008 drawn as one.

**Pure function** — Code that takes inputs and returns an output without touching anything else (no database, no network, no clock). The bay state machine is one, so it can be tested with plain values.

**Planted mistake (mutation testing)** — Changing one line of the code on purpose to see whether a test turns red. If nothing turns red, a test is missing. It checks the tests, not the code.

**JWKS** — The identity provider's published set of public keys. The API fetches it once, caches it, and uses it to check JWT signatures without calling the provider on every request.

**Retained message (MQTT)** — A message the broker keeps and hands to any client that subscribes later. Bay states are retained, so a rebooting indicator gets the current colours immediately.

**Keep-alive ping** — A free external service that requests your URL every few minutes so a free-tier host does not put the service to sleep. A bench-lot workaround, not a production practice.

**Cold start** — The delay (30–60 s on free tiers) when a sleeping service has to boot before answering the first request.

**CU-hour (Neon)** — Neon's compute unit: 1 CU ≈ 4 GB RAM running for one hour. The free plan gives 100 per project per month; a database that never sleeps uses them up in about 16 days.

**Session-minute (EMQX)** — One MQTT client connected for one minute. The free quota is 1 million a month; one always-on client uses ~43,200, so about 23 always-on clients fit.

**Alembic** — The migration tool for SQLAlchemy/Postgres: each schema change is a numbered script that can be applied forward and rolled back.

**Problem details (RFC 9457)** — A standard JSON shape for API errors (`type`, `title`, `status`, `detail`) so every client parses errors the same way.

**Strapping pin** — A GPIO the chip reads at reset to decide how to boot (ESP32-S3: GPIO0, 3, 45, 46). Wiring that pulls one the wrong way stops the board from starting. Never used for sensors or LEDs.

**Level shifter / voltage divider** — The ESP32 works at 3.3 V; some parts use 5 V. A divider (two resistors) brings a 5 V *input* down to 3.3 V so it does not damage the pin; a level-shifter chip (74AHCT125) pushes a 3.3 V *output* up to 5 V so LED strips read it cleanly.

**Blind zone** — The minimum distance an ultrasonic sensor can measure (about 25 cm for JSN-SR04T) because the transducer is still ringing from its own pulse.

**Power injection** — Feeding 5 V into an LED matrix at more than one point so the far end does not dim or turn orange from voltage drop.

**Crosstalk (ultrasonic)** — One sensor hearing another sensor's echo. Avoided by firing sensors one at a time with a gap between them.

**BOM (bill of materials)** — The parts list with quantities and prices.

**IP65** — Enclosure rating: dust-tight and protected against water jets. The minimum for a box outdoors.

**WS2812B** — The addressable RGB LED used in the matrices: one data wire, each LED has its own colour, up to 60 mA each at full white. v1 used 7 matrices of 256.

**OpenAPI** — The standard, machine-readable description of a REST API: every URL, method, input and output shape. FastAPI generates one from the code; we keep ours in `docs/openapi.yaml` as the contract and generate the Dart client from it.

**Resource / endpoint / method** — A resource is a kind of thing the API exposes (a reservation); its endpoint is the URL (`/v1/reservations/{id}`); the method is the verb: `GET` read, `POST` create, `PATCH` change, `DELETE` remove.

**HTTP status code** — The API's three-digit answer: 200 ok, 201 created, 204 done, 400 malformed, 401 not signed in, 403 not allowed, 404 not found, 409 conflicts with current state, 422 breaks a rule.

**Bearer token** — The JWT sent on every request as `Authorization: Bearer <token>`. "Bearer" because whoever holds it is trusted — which is why it is short-lived.

**Idempotency key** — A random id the client attaches to a create request so that a retry (bad signal, double tap) does not create a second reservation; the server replays the first answer instead.

**Cursor pagination** — Lists come in pages; each page returns a `next_cursor` to ask for the next one. More reliable than page numbers when rows are being added.

**Last Will (MQTT)** — A message the broker publishes on the device's behalf if the device disconnects without saying goodbye. Tells the server about a crash or power loss immediately.

**State version (`sv`)** — A counter on each bay-state message so an indicator can ignore an older message that arrives late.

**AsyncAPI** — The OpenAPI equivalent for message-based interfaces (MQTT, WebSocket). Not used in v2.0 — five topics documented by hand is enough.

**Unit / contract / integration test** — Unit: one function, plain values, no database. Contract: replay recorded requests and messages against the real service and check exact shapes. Integration: several real parts wired together in Docker. Each level catches a different class of mistake.

**Fixture** — Prepared test data every test starts from (one tenant, four bays, one device, two drivers).

**Fake clock** — Tests pass a `now()` function to the code instead of reading the real time, so a 10-minute grace period can be tested in a millisecond.

**Coverage** — The share of code lines that tests actually ran. A floor (100 % for the rules module, 80 % overall), not a goal.

**Vertical slice** — One thin path through every layer (one message in, one rule, one row, one response) that runs end to end, instead of building a whole layer at a time. Each milestone-1 slice is one branch and one PR.

**Squash merge** — Combining all commits of a branch into one commit when merging the PR, so `main` reads as one line per slice.

**Simulator (`sim_node.py`)** — A Python script that behaves exactly like a sensor node on MQTT, written from the contract, so the backend can be built and demoed before the board is in hand.

**Plugin (Claude Code)** — A packaged bundle of skills, hooks, agents and commands installed from a marketplace (a Git repo that lists plugins). One install brings every piece, including ones you did not ask for.

**Deny rule** — A line in `.claude/settings.json` (`permissions.deny`) that makes Claude Code refuse a matching action outright — editing a protected file, running `git push`. The cheapest guard there is; no prose needed.

**Always-loaded vs on-invoke cost** — A skill's name and description are read every session (always-loaded, ~30–80 tokens each); its full SKILL.md is read only when used (on-invoke). Rules and CLAUDE.md are always-loaded. This is why five small skills beat one big rule file.

**Marketplace** — A Git repository that lists plugins so `/plugin install` can fetch them. Anthropic's official one is `anthropics/claude-plugins-official` (Claude Code adds it by itself on the first start); community ones are anyone's repo. "Official" does not mean checked: Anthropic says it cannot verify what a plugin contains or that it will not change.

**`/context`** — A Claude Code command that shows how many tokens the standing instructions (CLAUDE.md, rules, skill descriptions, hooks output) take at session start. The number to watch after installing anything.

**Tracer-bullet ticket** — A ticket sized to one vertical slice: a complete thin path through every layer that is demoable on its own, with the tickets that must finish first listed as "blocked by".

**Trunk-based development** — One long-lived branch (`main`) plus short-lived branches merged within days. Simpler than Git Flow's `develop`/`release`/`hotfix` branches, which a one-person repo does not need.

**Branch protection** — GitHub settings that refuse direct pushes to `main` and require a PR with green CI. Turns the rule into a mechanism.

**Tag / release** — An immovable name for one commit (`v1.0-capstone`); a GitHub Release is a tag with notes. **SemVer** is the `MAJOR.MINOR.PATCH` numbering: breaking / feature / fix.

**Push protection / secret scanning** — GitHub rejects pushes containing secret-shaped strings and scans history for them. Free on public repositories.

**Dependabot** — GitHub's bot that opens PRs for dependency security fixes and version updates.

**`git filter-repo`** — Rewrites history to remove a file from every past commit. Destructive: everyone must re-clone. Our default is not to use it.

**`tenant_operator`** — The table that says who runs a building and with which role (`owner` or `staff`). Drivers are not in it. Was called `membership` until ADR-011.

**Audit log (`audit_log`)** — A list the server writes of who did what and when, for example "staff Rina set B2 to free, 10:42". Operators cannot write to it directly.

**Software licence** — The text that says what other people may do with your code. Without one, others have no general permission to reuse it, even when the repo is public. The common choices, from least to most demanding:

| Licence | Others may use, change and sell it? | What they must do | Fit for this project |
|---|---|---|---|
| No licence | No | — | Poor: looks unfinished in a portfolio |
| **MIT** (chosen, ADR-010) | Yes | Keep your name and the licence text | Good: short, well known, nothing to worry a reader |
| Apache-2.0 | Yes | As MIT, plus state changes; includes a patent grant | Fine, but more text for little gain here |
| GPL-3.0 | Yes | If they distribute it, share their source under GPL | Only matters when they ship the software |
| AGPL-3.0 | Yes | As GPL, and also when they only host it as a service | Best if you fear someone hosting a closed copy |
| Source-available (e.g. PolyForm Noncommercial) | Read and try; not for business | Ask you for a commercial licence | Protects sales, but is not open source |

**CC-BY-4.0** is for documents and drawings, not code: anyone may reuse them if they credit you.

**winget** — Windows' built-in package manager: `winget install <id>` instead of downloading installers by hand.

**PATH** — The list of folders Windows searches when you type a command. "Not recognized" right after an install usually means a terminal opened before the install, or the folder is missing from PATH.

**WSL2** — A real Linux kernel inside Windows. Docker Desktop runs on it; we do not use it as our shell.

**Git Bash** — The Bash shell installed by Git for Windows. Claude Code uses it for its Bash tool on Windows, which is where our hooks run.

**`flutter doctor`** — Flutter's self-check: a ✓/✗ list of SDKs, tools and licences it needs.

**Virtualisation (VT-x / AMD SVM)** — A CPU feature switched on in the BIOS; required by WSL2 and therefore Docker.

**Subagent budget** — On a Pro plan, Claude Code's usage is a rolling 5-hour window plus a weekly cap shared with chat; every subagent spends from the same pool. Two subagents (reviewer, explorer) used deliberately fit; parallel swarms do not.

## Added 11 Dec 2026 (working with AI agents)

**Orchestration** — Deciding which agent does which job, in which order, and who checks the result. Example: one agent builds the simulator, one builds the MQTT receiver, a third one reviews.

**Loop** — One agent repeats "build, test, fix" by itself until a check is green or a limit is reached. Orchestration is *who*, a loop is *how long*.

**Skill pack** — Many skills in one install, for example Pocock's skills or pstack.

**Grilling** — A skill that asks you hard questions about a plan, one by one, before anything is built.

**Worktree** — A second copy of the project folder from the same Git repository. Two agents can work at the same time without changing each other's files. It does not protect the laptop.

**Sandbox (closed environment)** — A place where a program can only reach what is inside. It protects the laptop, passwords and the GitHub login.

**Dev container** — A sandbox for development: the tools and Claude Code run inside a Docker container, and VS Code connects to it. VS Code shares your Git login with it unless you switch that off.

**Guard** — Our small script that looks at each command before Claude runs it, and blocks Git changes.

**Fail open / fail closed** — What happens when a guard itself breaks. Fail open: everything is allowed. Fail closed: everything is blocked. Our guard fails closed.

**Allow list / deny list** — An allow list names what is permitted and blocks the rest. A deny list names what is forbidden and permits the rest. An allow list is safer, because a new spelling is blocked too.

**Manual mode / auto mode** — Permission modes of Claude Code. Manual: Claude asks before commands that are not on the allow list. Auto: a second model decides without asking you.

**Property-based test** — A test with a rule that must always hold, tried with many random inputs. Example: the same events in the same order always give the same bay state.

**Control run** — The run without the thing you test. In our trial that is plain Claude Code. Without it, nobody can say if a skill helped.

**Rate limit** — A maximum number of requests in a time, for example 10 bookings per minute from one account. Stops mistakes and abuse.

## Added 11 Dec 2026, evening (loops, hooks, many agents; ADR-013)

**Loop** — Claude repeats build, test, read the error, fix, until a check is green. A loop is only as good as its check.

**Turn** — One round: Claude works until it hands control back to you.

**`/goal`** — A finish line you write once ("all tests pass, output shown, or stop after 10 turns"). After each turn a small model reads the chat and decides if it is met; if not, Claude goes on. It runs no commands itself.

**`/loop`** — Repeats a prompt on a timer. For polling ("is CI green yet?"), not for build-and-fix.

**Soft limit / hard limit** — A soft limit is judged by a model and can be wrong ("stop after 10 turns" in `/goal`). A hard limit is enforced by a program every time (deny rules, hooks, CI).

**Stop hook** — A hook that runs each time Claude wants to stop, after every reply. Used as a **quality gate** it runs the check and sends Claude back to work when it is red.

**Automatic continue** — When a usage limit stops Claude, Claude Code waits and continues by itself after the reset. We switched it off.

**Dispatcher (hook)** — One small script that runs other hook scripts in a fixed order. Needed because hooks on the same event run at the same time.

**Format-on-save** — A hook that formats a file right after Claude changed it, so diffs show logic, not spacing.

**Test guard** — Our hook that stops Claude when an existing test is weakened (an assert removed or changed, a test removed, a skip added).

**Weakening a test** — Making a test easier to pass without making the code better. The shortest path to "green" for an agent.

**Fork** — A helper that starts with a copy of the whole conversation and the same tools, so it can edit files. We switched forks off.

**Nested helper** — A helper started by another helper. We allow only one level.

**Background session / agent view** — Claude Code sessions that run without your terminal; agent view is the screen that lists them. They commit and push by themselves when they finish, so they are off until we try two builders at once (after the trial with two reviewers in slice 4, ADR-015).

**Single writer** — Only one agent edits the code at a time; other agents may only read and think. The rule that makes multi-agent work reliable (Cognition).

**Orchestrator-worker** — One lead agent splits the work, helpers do parts, the lead puts the results together. Anthropic's research system works this way.

**`opusplan`** — A Claude Code model setting: Opus in plan mode, Sonnet when building.

**Advisor (`/advisor`)** — A cheaper model asks a stronger model for advice at hard moments. Cognition calls it "Smart Friend".

**Agent memory** — Notes a helper keeps for itself between sessions (`memory:` field). Not used for our reviewer, because it must stay fresh.

**Path-scoped rule** — A rule file in `.claude/rules/` with a `paths:` filter. It loads only when Claude works on matching files.

**Cost per finished task** — What a model really costs: all tokens for a task, including failed tries and repair work, divided by the tasks it finished. Cheaper tokens do not always mean a cheaper result.

## Added 16 Dec 2026 (plugins, MCP tools, type checker, Python version; ADR-013 part E)

**MCP (Model Context Protocol) server** — A small program that gives Claude new tools, such as "query the database" or "read my email". Claude calls a tool; the server does the work and sends back the result. A plugin can contain one, but it can also be added on its own.

**Tool search** — Claude Code's default way to load MCP tools: at the start only the tool names load; the full description loads when Claude needs the tool. The real token cost of MCP is then the *results* (warning above 10,000 tokens per result).

**Prompt injection** — Text that tries to give Claude orders from inside data it reads: a web page, an email, a booking note saying "ignore your instructions and …". Claude cannot reliably tell data from orders.

**Lethal trifecta** — Simon Willison's name for the dangerous mix: an agent with (1) private data, (2) untrusted content and (3) a way to send data out. With all three, one prompt injection can leak the data. The only known defence is to cut one leg.

**Trifecta check** — Our rule before adding any MCP server: write down the three legs and cut at least one (for example: read-only, local dev database only).

**Tool poisoning / rug pull** — Two MCP attacks. Tool poisoning hides orders in a tool's description. A rug pull is a server that changes its tools after you approved it.

**claude.ai connectors in Claude Code** — The apps connected on claude.ai (Gmail, Drive, Calendar …) appear in Claude Code by themselves when you log in with the same account. We switch them off with `disableClaudeAiConnectors: true`.

**LSP (language server)** — A program that understands a language and reports errors while you type; it is what draws the red lines in VS Code. A Claude Code LSP plugin lets Claude see those errors right after each edit.

**Type checker** — A program that reads the code without running it and finds type mistakes: a string where a number belongs, a missing `await`, a value that may be `None`. Ours is **Pyright**; VS Code's Pylance uses the same engine. Others: mypy (the oldest), ty (new, from the makers of uv and ruff).

**Wheel** — A ready-made Python package file. When a wheel exists for your Python version and Windows, installing needs no C compiler.

**Bugfix vs security-only (Python)** — Each Python version gets about two years of normal bug-fix releases, then three years of security fixes only. We build on a version in its bug-fix years (3.14).
