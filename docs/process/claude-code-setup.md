# Claude Code setup for smart-parking v2

**Version:** 0.1 draft — 15 Nov 2026
**Status:** In use; changes arrive by pull request (until 22 Dec 2026 this line said "For Matthew's review"). Agenda item 8. Follows ADR-009 (CLAUDE.md, protected paths) and `milestone-1.md`.
**Method:** Every repository below was cloned and measured on 15 Nov 2026 (skill count, SKILL.md size, always-loaded description cost, hooks, agents, runtime dependencies, licence, last commit). The session's own plugin catalogue (Anthropic Directory) was searched for FastAPI, Flutter, security, code review, Git, TDD and firmware. Verdicts are mine; the install list is a proposal.

---

## 1. Terms (also in glossary.md)

- **Skill** — a folder with `SKILL.md`: a procedure or body of knowledge Claude loads *when the task matches*. Two costs: the **always-loaded** cost (name + description, read at every session start, ~30–80 tokens each) and the **on-invoke** cost (the full SKILL.md, only when used). Reference files under `references/` load only if the skill reads them.
- **Plugin** — a packaged bundle of skills, hooks, agents and commands installed from a **marketplace** (a Git repo listing plugins). One install, many pieces — including pieces you did not ask for.
- **Hook** — a shell command Claude Code runs at a fixed moment (`PreToolUse`, `PostToolUse`, `SessionStart`, `Stop`). Enforcement, not advice. Costs no context except what the command prints.
- **Deny rule** — `permissions.deny` in `.claude/settings.json`: Claude Code refuses the matching tool call outright. The cheapest guard there is.
- **Subagent** — a separate Claude with a fresh context started for one job (review a diff, explore the codebase). Its reading does not fill the main conversation; it returns a summary.
- **Context cost** — tokens added to every message. CLAUDE.md, rules and skill descriptions are paid on *every* turn; a 3,000-token skill invoked once a day is cheap, a 3,000-token always-on rule file is expensive.

## 2. What was measured

Token estimates = words × 1.35. "Always" = cost paid every session if the whole repo is installed. "On-invoke" = the one skill's SKILL.md when used.

| Repository | Skills | Always-loaded | Biggest skill on-invoke | Reference files | Hooks / agents | Needs | Last commit |
|---|---|---|---|---|---|---|---|
| forrestchang/andrej-karpathy-skills | 1 (+CLAUDE.md) | ~45 | 500 | 0 | 0 / 0 | — | 2026-04 |
| mattpocock/skills | 39 | ~1,500 | 2,800 (wayfinder) | 23k | 0 / 1 | Node for installer | 2026-11-12 |
| obra/superpowers | 15 | ~600 | 4,000 (executing-plans) | 40k | 1 hook (SessionStart injects ~3.4k) / 0 | Node | 2026-11-03 |
| addyosmani/agent-skills | 25 | ~2,300 | 5,000 (constraint-driven) | 13k | 0 / 4 | — | 2026-11-13 |
| anthropics/skills (official) | 20 | ~2,100 | 19,700 (claude-api) | 429k | 0 / 3 | Python/Node per skill | 2026-11-14 |
| affaan-m/everything-claude-code | **1,068** | **~43,000** | 8,400 | 159k | 4 hook files (27 hooks) / 310 agents | Node, Python | 2026-11-06 |
| DietrichGebert/ponytail | 6 (×2 copies) | ~290 | 1,200 (audit) | 0 | 2 lifecycle hooks (Node) | Node | 2026-10-29 |
| JuliusBrussee/caveman | 28 | ~1,250 | 2,550 (learn) | 6k | 1 / 6 | Python | 2026-11-13 |
| Graphify-Labs/graphify | 1 | ~60 | **8,700** | sidecar | PreToolUse hook on every file read | Python ≥3.10, pip package | 2026-11-14 |
| kepano/obsidian-skills | 7 | ~430 | 3,200 | 3k | 0 | Obsidian | 2026-11-11 |
| nextlevelbuilder/ui-ux-pro-max-skill | 7 (×2) | ~450 | 3,000 | 120k (CSV data incl. `flutter.csv`) | 1 / 1 | Python | 2026-11-15 |
| leonxlnx/taste-skill | 1 | ~330 | 6,300 | **103k** | 0 | Node (checker) | 2026-11-07 |
| tt-a1i/archify | 5 | ~400 | 3,400 | 57k | 0 | Node | 2026-11-15 |
| smshin1121/diagram-design | 1 | ~95 | 3,600 | 7.5k | 0 | — | 2026-04 |
| cloudflare/security-audit-skill | 1 | ~70 | 4,200 | 29k | 0 | Node for validators | 2026-09-14 |
| automazeio/ccpm | 1 | ~210 | 930 | 6k (scripts) | 0 | bash, `gh` | 2026-11-04 |
| anthropics/claude-code-security-review | GitHub Action | — | — | — | — | **API key (paid)** | 2026-02 |

