# Smart Parking v2 — Architecture

**Version:** 0.1 draft — 15 Nov 2026
**Status:** In use; changes arrive by pull request (until 22 Dec 2026 this line said "For Matthew's review"). Follows ADR-001…009 and `requirements.md`. Diagrams are Mermaid (render on GitHub and in VS Code with the Mermaid extension). Hosting picks in §7 are ADR-004 sub-decisions delegated to Claude: **provisional**. Tooling setup did not re-verify them; they are checked again at the hosting decision in milestone 5 (O-10, O-11).

---

## 1. How to read this document

Uses the **C4 model** — four zoom levels, each a diagram:

| Level | Shows | Here |
|---|---|---|
| 1 Context | The system as one box, and who/what talks to it | §2 |
| 2 Containers | The separately deployable pieces (app, service, database, broker, firmware) | §3 |
| 3 Components | The inside of one container — for us, the backend | §4 |
| 4 Code | Classes and functions | Not drawn; the code is the diagram |

"Container" in C4 means *a thing that runs on its own* (a Flutter app, a FastAPI process, a Postgres database), not a Docker container — though ours happen to be one.

## 2. Level 1 — System context

```mermaid
C4Context
  title Smart Parking v2 — system context
  Person(driver, "Driver", "Reserves a bay, checks in with QR, sees live status (Android)")
  Person(operator, "Operator (owner / staff)", "Configures the lot, watches the live board, overrides, invites staff (web)")
  Person(admin, "Platform admin", "Creates tenants (Matthew)")
  System(sp, "Smart Parking v2", "Live occupancy, reservations, check-in validation, indicators")
  System_Ext(idp, "Identity provider", "Supabase Auth — logins, password resets, JWTs")
  System_Ext(lot, "The parking lot", "Bays with distance sensors and LED indicators on ESP32-S3 nodes")
  Rel(driver, sp, "Reserve, check in, view", "HTTPS + WebSocket")
  Rel(operator, sp, "Configure, monitor, override", "HTTPS + WebSocket")
  Rel(admin, sp, "Create tenant", "HTTPS")
  Rel(driver, idp, "Sign in")
  Rel(operator, idp, "Sign in")
  Rel(sp, idp, "Verify JWT signature (public keys)")
  Rel(lot, sp, "Occupancy, heartbeat, status", "MQTT over TLS")
  Rel(sp, lot, "Bay states, commands", "MQTT over TLS")
```

Key boundary: **the identity provider knows who; our backend decides what they may do** (ADR-005). **Devices report raw readings; the backend decides bay states** (ADR-007, ADR-008).

## 3. Level 2 — Containers

```mermaid
flowchart LR
  subgraph clients["Clients (Flutter, ADR-006)"]
    app["Driver app<br/>Android"]
    web["Operator console<br/>Flutter Web, static files"]
  end
  subgraph cloud["Backend (ADR-004) — one service, one DB, one broker"]
    api["API service<br/>FastAPI (Python)<br/>REST + WebSocket + MQTT subscriber + schedulers"]
    db[("Postgres")]
    mq["MQTT broker<br/>EMQX Serverless"]
  end
  idp["Supabase Auth<br/>(IdP)"]
  subgraph lot["Lot (ADR-007)"]
    sn["Sensor node(s)<br/>ESP32-S3 + N distance sensors"]
    inode["Indicator node(s)<br/>ESP32-S3 + LEDs"]
  end
  app -- "HTTPS /v1, WS /occupancy/stream<br/>JWT bearer" --> api
  web -- "HTTPS /v1, WS<br/>JWT bearer" --> api
  app -. "sign in" .-> idp
  web -. "sign in" .-> idp
  api -. "JWKS (public keys)" .-> idp
  api <--> db
  api -- "subscribe occupancy/heartbeat/status<br/>publish bays/+/state (retained), cmd" --> mq
  sn -- "mqtts 8883, per-device credential<br/>occupancy, heartbeat, status" --> mq
  mq -- "bays/+/state (retained)" --> inode
  inode -- "heartbeat, status" --> mq
```

