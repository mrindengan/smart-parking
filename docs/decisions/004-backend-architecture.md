# ADR-004 — Backend architecture and platform

**Status:** ACCEPTED — 14 Nov 2026 (Option C; Python + FastAPI; sub-decisions 2–4 delegated to Claude with "explain before use")
**Date:** 14 Nov 2026
**Deciders:** Matthew (decision), Claude (options and recommendation)
**Related:** ADR-001 (`source` on events), ADR-002 (access events), ADR-003 (scope M; portability NFR; free tier now)

## Terms used in this card (also in glossary.md)

- **Backend** — everything that is not on the phone, the browser or the ESP32: the database, the rules, the API.
- **API** — the set of URLs/messages the apps and devices use to talk to the backend.
- **Relational database (SQL)** — tables with rows and columns, enforced relationships (a reservation *must* point at a real bay). Postgres is the standard open-source one.
- **Document database** — stores free-form JSON documents. Firebase Realtime Database and Firestore are this kind. Flexible, but relationships and rules live in your code, not the database.
- **BaaS (Backend-as-a-Service)** — a vendor gives you database + login + realtime + hosting as one product (Firebase, Supabase). You write less, you depend more.
- **Container (Docker)** — your backend packaged with everything it needs, so it runs identically on your laptop, a free host, or a paid server. The main tool for portability.
- **MQTT** — the lightweight publish/subscribe protocol IoT devices use. A device publishes `bays/B3/occupancy`; the backend subscribes. A **broker** is the server in the middle.
- **Realtime** — pushing changes to clients the moment they happen (the live occupancy board), instead of clients asking every few seconds.

## Context

v1: Flutter app and ESP32 both talked directly to Firebase Realtime Database; no server logic; rules unknown. v2 requires: the server owns the rules (ADR-003), occupancy events with `source`, device identity, live occupancy for drivers and operators, free tier now, **portable later** (hard NFR), Matthew wants a modern stack and has no attachment to Firebase. Matthew's parallel career track is Data & AI (Python, SQL).

Verified platform facts, Nov 2026:
- **Firebase:** Cloud Functions cannot be deployed on the free Spark plan; new Functions deployments need the pay-as-you-go Blaze plan, which requires a billing account, although usage inside the free quota is not charged. Cloud Storage also requires Blaze since Feb 2026.
- **Supabase (Postgres BaaS):** free tier gives 500 MB database, 2 active projects, commercial use allowed; **free projects are paused after 1 week of inactivity**. Our devices send heartbeats, so the project would not be idle while the lot is live — but a paused project during a long break must be unpaused by hand.
- **Container hosting free tiers:** Fly.io has no free tier for new accounts; Railway offers a one-time $5 trial; Render's free tier gives 750 hours/month and sleeps the service after 15 minutes without traffic; Koyeb now requires a card. Google Cloud Run has a scale-to-zero free allowance (verify limits at setup). Oracle Cloud "Always Free" VMs exist (verify at setup).
- **MQTT brokers:** HiveMQ Cloud Serverless is free for 100 connections and 10 GB/month; EMQX Serverless is free for up to 1,000 connections with a monthly quota of 1 M session-minutes and 1 GB traffic.

## Options

### A. Stay on Firebase, done properly
Firestore (or RTDB) + Firebase Auth + Cloud Functions for rules + Firebase Hosting for the operator web app. Devices write via Functions HTTPS endpoints (never directly to the database).
- Matthew knows it; realtime and auth are built in; Flutter SDKs are mature.
- Needs Blaze (card on file) to run any server logic; rules split between the proprietary security-rules language and Functions.
- **Fails the portability NFR**: Firestore data model, rules and Functions do not move anywhere else without a rewrite. Matthew has said he wants off Firebase.

### B. Postgres BaaS (Supabase) as the whole backend
Supabase Postgres + Supabase Auth + Realtime (clients subscribe to table changes) + Edge Functions (TypeScript) for rules. Devices publish to an MQTT broker (EMQX Serverless); a small bridge (an Edge Function or a tiny worker) writes events into Postgres.
- Real Postgres → data is portable; Supabase itself is open source and self-hostable.
- Realtime live board comes free; login comes free; row-level security gives a second line of defence.
- Rules end up spread over Edge Functions, Postgres triggers and RLS policies — three places, three styles. The 1-week pause is a nuisance during long breaks. Learning is partly "how Supabase does it".