From the session's Anthropic Directory catalogue (plugins, not repos): **Dart and Flutter** (official, partner tier, 25 skills + Dart MCP server), **Very Good AI Flutter Plugin** (community, 15 skills + hooks + MCP), **Flutter Skills** (community, 40 skills), **code-review** (official Anthropic, multi-agent PR review), **claude-code-review-council** (community, 6 reviewer agents), **finecomb** (community, exhaustive security checklist), **Flow** (backlog manager).

Two findings that drive everything below:
1. **Scale mismatch.** everything-claude-code alone would add ~43,000 always-loaded tokens — about ten times our CLAUDE.md, rules, and all our own skills together — to a repo that has no code yet. The studies in the 15 Nov survey (ETH Zurich; configuration-smells) showed context bloat lowers success and raises cost. Anything installed whole from the big catalogues is a mistake for this project; anything *borrowed one file at a time* is fine.
2. **Overlap with what we already wrote.** Karpathy's four principles, Pocock's "tracer-bullet tickets", Superpowers' "verification before completion", Ponytail's "smallest change" and addyosmani's "spec-driven development" are all *already* in CLAUDE.md, ADR-009, milestone-1 and the test plan. Installing them again would state the same rules twice with slightly different words — which is exactly how instruction files start to contradict themselves.

## 3. Verdicts, one per candidate

**Adopt** = install (project-scoped unless stated). **Borrow** = copy one file into our own skill or read it when writing ours; never installed. **Later** = adopt at the named milestone. **Skip** = not for this project, with the reason.