| Container | Technology | Responsibility | Must not |
|---|---|---|---|
| Driver app | Flutter (Android), Riverpod, generated API client | Sign-in UI, bay map, reserve, QR scan, local and push notifications (FCM, delivery only) | Decide any rule; store secrets |
| Operator console | Flutter Web, same codebase (`lib/operator/`) | Lot config, live board, overrides, invites, audit, stats, device admin | Share code with the driver shell except `lib/shared/` |
| API service | Python 3 + FastAPI, `uv`, Docker | **All rules**: auth check, RBAC, reservation rules, bay state machine, retention, alerts; MQTT ingest; WebSocket fan-out; OpenAPI | Trust client-side role flags; derive state at the edge |
| Postgres | Managed (Supabase) now; any Postgres later; Alembic migrations | System of record: entities, event log, derived `bay_state` | Vendor-only features |
| MQTT broker | EMQX Serverless (TLS, per-device auth, deny-all + ACL) | Device transport; retained bay states | Hold business logic |
| Sensor node firmware | PlatformIO (pioarduino), Arduino-ESP32 3.x | Sample, hysteresis, hold, publish raw channel readings; buffer offline; heartbeat | Know what a "bay" or "reservation" is |
| Indicator node firmware | Same firmware, `indicator` role | Show server-published state; honest "unknown" when stale | Infer colour from a local sensor |
| Identity provider | Supabase Auth (GoTrue) | Passwords, resets, email verification, JWT issuance | Hold roles |

## 4. Level 3 — Inside the API service

One process, one codebase, organised by responsibility. Not microservices (ADR-004 guard).

```mermaid
flowchart TB
  subgraph api["API service (FastAPI process)"]
    http["HTTP layer<br/>routers /v1/*, problem-details errors, OpenAPI"]
    ws["WebSocket hub<br/>/lots/{lot}/occupancy/stream — fan-out per lot"]
    auth["Auth & RBAC<br/>verify JWT (JWKS cache) → load operator roles → require_role()"]
    svc["Domain services<br/>reservations · check-ins · overrides · invites · devices · stats"]
    sm["Bay state machine<br/>pure function: decide(facts, now) → bay_state, alerts, missed bookings"]
    ingest["MQTT ingest<br/>paho-mqtt client: occupancy/heartbeat/status → occupancy_event, device status"]
    pub["MQTT publisher<br/>bays/{bay}/state (retained), devices/{id}/cmd"]
    sched["Schedulers<br/>grace timers · heartbeat watchdog · retention job · stats roll-up"]
    repo["Repositories<br/>SQLAlchemy + Alembic"]
    obs["Observability<br/>/healthz, structured logs, request ids, alert sender"]
  end
  http --> auth --> svc
  ws --> auth
  svc --> sm
  ingest --> sm
  sched --> sm
  sm --> repo
  svc --> repo
  sm --> pub
  sm --> ws
  ingest --> repo
  sched --> obs
```

Design rules that make this testable:
- **The state machine is a pure function.** The saved facts and the time go in, the answer comes out (`decide(facts, now)`), no I/O inside. It remembers nothing and works the state out from the start each time, so a restart or a late message gives the same answer. What is new since the last look (`effects`) is returned, not performed. Every rule of the slice 3 SPEC is a unit test with no database.
- **Everything that changes a bay goes through the state machine** — sensor message, check-in, reservation timer, staff override, heartbeat loss. One door.
- **`bay_state` is a cache of the truth**, rebuildable from `occupancy_event` + `reservation` + `check_in` + the heartbeat times (FR-OCC-08).
- **The WebSocket hub and the MQTT publisher are both just subscribers** of state-change notifications; adding a third consumer (email alerts) adds no logic.

### Folder shape (backend/)

