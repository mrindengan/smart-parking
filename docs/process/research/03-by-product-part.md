# 03 · Compare by product part

Which repo knows something useful about each part of smart-parking? "Knows" means: it has facts about that technology, not only general advice.

## Overview

| Part | When | Best source | What to do |
|---|---|---|---|
| Backend API (FastAPI) | Slice 1 | Official FastAPI skill | **Borrow** into our own short backend rules |
| Database (Postgres) | Slice 2 | Official Supabase Postgres skill | **Try** at slice 2 |
| Bay logic (state machine) | Slice 3 | Trail of Bits property tests | **Try** at slice 3 |
| MQTT | Slice 4 | Official EMQX `mqttx-cli` skill | **Try** at slice 4 |
| Live updates (WebSocket) | Slice 8 | Nothing good found | Write our own rules |
| Security | Slices 5 and 10 | OpenAI threat model, Sentry, Cloudflare | **Borrow** small, full audit later |
| CI/CD | Slice 10 | `actionlint`, Sentry `gha-security-review` | **Normal tools first** |
| App and web console (Flutter) | M2, M4 | Official Flutter plugin | **Install** at M2 |
| UI/UX design | M2, M4 | impeccable, ui-ux-pro-max | **Compare** at M2, keep one |
| Firmware and hardware | M3 | PIO Agent, Wokwi | **Try** at M3 |
| Hosting | M5 (bench earlier) | Official Render skills | **Try** 2–3 skills |
| Monitoring | M5, small start at slice 4 | Addy's checklist, OpenTelemetry skills | **Borrow** now, tools later |
| Docs | Always | Our own docs system | Keep ours |

---

## 1. Backend API: FastAPI, SQLAlchemy, Alembic

| Source | Good | Not good for us |
|---|---|---|
| **Official FastAPI skill** (3,319 tokens, inside the `fastapi` pip package) | Written by the FastAPI team, so it always matches the version we use | Prefers SQLModel, we use SQLAlchemy. Nothing about WebSocket |
| Jeffallan `fastapi-expert` (1,832) | Async SQLAlchemy, JWT, WebSocket | One person, no tests found |
| ECC `fastapi-patterns` (~3,900) | Project folders, services, tests with httpx | Long. Read it once |
| wshobson Python skills (16, ~1,500 each) | `python-resilience`, `python-testing-patterns` | General knowledge Claude already has |
| Trail of Bits `modern-python` (2,481) | uv + ruff, like our choice | Uses `ty` for types; we have not chosen a type checker |

**Pick:** write `.claude/rules/backend.md`, about 40 lines, that loads only when Claude works in `backend/`. Content: our own decisions (SQLAlchemy not SQLModel, rules live in `domain/`, errors, transactions) and only the FastAPI points Claude gets wrong. This also answers open question **S-2**: path rules instead of a skill or a second CLAUDE.md.

**No repo is good at Alembic migrations.** Our protection is our own: a migration is high risk, you read it, and CI runs it on an empty database.

## 2. Database: Postgres on Supabase

| Source | Good | Not good for us |
|---|---|---|
| **`supabase-postgres-best-practices`** (441 tokens + small rule files) | Official. Loads only the needed rule: indexes, foreign keys, locks, `SKIP LOCKED`, constraints | Some rules are about Supabase RLS |
| `supabase` skill (3,349) | Tells Claude to read the changelog first | Triggers on **any** Supabase task. We use Supabase mostly as a normal Postgres, so it is too much now |
| wshobson `postgresql-table-design` (1,976) | Good table design list | One more long file |
| crystaldba/postgres-mcp | Explains slow queries, read-only mode | Needs database access. Never on real data |

**Pick:** the Postgres skill at slice 2. The lock rules are useful for "two drivers, one bay".

## 3. Bay logic: the state machine

This is the heart of the product. Two methods, and they do different things:

| Method | Question it answers | Source |
|---|---|---|
| **Property test** | "Does our **code** keep the rules with thousands of random event orders?" | Trail of Bits `property-based-testing` + Hypothesis |
| **Model check** | "Is our **design** right, for every possible order of events?" | pstack `statechart` (TLA+) |

Example rules for slice 3: *the same events in the same order always give the same state*; *an unknown sensor state never turns into "free" without a new message*. (You must check these against ADR-008.) The rule *a bay never has two active reservations* belongs to slice 6, where reservations are built.

**What the evidence says about the model check.** The gstack team tested pstack's model-check chain on 30 real state bugs. A simple request, "write a test that catches the bug", left a working check in 70% of sessions. pstack's chain: 31%, and it cost 8 times more per session on Opus. Reason: the model is written by hand, and nothing connects it to the real code. (The test used known bugs. It did not test the method for a **new design**.) On the other side there is one review where `/statechart` found a double confirmation in a small made-up app.

**Pick:** property test for sure (already in our plan). Model check only as a learning experiment after the slice works. If it finds something, turn it into a normal test.

## 4. MQTT: Mosquitto and EMQX

| Source | Good | Not good for us |
|---|---|---|
| **EMQX `mqttx-cli` skill** (88 always, 1,835 when used) | Official. Knows our exact problems: retained messages, last will, sessions, QoS. Warns that "published" does not mean "received" | Needs the MQTTX command line program |
| emqx-mcp-server | Talks to the EMQX Cloud | Can disconnect clients and publish messages. Last change February 2026 |

**Pick:** the MQTTX skill at slice 4. It also teaches you MQTT because you can type the same commands.

## 5. Live updates: WebSocket

I found no good skill for FastAPI + WebSocket + Flutter. We write the rules from our architecture doc: what happens after a lost connection, how the screen gets the full state again, what happens with 2 operators at the same time.

## 6. Security

| Source | Size and cost | When |
|---|---|---|
| OpenAI `security-threat-model` (1,389) | Small. **Asks you to confirm its assumptions** before it writes | Slice 5 (login and roles) |
| OpenAI `security-best-practices` (2,153) | Has a FastAPI file | Read when writing backend rules |
| Built-in `/security-review` | Nothing to install. Looks only at the changes of **one branch** | On the branches of slices 5, 6 and 7, and every high-risk change |
| Sentry `gha-security-review` (2,229) | Workflows only | Slice 10 |
| Trail of Bits `supply-chain-risk-auditor` (1,740) | Checks our packages | Before M5 |
| Cloudflare `security-audit` (~9,300 + more), **full audit** | Their README says 1–2.5 hours and **$17–51** for a medium repo; 20–40 minutes for a small one | Once, before real deployment |
| Cloudflare, **diff review** | Looks at one change only, with one agent | Compare with `/security-review` at slice 5 |

**This changes the November plan.** In November we planned the Cloudflare audit at slice 10. I did not see the cost then. On your Pro plan it could use a large part of a week. I now suggest `/security-review` on the branches where login, reservations and check-in are built (slices 5–7), because it only sees the changes of one branch. At slice 10 it would mostly see CI files. The full Cloudflare audit comes once, before real deployment. Anthropic's `security-guidance` plugin is another option to read later.

## 7. CI/CD: GitHub Actions

| Source | Good | Not good for us |
|---|---|---|
| **Normal tools**: `actionlint` (workflows), `hadolint` (Dockerfile) | Exact, free, no tokens | Only find known mistakes |
| cc-devops-skills (generator + validator pairs) | Explains best practice | Last change July. Big files |
| OpenAI `gh-fix-ci` (912) | Reads the failed check, makes a plan, **waits for your yes** | Needs `gh` login |
| Claude Code GitHub Action | Claude inside GitHub | Needs an API key or token. Not now |

## 8. App and web console: Flutter