| Candidate | Verdict | Why | Cost if adopted |
|---|---|---|---|
| **Karpathy CLAUDE.md** | Borrowed already | Its four headings are our CLAUDE.md "Working style". Installing the skill too = duplicate. | 0 |
| **mattpocock — `git-guardrails-claude-code`** | **Adopt (script only)** | A tested PreToolUse hook that blocks `git push`, `reset --hard`, `clean -f`, `branch -D`, `checkout .`. We extend it to block `git commit` and `git add` too (ADR-009: Matthew runs Git). | 0 context; one bash script |
| mattpocock — `tdd` | **Adopt** | Red-green-refactor one vertical slice at a time; 770 tokens; matches test-plan L1 and our slices. | ~40 always / 770 on-invoke |
| mattpocock — `code-review` | **Adopt** | Reviews a branch on two axes, *standards* and *spec*, in parallel subagents. Exactly the "separate reviewer" the brief asks for. | ~50 / 1,500 |
| mattpocock — `grilling` / `grill-me` | **Adopt** | "Grill the user relentlessly about a plan." A tool for Matthew to use *on his own decisions* before accepting a card. Learning value, not code value. | ~30 / 450 |
| mattpocock — `to-tickets`, `to-spec`, `triage` | **Later (M2)** | Turns a plan into tracer-bullet GitHub issues with blocking edges. Needs `setup-matt-pocock-skills` first (it edits CLAUDE.md — review that edit). M1's tickets are already `milestone-1.md` §4; from M2 we file issues. | ~100 / 1,240 |
| mattpocock — everything else (36 skills) | Skip | Writing, TypeScript, course scaffolding, in-progress experiments. | — |
| **obra/superpowers** | **Skip (borrow two)** | Opinionated whole-workflow framework with a SessionStart hook that injects ~3.4k tokens every session and skills that assume *its* plan format. We have our own plan format. Borrow `verification-before-completion` (780 tokens — already our CLAUDE.md "run the verify command before reporting done") and `systematic-debugging` as reading. | — |
| **addyosmani/agent-skills** | **Borrow three** | Well-written, long (2–5k each), general. Read `documentation-and-adrs`, `api-and-interface-design`, `security-and-hardening` when writing our own `adr` and `interfaces` skills. Installing all 25 = 2.3k always-loaded of generic advice. | — |
| **anthropics/skills — `skill-creator`** | **Adopt (global, `~/.claude/skills`)** | The official way to write and *test* skills (eval runner). We will write 4–5 of our own; this is the tool for that. Used rarely → the 7k on-invoke cost is fine. | ~60 / 7,000 |
| anthropics/skills — `webapp-testing` | Later (M4) | Playwright against the Flutter Web console. | ~40 / 680 |
| anthropics/skills — rest | Skip | Office formats, artifacts, Claude API; not this project. | — |
| **everything-claude-code** | **Skip (borrow four)** | 1,068 skills, 310 agents, 27 hooks. Borrow as reading: `skills/fastapi-patterns` (project layout, Pydantic v2, DI, async, auth, httpx tests — close to our architecture §4), `skills/postgres-patterns`, `skills/dart-flutter-patterns` (null safety, sealed classes, Riverpod, GoRouter), `agents/fastapi-reviewer.md` + `agents/flutter-reviewer.md` as templates for our reviewer subagent. | — |
| **DietrichGebert/ponytail** | **Skip** | "Lazy senior dev: the smallest change that fully solves the task." Good idea — and it is CLAUDE.md "Simplicity" + ADR-004's one-service guard, word for word. Its two Node lifecycle hooks re-inject the rule every prompt. Two sources for one rule is a contradiction waiting to happen. If Claude over-builds despite CLAUDE.md, revisit. | — |
| **JuliusBrussee/caveman** | **Skip** | Compresses Claude's *replies* into telegraphic English. Independent testing found it saves 1–3 % of a real bill, because replies are a small share of tokens; and Matthew's goal is explanations he can learn from. Its `caveman-compress` for CLAUDE.md is tempting but our file is 63 lines already. | — |
| **Graphify** | **Later (M4+, if ever)** | Builds a knowledge graph so Claude reads a map instead of grepping. Pays off on large codebases; ours will be ~50 files at M1. Adds a pip package and a PreToolUse hook on every file read. Revisit when exploration visibly wastes tokens. | ~60 / 8,700 + hook |
| **kepano/obsidian-skills** | Skip | Only useful if Matthew keeps notes in Obsidian. Our docs are plain Markdown in the repo. | — |
| **ui-ux-pro-max** | **Later (M2)** | Design-rule search with a Flutter stack file (`flutter.csv`), palettes, typography, UX rules; Python script. Useful when the driver app screens are designed; useless before. Install project-scoped at M2 start. | ~450 / 3,000 + CSV lookups |
| **leonxlnx/taste-skill** | Skip | Builds marketing landing pages "at the level of figma.com" with shader effects; 103k tokens of references; Node checker. Wrong product. | — |
| **archify** | Skip for the repo; optional for portfolio | Turns descriptions into polished standalone HTML diagrams. Our diagrams are Mermaid in Markdown so Git can diff them and CI can render them. Archify is nice for a portfolio page later. | — |
| **diagram-design** | Skip | Same reasoning; 13 editorial diagram types as HTML/SVG. Mermaid stays. | — |
| **cloudflare/security-audit-skill** | **Adopt (project)** | Multi-phase audit (recon, adversarial review, validation, machine-readable report with validators). Run at milestone-1 slice 10 and before M5 deployment. Replaces the paid Anthropic GitHub Action for us. | ~70 / 4,200 + 29k refs when run |
| anthropics/claude-code-security-review (Action) | Skip | Needs an Anthropic API key in CI = paid per PR. The Cloudflare skill run locally covers it for a one-person repo. | — |
| **automazeio/ccpm** | Skip | PRD → epic → GitHub issues → *parallel agents*. The parallel-agent part is for teams; the ticket part Pocock's `to-tickets` does lighter. | — |
| Catalogue — **Dart and Flutter (official)** | **Later (M2)** | 25 skills (widget tests, integration tests, routing, JSON, architecture) + the Dart MCP server (analysis, fixes, hot reload from Claude). Partner-tier, maintained by the Flutter team. | ~1,000 always (install at M2, not before) |
| Catalogue — Very Good AI Flutter / Flutter Skills | Skip | Overlap with the official plugin; Very Good's hooks run `dart format` on every edit (fine, but we add that ourselves). | — |
| Catalogue — **code-review (official Anthropic)** | **Adopt at slice 10** | Multi-agent PR review with confidence scores, runs on PRs. Complements Pocock's local two-axis review. | command only |
| Catalogue — review-council, finecomb, Flow | Skip | Six reviewer agents or an exhaustive checklist is heavy for 20 bays; Flow is a backlog UI we do not need. | — |
| mcu-skills (alexex1993, from the survey) | **Borrow at M3** | Board-skill template (pinouts, strapping pins, `platformio.ini`, symptom table). Our `firmware` skill copies its shape. | — |

## 4. The setup for this repo

> **16 Dec 2026:** **ADR-013 is accepted** (parts A–D on 11 Dec; part E, the install list, plugins and MCP rules, type checker and Python version, on 16 Dec). Where this section and ADR-013 differ, ADR-013 wins. §4.5 and §5 below were rewritten from part E.