### C. Own API service in a container + Postgres + MQTT  *(recommended)*
A small backend service that Matthew owns, containerised with Docker:
- **API service** (language sub-decision below) holds *all* the rules: reservations, bay state machine, missed check-ins, authorization, retention jobs.
- **Postgres** as the database (managed free tier — Supabase or Neon — or alongside the service; swappable because it is plain Postgres).
- **MQTT broker** (EMQX Serverless free) for device traffic; the API service subscribes and turns messages into occupancy events with `source=sensor`.
- **Realtime to clients** via WebSocket/SSE from the API service.
- **Login**: not hand-rolled; use a standard library or a hosted identity provider — decided in ADR-005.
- Hosted on a free container tier (Render free, or Cloud Run) for the bench lot; moves to a Rp 50–100k/month VPS or any cloud without code changes because it is a container.

Trade-offs: most code to write and the most to learn, but every piece is industry-standard and the whole thing moves anywhere. The "server owns the rules" principle has exactly one home.

## Trade-offs

| Criterion | A. Firebase | B. Supabase BaaS | C. Own service + Postgres + MQTT |
|---|---|---|---|
| Cost now | Rp 0 but card required for Functions | Rp 0; pause after 1 week idle | Rp 0 on Render/Cloud Run free + EMQX free; sleeping/cold starts on free tier |
| Cost later (one lot, 24/7) | Low; pay-as-you-go | $25/mo Pro removes pause | Rp 50–150k/mo VPS, or small paid tier |
| **Portability** (hard NFR) | Poor | Good for data; medium for logic | **Best** — container + SQL + MQTT run anywhere |
| Security | Rules language is powerful but easy to get wrong (v1 never reviewed them) | RLS + Auth are strong defaults | Only as good as the code; mitigated by a standard auth library and tests |
| Where the rules live | Rules + Functions (two places) | Edge Functions + triggers + RLS (three) | **One service** |
| Realtime | Built in | Built in | Must be built (WebSocket/SSE) — small, well-trodden |
| IoT fit | HTTPS from device; no MQTT | MQTT via bridge | **MQTT is native to the design** |
| Complexity to build | Low–medium | Medium | **Highest** |
| Learning value (system design) | Low — vendor patterns | Medium | **Highest** — API design, schema design, state machine, pub/sub, containers |
| Career alignment | Mobile-dev-flavoured | Postgres/SQL | **Python/SQL/Docker/MQTT** — Data & AI and IoT both |
| Risk | Lock-in; Matthew's stated dislike | Logic sprawl; pause | Scope creep; free tier fragility |

## Recommendation: **C**

Reasons:
1. Portability is a hard requirement and C is the only option that meets it fully.
2. "Server owns the rules" (ADR-003) wants one place for the rules. C gives exactly one.
3. MQTT between device and backend is the industry-standard IoT pattern — the one a reviewer expects to see on an IoT product.
4. The pieces (Python or TypeScript service, Postgres, Docker, MQTT) are the most transferable skills on the list, and they overlap with Matthew's Data & AI direction.
5. The cost of C is real: more code, more to operate. It is mitigated by AI-assisted building, by keeping the service deliberately small, and by borrowing B's managed Postgres and C's managed MQTT so Matthew operates one thing, not three.

**Guard against over-engineering:** one service, one database, one broker. No microservices, no message queue beyond MQTT, no Kubernetes, no service mesh. If a later card proposes any of those, the answer is "not for a 20-bay lot".

## Sub-decisions

1. **Language/framework of the service** — Matthew's call, with a recommendation:
   - **Python + FastAPI** — matches his DataCamp/Python track and the CV side (ADR-002) which will be Python anyway; FastAPI is modern, async, generates API docs automatically.
   - **TypeScript + NestJS/Fastify** — one language for backend and web console; stronger typing; bigger learning jump.
   - Recommendation: **Python + FastAPI**. One language across backend and CV; the strongest reuse of what he is already learning.