```
backend/
  app/
    main.py            # FastAPI app factory, lifespan starts MQTT + schedulers
    api/               # routers: me, vehicles, bays, reservations, checkins, ops, admin
    auth/              # jwt.py (JWKS verify), rbac.py (require_role)
    domain/            # state_machine.py, reservations.py, checkins.py, overrides.py
    mqtt/              # ingest.py, publisher.py, topics.py
    ws/                # hub.py
    jobs/              # grace.py, heartbeat_watchdog.py, retention.py, stats.py
    db/                # models.py, session.py, migrations/ (Alembic)
    obs/               # health.py, logging.py, alerts.py
  tests/               # unit (state machine, rules), contract (MQTT/REST replay)
  docker-compose.yml   # postgres + mosquitto + api for local dev
  Dockerfile
  pyproject.toml / uv.lock
```

## 5. Data flow — the main loops

### 5.1 Sensor change → indicator and screens

```mermaid
sequenceDiagram
  participant S as Sensor node
  participant B as Broker
  participant A as API (ingest → state machine)
  participant D as Postgres
  participant I as Indicator node
  participant C as App / Console (WS)
  S->>S: sample 1/s, hysteresis 60/90 cm, hold 3 s
  S->>B: occupancy {ch:2, occupied:true, dist_cm:48, ts} (QoS 1)
  B->>A: deliver
  A->>D: INSERT occupancy_event (source=sensor)
  A->>A: map (device,ch)→bay; run state machine
  A->>D: UPDATE bay_state
  A->>B: bays/{bay}/state {state, since, v} (retained)
  B->>I: deliver (also on reconnect — retained)
  A->>C: push bay_state change
```

Budget (NFR-PRF-01): sensor change → indicator ≤ 2 s; sensor change → screen ≤ 1 s after processing.

### 5.2 Reserve → arrive → check in (ADR-002 rung 1)

```mermaid
sequenceDiagram
  participant Dr as Driver app
  participant A as API
  participant T as Grace timer
  participant S as Sensor node
  Dr->>A: POST /reservations (bay B3, 09:00–11:00)
  A-->>Dr: 201 pending
  Note over A: 08:45 check-in window opens → bay reserved_empty. 09:00 start → grace timer (10 min)
  S->>A: occupied (via broker)
  Note over A: reserved_empty + occupied, no check-in yet → still awaiting
  Dr->>A: POST /check-ins {reservation, bay from QR}
  A->>A: check-in matches this bay → occupied_verified
  A->>T: cancel grace timer
  A-->>Dr: 201
  Note over A,T: If the timer fires first: no check-in → occupied_unverified (car present) or reservation missed + bay free (car absent)
```

### 5.3 Bay state machine (ADR-008 Part 2, extended in slice 3)

```mermaid
stateDiagram-v2
  [*] --> free
  free --> reserved_empty: check-in window opens
  free --> occupied_unverified: sensor occupied, no reservation
  reserved_empty --> occupied_verified: sensor occupied + check-in, bay seen empty before
  reserved_empty --> occupied_unverified: sensor occupied, grace passed, no check-in
  reserved_empty --> wrong_bay: grace passed, driver of another bay scanned here
  reserved_empty --> free: grace passed, no car, no check-in (reservation → missed)
  occupied_unverified --> occupied_verified: matching check-in arrives
  occupied_unverified --> wrong_bay: check-in for a reservation on another bay
  wrong_bay --> occupied_verified: the right driver checks in
  occupied_verified --> occupied_unverified: driver checks out, car stays
  occupied_verified --> reserved_empty: sensor clear, a reservation is running (also her own)
  occupied_verified --> free: sensor clear, no reservation is running
  occupied_unverified --> reserved_empty: sensor clear, a reservation is running
  occupied_unverified --> free: sensor clear, no reservation is running
  wrong_bay --> reserved_empty: sensor clear, a reservation is running
  wrong_bay --> free: sensor clear, no reservation is running
  state "any" as any
  any --> unknown: no heartbeat > 60 s (previous state remembered)
  unknown --> any: heartbeat resumes + fresh reading → recompute
  any --> any: staff set a state until a time (source=manual, audit logged)
```