Context budget after Phase A: CLAUDE.md ~1,000 tokens + skill descriptions ~400 tokens + nothing else always-on. Everything heavier loads only when invoked.

### 4.1 `.claude/settings.json` (rewritten 11 Dec 2026)

The file itself is [`.claude/settings.json`](../../.claude/settings.json) (copied from the planning folder in repo step 4, 18 Dec 2026). Claude Code reads the rules in this order: **deny → ask → allow**.

| Group | What is in it | Why |
|---|---|---|
| **Allow** (runs without asking) | Exact commands only: `uv run python -m pytest`, `uv run ruff`, start Docker, read-only Git | In November `uv run *` was allowed. That can start any program |
| **Ask** (Matthew says yes or no) | New packages, database migrations, `platformio.ini`, the pin map, CI files, `docker compose down` | In November migrations were locked completely, so migration 001 could not be edited |
| **Deny** (never) | Accepted ADRs, real `.env` files, Git and GitHub changes, `rm -rf` | `.env.example` is now free, because slice 1 needs it |

New on 11 Dec (ADR-013): `CLAUDE_CODE_FORK_SUBAGENT=0` (no forks: a fork can edit in the background), `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1` (helpers may not start helpers), `disableAgentView: true` (no background sessions, which commit and push by themselves; on again for E3, which waits until after slice 4, ADR-015), `autoContinueAtUsageLimit: false`, deny `Agent(general-purpose)`, ask before editing `.claude/hooks/**` and `.claude/settings.json`, allow `bash .claude/hooks/test-guard.sh --all` for the reviewer.

New on 16 Dec (ADR-013 part E): `disableClaudeAiConnectors: true` (the claude.ai connectors such as Gmail stay out of Claude Code), allow `uv run python -m pyright` (the form changed on 18 Dec, W-4), ask before `Edit(./.mcp.json)`, `claude mcp` and `claude plugin`.

Other lines: `defaultMode: "default"` = Claude asks before commands that are not on the list (in VS Code the mode must show **Manual**; **checked 18 Dec: the extension does read it from another place.** Its own setting `claudeCode.initialPermissionMode` is machine-scoped, so only the VS Code *user* settings can hold it, not `.vscode/settings.json`. Unset, a new panel session starts in Auto. Set it to `manual`: tooling-setup step 20). Skipping all permissions is switched off. The PowerShell tool is switched off, because Bash rules do not cover it.

**Honest limit:** rules look at the text of a command. `uv run python -m pytest` is allowed and runs code that Claude wrote, and that code can do anything. Only a closed environment solves this (S-9). To write a new ADR, Matthew unlocks `docs/decisions/` for that moment.

### 4.2 Hooks (`.claude/hooks/`, four scripts, ADR-013)

**`block-git.sh`** (new 11 Dec, replaces `block-dangerous-git.sh`) lives in [`.claude/hooks/`](../../.claude/hooks/block-git.sh). Claude may only **read** with `git` and `gh`. Every other Git or GitHub command is blocked. It needs no helper program, and blocks when it is unsure. With `"onFailure": "block"` Claude Code also blocks when the script cannot start (needs version 2.1.295 or newer).

Test on the laptop, in Git Bash: `bash .claude/hooks/test-block-git.sh`. Expected last line: `passed: 56   wrong: 0`. It never runs Git. Result on 11 Dec: 56 of 56 in Linux and on Matthew's Windows laptop.

**`after-edit.sh`** (new 11 Dec, ADR-013) — PostToolUse on Edit/Write. Runs two scripts **in order**, because Claude Code runs hooks for the same event in parallel and the guard could otherwise read a half-formatted file:
1. **`format-on-save.sh`** — `ruff format` for `.py` files only, through `uv run --directory backend`. Dart at M2, C++ at M3. Never blocks; one visible warning if `uv` is missing.
2. **`test-guard.sh`** — stops Claude when, in a `tests/` file, a line with `assert`, `pytest.raises` or `def test_` that is in `main` is gone or changed, or a skip/xfail is added. Also runs as `test-guard.sh --all` (every test file against `main`, deleted ones too) for the reviewer and CI, which catches edits made with a Bash command.

Tests, run in Git Bash from the project folder: `test-format-on-save.sh` (12), `test-test-guard.sh` (23), `test-after-edit.sh` (5). Result on 11 Dec: all pass in Linux and on Matthew's Windows laptop. Each hook was also broken on purpose six ways; the tests caught every break.

**No `docs-reminder.sh`** (dropped 11 Dec): a Stop hook fires after every reply, and its message reaches Claude only by forcing another turn. "Docs updated?" is in the slice checklist and the reviewer's list instead.