2. **Managed Postgres provider** (low-stakes, "you decide"): Supabase (free, pauses) vs Neon (free, scale-to-zero) — verify limits at setup; schema is plain SQL either way.
3. **Container host** (low-stakes, "you decide"): Render free vs Cloud Run free vs Oracle Always Free VM — verify at setup; Docker image is the same.
4. **MQTT broker** (low-stakes, "you decide"): EMQX Serverless (1,000 connections) by default; HiveMQ Cloud as fallback; Mosquitto self-hosted later if moving to a VPS.

## Consequences

- A new `backend/` codebase in the repo, with a `Dockerfile`, `docker-compose.yml` for local dev (Postgres + Mosquitto + service on the laptop — no cloud needed to develop).
- Interface contracts: MQTT topics and payloads (device ↔ broker), REST/WebSocket API (apps ↔ service). Documented in `docs/interfaces.md`.
- Firebase is retired from v2. v1 data is not migrated (test data only) — confirm.
- ADR-005 (auth & RBAC) and ADR-006 (client frameworks) follow from this choice.

## Decision

**C**, with **Python + FastAPI** for the service. Matthew accepted C knowing it has the steepest learning curve, on the condition that a custom backend is built *properly, reliably and securely* — the responsibility that a BaaS vendor would otherwise carry moves to us. Consequences written as non-negotiables:
- Login via a standard library or hosted identity provider; never hand-rolled (ADR-005).
- Every rule has a test; CI blocks merge on red.
- Dependency vulnerability scanning in CI.
- Backups exist *and have been restored once* before the 14-day bench run.
- Hosting sub-decisions (Postgres provider, container host, MQTT broker) delegated to Claude, verified at setup, explained before use.

Clarification recorded: Supabase (B) is less locked-in than Firebase — data is plain Postgres and exports trivially; the *logic* (Edge Functions, triggers, RLS) is what would need rewriting. B was rejected for logic sprawl and learning value, not for data lock-in.

Vercel / Cloudflare: frontend-first platforms (static hosting + short-lived serverless functions). Not a fit for the backend, which needs a long-lived process (MQTT subscriber, WebSockets). Good fit for hosting the **operator web console** as static files — carried into the clients card.

## Rejected options

- **A. Firebase.** Fails the portability NFR; server logic requires the Blaze billing plan; Matthew wants off it.
- **B. Supabase as whole backend.** Rules spread across three mechanisms; learning is partly vendor-specific; 1-week pause is a nuisance. Its Postgres may still be used as the *managed database* under C.

## Open risks

1. **Learning curve.** Mitigation: build in thin vertical slices (one endpoint, one table, one MQTT topic end to end) rather than layer by layer; glossary and discussion before each slice.
2. **Security is now ours.** Mitigation: the non-negotiables above; a security review item in every milestone.
3. **Free container tiers sleep or cold-start.** For the bench run, device heartbeats keep the service awake on Render; cold starts after a long idle are acceptable for a bench lot but must be documented. Paid tier or VPS before any real deployment.
4. **Scope creep in "own service".** Mitigation: one service, one database, one broker; anything beyond is a new ADR.
5. **Operating three managed products** (Postgres, broker, host). Mitigation: `docker-compose` runs all three locally so development never depends on the cloud.

## Sources
- Firebase pricing plans (Spark vs Blaze; Functions need Blaze): https://firebase.google.com/docs/projects/billing/firebase-pricing-plans ; https://www.activepieces.com/blog/firebase-pricing-2026-plans-costs-and-free-limits ; https://dev.to/androve2k/spark-vs-blaze-the-firebase-pricing-guide-i-wish-id-read-sooner-onb
- Supabase pricing (free tier, 1-week pause): https://supabase.com/pricing ; https://automationatlas.io/answers/supabase-free-tier-limits-2026/
- Free container hosting state 2026: https://agentdeals.dev/hosting-free-tier-comparison-2026 ; https://snapdeploy.dev/state-of-free-hosting
- MQTT free tiers: https://docs.emqx.com/en/cloud/latest/quick_start/introduction.md ; https://hivemq.atlassian.net/wiki/spaces/HCSP/pages/2753232955/HiveMQ+Cloud+Pricing+and+Feature+Comparison+Sheet