ADR-012: overstay is a flag on `bay_state`, not a state; the bay stays `occupied_verified`. A check-in counts only if the bay was seen empty since the previous driver's car. A state set by staff ends at its end time, when staff end it, or, for `free`, when a car arrives, a restarted sensor says "car", or somebody scans or is checked in by staff (FR-OCC-05). The diagram shows the main moves; all rules with examples are in [`specs/m1-03-state-machine/SPEC.md`](specs/m1-03-state-machine/SPEC.md) §3.

## 6. Failure modes

Principle (ADR-007): **a stale answer is worse than an honest "unknown".**

| # | Failure | Detected by | System behaviour | Recovery | Requirement |
|---|---|---|---|---|---|
| F1 | Wi-Fi down at the lot | Node: no broker ack; Server: heartbeats stop | Sensor keeps sampling, buffers last 50 changes; indicator shows "unknown" after 30 s; server marks bays `unknown` after 60 s | Node reconnects with backoff 1→60 s, flushes buffer in order, sends `reconnected`; server replays events, recomputes | FR-DEV-07, FR-IND-03, FR-OCC-06/07, NFR-OFF-02 |
| F2 | Broker unreachable (EMQX outage or quota stop) | Same as F1, all devices at once; API ingest disconnect | As F1 for all bays; `/healthz` reports broker down; alert | API reconnects with backoff; retained states re-published on reconnect | NFR-OBS-01/02 |
| F3 | API service down (crash, deploy, free-tier sleep) | Devices still talk to broker; screens lose WS | Devices unaffected (broker holds retained states); indicators keep **last server state** — acceptable only while ≤ `unknown` threshold is not enforced by indicator; screens show "reconnecting" | Service restarts; MQTT session with QoS 1 delivers missed device messages (broker-side session, clean_session=false); grace timers rebuilt from DB on startup | NFR-OFF-03/04 |
| F4 | Postgres unreachable | Ingest/write errors | API returns 503; ingest pauses (does not ack) so broker redelivers; no state published | DB reconnect; backlog processed in order | NFR-OFF-04 |
| F5 | Device power loss / reboot | `status: boot`; heartbeat gap | Bays `unknown` during gap | NVS config survives; retained states restore indicator in ≤ 5 s | FR-IND-04, FR-DEV-04 |
| F6 | Sensor fault (stuck reading, pedestrian, rain) | Pattern: flapping or impossible distance | Hysteresis + hold filter noise; operator sees unverified/flapping bay; manual override available | Override until fixed; bench tuning of thresholds | FR-OCC-01/05, ADR-001 risks |
| F7 | Device secret leaked | Operator notices / anomaly | Only that device's topics affected (ACL) | `POST /devices/{id}/rotate-secret`, re-provision | FR-DEV-01/03, NFR-SEC-04 |
| F8 | IdP (Supabase Auth) down | Login fails; existing JWTs still verify (keys cached) | Signed-in users continue until token expiry; new logins fail | Wait; nothing to do on our side | NFR-POR-04 |
| F9 | Clock skew on device | Device `ts` far from `received_at` | Server stores both; uses `received_at` for ordering if skew > 5 min; logs it | NTP resync on reconnect | ADR-007 Part 2 |
| F10 | Free-tier limits hit (Supabase storage, EMQX session minutes, Render hours) | Provider alerts; `/healthz` | Service stops — this is the real risk of free hosting | Alerts on provider dashboards; pre-deployment move to paid/VPS | NFR-CST-01, NFR-PRF-03 |

**Honest gap in F3:** when the *server* is down, indicators cannot know, because they only watch the broker. Two options for v2.x: the server publishes its own heartbeat topic that indicators watch, or indicators treat a stale `since` as unknown. Noted as an open item (O-9).

## 7. Deployment

### 7.1 Local development (no cloud needed — ADR-004)