### 4.3 Project skills to write (`.claude/skills/`, ours, with `skill-creator`)

| Skill | Trigger | What it holds | Approx. size |
|---|---|---|---|
| `adr` | "new ADR", "supersede ADR-00x", "decision card" | Our ADR template (context, options, trade-off table with the brief's five criteria, recommendation, decision, rejected, open risks), the supersede-never-edit rule, the decisions.md index row format. Borrows from addyosmani `documentation-and-adrs`. | ~600 tokens |
| `slice` | "start slice N", "new SPEC.md", "slice done" | Per-slice `SPEC.md` template (goal, verify command, learn note, files touched, out of scope), the milestone-1 Git loop with expected output, the done checklist (tests, docs, CLAUDE.md prune). | ~700 |
| `interfaces` | any change to MQTT/REST/WS, "payload", "endpoint" | Conventions from `interfaces.md` §1, the change-control rule (edit interfaces.md + openapi.yaml + recorded payloads + regen client in one PR), the error-code list location, the one-version-older compatibility rule. Points to the files; does not copy them. | ~500 |
| `backend-conventions` → **now `.claude/rules/backend.md`** (ADR-013, S-2) | editing `backend/**` | Folder shape (architecture §4), pure state machine rule, `require_role()` on every route, problem-details errors, fake-clock injection, Alembic rules. Borrows from ECC `fastapi-patterns`. Later moves to `backend/CLAUDE.md` if it proves to be needed every session. | ~700 |
| `firmware-conventions` (M3) | editing `firmware/**` | Pin map ownership, no-PSRAM assumption, payload size ≤ 256 B, brightness cap ≤ 40 %, sequential sensor firing, host-test-first. Shape borrowed from mcu-skills. | ~600 |

Always-loaded cost of all five descriptions ≈ 250 tokens.

### 4.4 Subagents (`.claude/agents/`, rewritten 11 Dec, ADR-013)

Files in [`.claude/agents/`](../../.claude/agents/), copied there from the planning folder in repo step 4.

| Agent | Model | Tools | Job |
|---|---|---|---|
| `reviewer` | Opus | Read, Grep, Glob, Bash; no Edit/Write | Fresh review of the slice against SPEC.md, the rules and the docs checklist. Runs the check command and `test-guard.sh --all`. A finding needs proof; max 3 rounds; no agent memory. Works in the same folder: a worktree copy starts from `main`, so it would review the wrong code |
| `Explore` | Haiku | Read, Grep, Glob | Replaces the built-in Explore, which now runs on the session model (Opus). Check in E1 whether it misses files |

`general-purpose` is denied (it has every tool, so it would be a second builder). Plan (built-in, read-only) stays.

### 4.5 Install plan and context budget (rewritten 16 Dec 2026, ADR-013 part E)

**Placing rules:** a tool is installed when its slice starts, not before; "later" needs a trigger that is a real event; one new thing per slice (slice 4 has the two reviewers, ADR-015).

| When | Install | Always-loaded Δ (measured 11 Dec, characters ÷ 4) |
|---|---|---|
| **Tooling step 2** (laptop) | `skill-creator` (global); user settings: `disableClaudeAiConnectors: true`, `autoContinueAtUsageLimit: false`; Python 3.14 through uv; Node LTS (for Pyright and `npx skills`) | +88 |
| **Repo step 4** | Settings, 4 hooks, `reviewer`, `Explore` and `rules/backend.md` → `.claude/`; Pocock `grilling` `tdd` `codebase-design` `diagnosing-bugs` (project scope) | +211 (rule file only when in `backend/`) |
| **Slice 1** | Pyright as a dev package (`uv run python -m pyright` in the check command and CI); `requires-python = ">=3.14,<3.15"` | 0 |
| Slice 2 | Supabase Postgres skill. ✅ **Installed 22 Dec 2026** (slice 2 planning, Matthew's yes): `supabase-postgres-best-practices` only, from `supabase/agent-skills` (MIT) at commit `c9be0e931b7930f7d02126d04774d904c381e7d7` (2 Oct 2026, the same commit the research saw), copied byte for byte into `.claude/skills/supabase-postgres-best-practices/` (36 Markdown files, 53 KB of rules). E1 review: every file read; no scripts, hooks, MCP config, downloads or Git commands; the repo's `.mcp.json` and plugin files were not copied. Its header says version 1.1.1, its changelog 1.6.0 (their slip). The general `supabase` skill was not installed (too broad, research/03) | Always loaded: ≈ +290 (its description, `/context` 24 Dec). When used: ≈ +0.8k to load (3,231 characters ÷ 4), then ≈ 0.3–0.5k per rule file, read on demand. `/context` before and after loading showed +4.7k, mostly two copies of the first report, so it could not isolate the skill |
| ~~Slice 3~~ | **Not installed, not needed (ADR-015):** Pocock `code-review`; Trail of Bits property testing + Hypothesis; ccusage | 0 |
| Slice 4 | EMQX `mqttx-cli` skill | ≈ +90 |
| Slices 5–7, 10 | Built-in `/security-review`; Sentry `gha-security-review` at slice 10 | 0 |
| M2 | Official Dart and Flutter plugin (+ Dart MCP server, after the trifecta check), `ui-ux-pro-max` **or** impeccable, Pocock `to-tickets` | ≈ +1,500 |
| M3 / M4 / M5 | `firmware-conventions`, PIO Agent, Wokwi / Playwright (`webapp-testing`) / Render skills, OpenTelemetry, full Cloudflare audit | small each |

**Later, with a trigger (not a date):**

| Tool | Trigger |
|---|---|
| `pyright-lsp` (official plugin: type errors after every edit) | Claude hands over code that fails Pyright in two slices. Not in slices 3–4 |
| Context7 MCP | Claude uses an outdated FastAPI or SQLAlchemy API twice |
| Postgres MCP | A real, repeated need; then read-only, local dev database only, after the trifecta check |
| ty instead of Pyright | Pyright takes over 30 s in CI, or the review at the end of milestone 1 |
| pstack by name, `/goal`, Superpowers, Probity, Graphify … | As in `research/06` part 2 and ADR-013 |

**Never:** claude.ai connectors inside Claude Code; the Astral plugin and the ty language server (a second type checker gives a second truth); GitHub MCP, emqx-mcp and the `research/06` "Skip" list; the official code-review PR plugin (S-1: one reviewer).

**Rules for every plugin and MCP server (ADR-013 E1):** no MCP in milestone 1 unless Matthew keeps copying data into the chat from another tool *and* no CLI or script can do it; the trifecta check first; plugins only after reading the "Will install" pane, `hooks/`, `.mcp.json`, `bin/` and `agents/` (an agent that can edit files is a no); prefer copying single skill files. Claude must ask before `Edit(./.mcp.json)`, `claude mcp` and `claude plugin`.

**Budget:** about **300 tokens** of skill descriptions at slice 1, about 830 by slice 4, plus our own skills once written (§4.3). Limit: about 4,000 tokens of standing instructions at session start. **Measure, don't guess:** `/context` after repo step 4 and after M2 starts; record the numbers here.

| Measured with `/context` | When | Number |
|---|---|---|
| Session start, after repo step 4 | 18 Dec 2026; Claude Code 2.1.348 in a terminal in VS Code; Sonnet 5.5; project, local and user settings loaded | **21.8k of 400k tokens (5%).** System prompt 2.9k, system tools 11.8k, MCP server instructions 273, custom agents 128 (`Explore` 63, `reviewer` 65), memory files 1.8k (`CLAUDE.md`), skills 3.4k (23), messages 1.6k |
| Skills by source (`/context all`) | same | Project, ours (4): about **270** (`codebase-design` 100, `diagnosing-bugs` 60, `grilling` 60, `tdd` 50). User (2): about 270 (`principles-check` 160, `skill-creator` 110). Built-in to Claude Code (17): about **2,830** (`dataviz` 480, `code-review` 480, `claude-api` 400, `update-config` 260, 13 more at 150 or less) |
| Against the plan | same | The estimate for our skills was about 300 tokens (Pocock 211 + `skill-creator` 88); measured 380 (270 + 110), about 27% more. Still far below the limit. **The 27 claude.ai skills are gone** (none of `job-scout`, `cv-*`, `docx` … is listed): the sync is off (T2-6) and there is one `skill-creator`, not three |
| Against the 4,000-token limit | same | Ours: `CLAUDE.md` 1.8k + project skills 0.27k + user skills 0.27k + agents 0.13k = **about 2.5k**, under the limit. With the built-in skills (2.8k) and MCP server instructions (0.27k): **about 5.6k**. The built-in part is Claude Code's own and not ours to remove |
| MCP tools in the list (`/context all`) | same | 7 tools, loaded on demand, none shown by `/mcp`: `mcp__ide__executeCode` and `getDiagnostics` (the VS Code bridge), `mcp__claude-code-remote__list_events`, and four `mcp__plugin_claude-platform_docs__*` tools (a built-in Claude Code plugin that depends on a feature flag and the login) → handover T2-8 |

## 5. Install commands (rewritten 16 Dec 2026; Matthew runs them)

**Tooling step 2, on the laptop (Git Bash):**

```
uv python install 3.14
npx skills add anthropics/skills --skill skill-creator -g
```

Then add these two lines to the **user** settings file `~/.claude/settings.json` (create it if it does not exist; keep anything already in it):

```
"autoContinueAtUsageLimit": false,
"disableClaudeAiConnectors": true
```

Proof: start `claude`, run `/mcp`: no claude.ai connectors (Gmail, Calendar, Drive …) may be listed.

**Repo step 4, from the new repo root:**

```
npx skills add mattpocock/skills --skill grilling
npx skills add mattpocock/skills --skill tdd
npx skills add mattpocock/skills --skill codebase-design
npx skills add mattpocock/skills --skill diagnosing-bugs
```

Then `/context` in a new Claude Code session; write the number into §4.5.

**Done 18 Dec 2026 (repo step 4), as copied files, without the installer.** Source: `github.com/mattpocock/skills` at commit `349eb107553f051004ac8fb48323ba4e0e804193` (committed 18 Dec 2026, 14:01 UTC). The repo had changed since the 11 Dec review (`diagnosing-bugs` now has a script), so the ADR-013 E1.3 review was done again: every file read in full, plus a search for hooks, `allowed-tools`, MCP, network calls and Git writes. Result: none found. The one script, `hitl-loop.template.sh`, only prints prompts and reads typed answers. Installed unchanged (9 files, byte-compared) in `.claude/skills/`: `grilling` (from `skills/productivity/`), `tdd`, `codebase-design`, `diagnosing-bugs` (from `skills/engineering/`). Not copied: the four `agents/openai.yaml` files (display data for OpenAI tools). Things to know:
- `grilling` and `codebase-design/DESIGN-IT-TWICE.md` tell Claude to start sub-agents. Here these can only be `Explore` and `Plan` (read-only), because `general-purpose` is denied; "3+ in parallel" is costly on the Pro plan, so use it on request only.
- `diagnosing-bugs` says "refuse to give up"; `CLAUDE.md` wins ("same failure a third time: stop and ask").
- The skills read `GLOSSARY.md` "if it exists"; ours is `docs/glossary.md`, so they do not find it. The files stay unchanged so that they can be compared with the source later.
- To update: fetch a newer commit, read the diff, repeat the review.

**Slice 1, inside `backend/` (Claude proposes, the ask rule makes Claude Code ask first):** `uv add --dev pyright`. The exact version is pinned in `uv.lock`.

`npx skills` is the skills.sh installer (Node ≥ 22). Alternative with no Node: copy the skill folders by hand into `.claude/skills/`; they are plain files. Later tools get their command when their slice starts, after the review rule (the exact names change too often to write them down now). The official plugin marketplace (`claude-plugins-official`) is added by Claude Code itself on the first interactive start; a later plugin install looks like `/plugin install pyright-lsp@claude-plugins-official` (check the name at that time).

## 6. Weak points

- **Hooks on Windows:** the scripts pass their tests in Git Bash (11 Dec), but they have not yet fired inside a real Claude Code session, and the format hook has not yet run with the real `uv` and `ruff`. Proof in tooling step 16 and repo step 4.
- **Skills drift.** Pocock's and Cloudflare's skills update weekly. Project-scoped copies are frozen snapshots — good for stability, bad for fixes. Re-run `npx skills update` at each milestone end, read the diff.
- **One reviewer** (decided 11 Dec). The trial at slice 3 shows which one. The Anthropic PR plugin is not installed.
- **`setup-matt-pocock-skills` edits CLAUDE.md.** Review the diff before accepting; our file has a line budget.
- I did not run any of these skills end-to-end; the verdicts rest on reading them and on their sizes. The first slice is the real test.

## 7. Open items

> **11 Dec 2026:** a large research is in [`research/`](research/README.md). It changes several verdicts in §3 and §4. Until ADR-013 is written, `research/README.md` wins where they differ.

| # | Item |
|---|---|
| S-1 | Pocock reviewer vs Anthropic PR plugin. **11 Dec:** start with one reviewer; the trial at slice 3 compares the built-in `/code-review` with Pocock's. **16 Dec (ADR-013 E2):** the PR plugin is not installed. |
| S-12 | ✅ **Decided 16 Dec (ADR-013 part E):** install list now/later/never, plugin and MCP rules, claude.ai connectors off, Pyright, Python 3.14. |
| S-2 | ✅ **Decided 11 Dec (ADR-013):** `.claude/rules/backend.md` with `paths: backend/**`. |
| S-3 | Graphify trigger: define "exploration cost visible" as > 20 % of a session's tokens spent in Read/Grep (from `/context`). |
| S-4 | **Flagged 10 Dec 2026, not decided.** The §3 line "mattpocock — everything else (36 skills): Skip" is wrong: some of those are engineering skills. Candidates to study: Pocock `domain-modeling`, `grill-with-docs`, `codebase-design`, `diagnosing-bugs`; addyosmani `doubt-driven-development`. Matthew wants more research on engineering skills and agents when we reach the plugins and skills setup. **11 Dec, researched:** `codebase-design` and `diagnosing-bugs` yes; the other three borrow ideas only (reasons in `research/04-deep-reads.md`). |
| S-5 | ✅ **Decided 11 Dec (ADR-013 part D):** roles as stages with one writer; `reviewer` (Opus, read-only, same folder) and `Explore` (Haiku); `general-purpose` denied; forks, nested helpers, agent view and teams off; experiments E1–E4; model per slice logged. Research: `research/07`, `research/08`. |
| S-6 | ✅ **Git guard, new version (§4.2). Tested on 11 Dec: 56 of 56 in Linux and 56 of 56 on Matthew's Windows laptop in Git Bash.** Still to prove: that Claude Code really starts the hook (W-2, `tooling-setup.md` step 16b). |
| S-11 | ✅ **Decided and tested 11 Dec (ADR-013 part C):** format-on-save (Python) and a test guard, run in order by `after-edit.sh`; no docs-reminder. |
| S-7 | ✅ **Decided 11 Dec (ADR-013 part B):** stop and ask at the third repeat of a failure, before changing a test, when interfaces.md and SPEC.md disagree, at any ask/deny rule; `/goal` from slice 6 with a turn limit; no auto-continue. |
| S-8 | ✅ **Closed 30 Dec 2026 (ADR-015):** no trial and no second framework. Reopen only when a real problem comes up that our own process does not solve. |
| S-9 | ✅ **Closed environment: agreed 11 Dec, moved on 30 Dec (ADR-015).** Dev container before slice 6; until then normal Windows with Manual mode. The laptop has 16 GB of memory. **Warning found after the decision:** VS Code gives the container the Windows GitHub login by default. So at setup: (1) in the VS Code **user** settings on Windows set `dev.containers.gitCredentialHelperConfigLocation: "none"`, `dev.containers.copyGitConfig: false`, `dev.containers.dockerCredentialHelper: false`, and `github.gitAuthentication`, `git.terminalAuthentication`, `git.useIntegratedAskPass` to `false` for the container; (2) **prove it**: `git push --dry-run` inside the container must fail. If it does not fail, run Claude Code in a plain container from the terminal, without VS Code in between. |
| S-10 | **Review of the November docs:** `private/review-2026-12-11-november-docs.md`. The table at its top shows what is fixed and what is still open. |

## Sources
- Repositories cloned 15 Nov 2026: github.com/{forrestchang/andrej-karpathy-skills, mattpocock/skills, obra/superpowers, addyosmani/agent-skills, anthropics/skills, affaan-m/everything-claude-code, DietrichGebert/ponytail, JuliusBrussee/caveman, Graphify-Labs/graphify, kepano/obsidian-skills, nextlevelbuilder/ui-ux-pro-max-skill, leonxlnx/taste-skill, tt-a1i/archify, smshin1121/diagram-design, cloudflare/security-audit-skill, automazeio/ccpm, anthropics/claude-code-security-review}
- Caveman measured savings 1–3 % of bill: https://www.implicator.ai/caveman-claude-code-skill-cuts-output-20-your-bill-barely-notices-2/
- Ponytail description and hooks: https://skillselion.com/guides/ponytail-skill-claude-code-guide ; https://www.mindstudio.ai/blog/ponytail-ai-coding-minimalism-plugin
- Graphify: https://www.mejba.me/blog/graphify-knowledge-graph-codebase-claude-code ; https://github.com/Graphify-Labs/graphify
- Cloudflare security-audit: https://redreamality.com/blog/cloudflare-security-audit-skill-for-coding-agents/ ; https://github.com/cloudflare/security-audit-skill
- Pocock skills overview: https://dev.to/yimtheppariyapol/mattpocockskills-review-a-real-engineers-claude-160k-stars-4d3f
- Claude Code docs (hooks, settings, skills): https://code.claude.com/docs/en/hooks ; https://code.claude.com/docs/en/settings ; https://code.claude.com/docs/en/skills
- Survey of 15 Nov: `survey-agentic-repo-conventions-2026-11-15.md`