| Source | Good | Not good for us |
|---|---|---|
| **flutter/agent-plugins** (official, 25 skills, ~1,500 tokens always) | From the Flutter team. Widget tests, integration tests, layout errors. With an MCP server: Claude sees analysis errors and can hot reload | Costs tokens every session, so install at M2, not before |
| Very Good Ventures plugin (15 skills, ~3,200 always) | Real company, serious quality rules | Built around Bloc, we chose Riverpod. Its hooks need `jq` and their own command line tool |
| ECC `dart-flutter-patterns` | One of the few files with **Riverpod and GoRouter** | Read and borrow the good lines |

**Pick:** official plugin at M2 + `.claude/rules/app.md` with our Riverpod decisions.

## 9. UI/UX design

| Source | Good | Not good for us |
|---|---|---|
| **impeccable** (~150 always) | `critique`, `audit`, `polish`, `harden`. Has a mode for dashboards (= operator console) and notes for Android and iOS | Its automatic checker and live mode only understand web HTML/CSS, not Flutter |
| **ui-ux-pro-max** (665 always) | Searchable rules. Its Flutter file was checked in August 2026 against Flutter 3.44 | Needs Python. Many style options can distract |
| emilkowalski | Nice idea: `break-ui` tries long names, empty lists, slow network | Web only |
| taste-skill, hallmark | Beautiful marketing pages | Wrong kind of product |

**Pick:** at M2 try impeccable and ui-ux-pro-max on one screen (the bay map), keep the better one. Your own `principles-check` skill stays for design decisions.

## 10. Firmware and hardware: ESP32-S3, PlatformIO

| Source | Good | Not good for us |
|---|---|---|
| **PIO Agent** (`platformio-mcp` 3.1.0) | Made for PlatformIO, our choice. Build, flash, monitor, pin check. Risky actions wait for a human | Young project, one main author. Last change 7 November |
| **Wokwi CLI** | Simulator: test firmware **before your hardware arrives** | Needs an account token |
| ezrover ESP32 skill (1,627) | Pin traps | One trap is for the old ESP32, not the S3. Check every line with the datasheet |
| adamlipecz | "Do not continue until the hardware is clear" | ESP-IDF, no licence. Copy the idea only |
| mcu-tinkering-lab | Table: crash message → cause. Wiring document | ESP-IDF |
| Espressif official skills repo | — | Empty. Check again at M3 |
| Espressif documentation MCP | Official docs | Needs a login |

**Pick:** PIO Agent at M3, Wokwi earlier if you want to start firmware before the hardware comes. A human rule stays: **Claude never chooses a pin. You check it.**

## 11. Hosting

Render official skills: `render-blueprints`, `render-deploy`, `render-debug` (the repo has 22; we need about 3). For the real building the plan is a small server with Docker Compose. For that I found no strong skill, so we use our deployment doc and Addy's launch checklist.

## 12. Monitoring

| Source | Use |
|---|---|
| Addy `observability-and-instrumentation` (3,487) | Good first step: "write 2–4 questions an on-call person will ask". Ours: *Is every sensor alive? When did bay A3 last change? Is the broker connected?* |
| OpenTelemetry skills, `otel-python` | At M5, if we need it |
| wshobson `incident-runbook-templates` | At M5 |

**Pick:** structured logs and the questions from slice 4. No extra tool yet.

## 13. Docs

Your own system (ADR, glossary, decisions index, milestone doc) is already stronger than the skills I saw. One warning: Pocock's `domain-modeling` **deletes** old decision records. Our rule is: never delete, only supersede. So we do not install it. We borrow three habits: question unclear words, invent example situations, check if code and glossary use the same words.

---

## What I see in this table

1. **Official sources win here**: FastAPI, Supabase, EMQX, Flutter, Render. They are small, current and safe.
2. **Nobody covers our mix** (MQTT + reservations + sensors + Flutter). The links between the parts are our own work, and `interfaces.md` is the most important file for that.
3. **Install late.** Each part-specific tool waits until its slice or milestone. So the daily setup stays light.