```mermaid
flowchart LR
  subgraph laptop["Matthew's laptop — docker compose up"]
    api["api (FastAPI)"]
    pg[("postgres:16")]
    mos["mosquitto (TLS off locally)"]
  end
  sim["Firmware in simulated-sensor mode<br/>or a real node on the same Wi-Fi"] --> mos
  phone["Android phone (flutter run)"] --> api
  browser["Chrome (flutter run -d chrome)"] --> api
  api <--> pg
  api <--> mos
```

- **The API in Docker has no hot reload.** For daily work, start only the two services in Docker (`docker compose up -d postgres mosquitto`) and run the API on the laptop with `uv run python -m uvicorn app.main:create_app --factory --reload`. `docker compose up --build` (all three) is for checking that the image works.
- **Ports are laptop-only for now.** Every port is published on `127.0.0.1` (8000 API, 5433 Postgres, 1883 broker), so other devices on the Wi-Fi cannot connect. Postgres is on 5433 because a Windows Postgres service already uses 5432. Opening a port for a phone or a node is decided in M2 and M3.

### 7.2 Bench lot (free tier, Rp 0/month) — provisional picks

| Part | Pick | Verified 15 Nov 2026 | Why this one | Watch out |
|---|---|---|---|---|
| Postgres | **Supabase (free)** | 500 MB, 2 projects; pauses after 1 week idle (ADR-004) | No compute-hour cap: 24/7 heartbeats keep it unpaused; same vendor as Auth → one dashboard | Pauses during long breaks; unpause by hand. **Neon rejected for the bench**: 100 CU-hours/project/month with scale-to-zero that cannot be disabled on Free — constant device traffic burns that in ~16 days |
| API host | **Render free web service** | 750 h/month; sleeps after 15 min without inbound HTTP/WS; 512 MB, 0.1 vCPU; 5 GB bandwidth/month | No card; Docker; enough RAM for FastAPI + paho | MQTT traffic does not count as inbound → **needs an external keep-alive ping every 5–10 min** (cron-job.org or UptimeRobot, free). Cold start ~1 min if it sleeps anyway. Documented bench-only; CPU is small |
| Console host | **Render static site** | Unlimited free static sites, always on | Same dashboard as the API | Bandwidth shares the 5 GB |
| Broker | **EMQX Serverless** | 1 M session-minutes + 1 GB traffic/month; ≤ 1,000 connections; deployment **stops** when quota is exceeded | TLS, per-device auth, ACL, retained messages | ~23 always-on clients max; bench uses 4–6. Set spend limit 0, enable the quota alert |
| IdP | **Supabase Auth** | 50k MAU free (ADR-005) | Decided | No prebuilt UI |
| CI | GitHub Actions | 2,000 min/month on free private repos; unlimited on public | Decided in Git plan | Firmware build is the slow job — cache PlatformIO |

Alternatives kept on file: Oracle Cloud Always Free VM (2 Arm cores, 12 GB; card required) would run API + Postgres + Mosquitto on one box with no sleep — the strongest free option *if* Matthew is willing to put a card on file; Koyeb (1 free service, card status unclear after the Mistral acquisition); Cloud Run (card; always-on instance is billed).

### 7.3 Real deployment (one building) — estimate

| Part | Option | Cost / month |
|---|---|---|
| VPS (Indonesia or Singapore, 2 vCPU/2 GB) running API + Postgres + Mosquitto in Docker Compose | IDCloudHost / DigitalOcean / Hetzner class | Rp 80–150k |
| or managed: Render Starter + Supabase Pro + EMQX Dedicated | | $7 + $25 + ~$260 → not worth it at this scale |
| Domain + TLS | Cloudflare / Let's Encrypt | Rp 0–150k/year |
| Backups | VPS snapshot + nightly `pg_dump` to object storage | Rp 0–20k |
| **Total** | | **≈ Rp 100–170k/month** |

Pre-deployment checklist (collects items marked "before a real deployment" across docs): paid/VPS host that does not sleep; operator MFA; backups restored once; retention table checked against GR 33/2026; breach runbook; mTLS or ACL automation if > 20 devices; privacy notice published.

### 7.4 Sizing check (NFR-PRF-02)

20 bays, 5 nodes: heartbeats 5 × 4/min = 20 msg/min; occupancy changes ≤ ~200/hour at peak; WebSocket clients ≤ 20. Postgres writes ≈ 30k rows/day → ~1 GB/year of raw events before the 90-day retention job trims it. Render's 0.1 vCPU is enough; RAM: FastAPI + paho + SQLAlchemy ≈ 150–250 MB. Fifty bays and ten nodes stays under 10% of this. The limit is free-tier *policy*, not capacity.

## 8. Cross-cutting

| Concern | Mechanism | Source |
|---|---|---|
| Authentication | Supabase Auth JWT; API verifies signature via cached JWKS; 401 on failure | ADR-005 |
| Authorization | `require_role()` dependency on every route; operator roles (`tenant_operator`) from Postgres; 403 on failure; CI test fails if a route lacks it | ADR-005, NFR-SEC-02 |
| Device identity | Per-device credential, hashed; TLS 8883 with CA verification; deny-all + per-device ACL | ADR-005 |
| Secrets | `.env` git-ignored; `.env.example`; host secret store; firmware NVS | ADR-005 |
| Multi-tenancy | `tenant_id` on every tenant-owned row; every query scoped | FR-PLT-02 |
| Observability | `/healthz` (DB, broker, last-event age); JSON logs with request id; alert sender (channel O-4) | NFR-OBS |
| Backups | Our own **daily** `pg_dump` to Matthew's storage (corrected 11 Dec: Supabase's price page lists no automatic backups for the free plan; check again at M5); restore rehearsed before the bench run | NFR-OBS-03 |
| Retention | Daily job (§5.3 of requirements); counts logged | NFR-PRV-01 |
| Time | UTC in DB; lot timezone for display; device `ts` + `received_at` | ADR-008 |
| API contract | OpenAPI from FastAPI → generated Dart client in `app/lib/shared/api/`; CI fails on diff | ADR-008, NFR-TST-03 |

## 9. What is deliberately not here (over-engineering guard, ADR-004/009)

No message queue beyond MQTT, no second service, no Kubernetes, no cache layer, no event sourcing framework (we have an event *table*, not event sourcing), no service mesh, no GraphQL, no multi-region. Each would be a new ADR with a reason tied to a real lot.

## 10. Open items raised by this document

| # | Item | Decided where |
|---|---|---|
| O-9 | Indicators cannot detect a *server* outage (F3). Server heartbeat topic vs stale-`since` rule — v2.x? | Matthew; new ADR-008 amendment if accepted |
| O-10 | Keep-alive ping for Render free (bench only) — accept the hack, or put a card on Oracle Always Free instead? | Matthew, at tooling setup |
| O-11 | Supabase vs Neon for Postgres — Supabase provisional; not confirmed at tooling setup. Also check which Postgres version Supabase runs, so local tests and CI use the same one (slice 2 tests run on `postgres:16` and check that version) | Hosting decision, milestone 5 |
| O-4 | Alert channel (email vs chat webhook) | still open |

## Sources (hosting facts, 15 Nov 2026)
- Neon free plan: https://neon.com/faqs/free-plan-limits-and-quotas ; https://neon.com/pricing
- Render free tier: https://render.com/docs/free ; https://snapdeploy.dev/blog/free-cloud-deployment-platforms-2026-comparison
- EMQX Serverless quota and stop-on-exceed: https://docs.emqx.com/en/cloud/latest/price/pricing.md ; https://docs.emqx.com/en/cloud/v4/best_practices/serverless_practice.html ; https://www.emqx.com/en/blog/how-to-get-a-forever-free-serverless-mqtt-service
- Container hosts overview (Koyeb/Mistral, Oracle, Cloud Run): https://flywp.com/blog/9769/best-free-docker-hosting-platforms ; https://snapdeploy.dev/blog/free-backend-hosting-2026-apis-servers
- Supabase free tier: ADR-004 sources (14 Nov 2026)
