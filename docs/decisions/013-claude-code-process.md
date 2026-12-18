# ADR-013 — How we build with Claude Code: process, loops, hooks and agents

**Status:** ACCEPTED on 16 Dec 2026 — parts A to D on 11 Dec, part E on 11–16 Dec. Every part is a **provisional base**: Matthew judges it by using it, and a later ADR supersedes any part that does not hold up. This file is now frozen.
**Date:** 11 Dec 2026 (parts A–D) · 16 Dec 2026 (part E, accepted)
**Deciders:** Matthew (decisions), Claude (research, options, recommendations)
**Replaces:** the Claude Code tooling plan of 15 Nov 2026 (`claude-code-setup.md` §3–4, `decisions.md` "Claude Code tooling" row). **Amends:** ADR-009 (working rules: hooks, agents, loops).
**Research:** `research/README.md` and `research/01`–`08`. Learning notes: `discovery-notes-2026-11-14.md` §9, 11 Dec entries (part E: the entry "step 1 of the handover, topic 4").

## The problem

Matthew wants to learn to build with AI agents "the right way, as accountably as possible", on a Pro plan, and to aim high without losing control. The November plan was written before the research and before several new Claude Code defaults (auto mode at start, forks, nested helpers, background sessions that push).

## Part A — The process

1. **Our own light process with borrowed skills**, plain Claude Code as the base. One big framework may be tested later.
2. **Every slice:** agree → SPEC.md (Matthew approves) → build in a new session → check (one command, same as CI) → fresh reviewer → Matthew explains the change in 5 sentences → Matthew types Git (slices 1–3) → 3 lessons lines.
3. **Risk levels decide review depth** (high / medium / low, list in `research/06` part 1).
4. **Trial at slice 3:** plain Claude Code against Pocock skills, same spec, model and effort. A pstack run stays open until the measured usage is known.
5. **Small CI from slice 1.** Full Cloudflare audit only before real deployment; `/security-review` on slices 5–7.
6. **Four levels:** pair → closed loop → orchestra → night shift. Go up when the proof is there (`research/06` part 4).
7. **Dev container from slice 3**; slices 1–2 on normal Windows in Manual mode.

## Part B — Loops (open item S-7)

1. Tests come first, from the approved SPEC.md.
2. **Claude stops and asks** when: the same failure comes back 3 times; it wants to change or delete an existing test; `interfaces.md` and SPEC.md disagree; anything matches an ask or deny rule.
3. **`/goal` from slice 6**, with "or stop after 10 turns" and "show the test output". Measure, then adjust. Slices 1–5 use normal turns.
4. No "% of the window used" stop rule (Matthew: stopping saves nothing if the debugging costs more). Before a big run, Matthew sets a budget.
5. **Automatic continue at usage limit: off** (project settings, and user settings in tooling step 2).
6. A **Stop quality gate** (a hook that runs the check when Claude wants to stop) is the program-judged version of `/goal`. Later, at level 2, compared with `/goal`.

## Part C — Hooks (open item S-11)

| Hook | Event | What it does |
|---|---|---|
| `block-git.sh` | PreToolUse, Bash/PowerShell/Monitor | Claude may only read with `git` and `gh` (unchanged, 11 Dec) |
| `after-edit.sh` | PostToolUse, Edit/Write | Runs the two below **in order** (hooks on one event run in parallel, so the guard could read a half-formatted file) |
| `format-on-save.sh` | via `after-edit.sh` | `ruff format` on `.py` files only. Dart at M2, C++ at M3. Never blocks |
| `test-guard.sh` | via `after-edit.sh`, and `--all` in CI and for the reviewer | Stops Claude when, in a `tests/` file, a line with `assert`, `pytest.raises` or `def test_` that is in `main` is gone or changed, or a skip/xfail is added |

- **No docs-reminder hook.** A Stop hook fires after every reply and cannot reach Claude without forcing another turn. "Docs updated?" goes into the slice checklist and the reviewer.
- Every hook has a test in `docs/claude-files/hooks/`. Proof on 11 Dec, Linux and Matthew's Windows laptop: format 12/12, guard 23/23, order 5/5; each hook broken on purpose six ways and every break caught.
- Claude must ask before editing `.claude/hooks/**` or `.claude/settings.json`.

## Part D — Agents and models (open items S-5, S-2)

1. **Roles are stages in a row**, not a crowd: plan (Matthew + main session in plan mode) → build (one builder) → check (programs) → review (fresh agent) → Matthew. Helpers may think; **one agent writes**. Several builders only for parts that meet only in `interfaces.md` (experiment E3, slice 4).
2. **Jobs a program can do are programs:** running tests, formatting, the test guard, Git rules. Matthew types Git.
3. **Agents:**

| Agent | Model | Tools | Notes |
|---|---|---|---|
| Main session (builder) | see 4 | edit + allowed commands | one at a time |
| `reviewer` | Opus | Read, Grep, Glob, Bash; no Edit/Write | same folder (a worktree copy starts from `main`, so it would review the wrong code); sees the change, SPEC.md and the rules; a finding needs proof; max 3 rounds; **no agent memory** (it must stay fresh) |
| `Explore` (replaces the built-in) | Haiku | Read, Grep, Glob | the built-in one now runs on Opus; check in E1 whether Haiku misses files |
| Plan (built-in) | session model | read-only | allowed |
| `general-purpose` | — | — | **denied**: it has every tool, so it would be a second builder |

4. **Model per slice, logged as hints:** slice 1 Sonnet, slice 2 `opusplan`, slice 3 trial Opus. After each: model, `/usage` share, repair work. **Model choice is not review level:** a cheaper model may write a migration, but it is still reviewed as high risk.
5. **`/advisor opus`: later**, as its own experiment in a slice where nothing else new is tried.
6. **Settings** (`claude-files/settings.json`): forks off (`CLAUDE_CODE_FORK_SUBAGENT=0`), no nested helpers (`CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1`), agent view and background sessions off until E3 (`disableAgentView: true`), agent teams stay off, `autoContinueAtUsageLimit: false`.
7. **Experiments E1–E4** as in `research/07`, each with a limit written first. E2 (two reviewers) counts real findings against noise.
8. **Backend rules (S-2):** `.claude/rules/backend.md` with `paths: backend/**`, so it loads only when Claude works in `backend/`.

## Part E — Install list, plugins and MCP tools, type checker, Python version

### E1. Rules for plugins and MCP tools

1. **No MCP servers in milestone 1.** Add one only when both are true: Matthew keeps copying data into the chat from another tool (the official trigger), and no CLI or script can do the job (what experienced engineers do: Boris Cherny, Armin Ronacher).
2. **Trifecta check before any MCP server:** write down the three legs (private data, untrusted content, a way to send data out) and cut at least one. Read-only where possible. Project scope (`.mcp.json`, visible in Git).
3. **Plugins only after review:** the "Will install" pane in `/plugin`, plus the plugin's `hooks/`, `.mcp.json`, `bin/` and `agents/`. A plugin that brings an agent able to edit files is a no (one writer, part D). Prefer copying single skill files over installing whole plugins.
4. **claude.ai connectors off in Claude Code:** `disableClaudeAiConnectors: true` in the project settings (done) and in the user settings (tooling step 2). Reason: Matthew's Gmail connector alone holds all three trifecta legs.
5. **`/context` after every install**, numbers recorded in `claude-code-setup.md` §4.5.
6. **Placing rules:** install a tool when its slice starts, not before; "later" needs a trigger that is a real event; one new thing per slice (slice 3 has the trial, slice 4 has E3).
7. **Settings that back these rules:** ask before `Edit(./.mcp.json)`, `Bash(claude mcp *)` and `Bash(claude plugin *)`, so Claude cannot add a server or plugin on its own.

### E2. The list

| When | What | Trigger or note |
|---|---|---|
| **Now** (tooling step 2, repo step 4) | ADR-013 files: settings, 4 hooks, `reviewer` and `Explore`, `rules/backend.md` | — |
| Now | `skill-creator` (official, global) | For writing our own skills |
| Now | Pocock `grilling`, `tdd`, `codebase-design`, `diagnosing-bugs` (copied files, project scope) | Fetched and checked 11 Dec: no hooks, no Git writes, no downloads |
| Now (slice 1) | **Pyright** (E3) as a dev package | Pinned version |
| **Later** | Supabase Postgres skill | Slice 2 starts |
| Later | Pocock `code-review`; Trail of Bits property testing + Hypothesis; ccusage | Slice 3 |
| Later | EMQX `mqttx-cli` skill | Slice 4 |
| Later | `pyright-lsp` (official plugin, type errors after every edit) | Claude hands over code that fails Pyright in two slices; not in slices 3–4 |
| Later | Context7 MCP | Claude uses an outdated FastAPI or SQLAlchemy API twice |
| Later | Postgres MCP | Only read-only, only a local dev database, only after the trifecta check |
| Later | Everything in `research/06` "Try later" (pstack by name, `/goal`, `/security-review`, Flutter plugin M2, PIO Agent M3, Playwright M4, Render and OpenTelemetry M5 …) | Unchanged |
| **Never** | claude.ai connectors in Claude Code | Trifecta |
| Never | Astral plugin; `ty` LSP | A second type checker gives a second truth |
| Never | GitHub MCP, emqx-mcp, the `research/06` "Skip" list | Unchanged |

Always-loaded skill text at slice 1, measured from the real files on 11 Dec (characters ÷ 4): about **300 tokens** (Pocock 211, `skill-creator` 88), far below the 4,000 limit. The real number comes from `/context` in repo step 4.

### E3. Type checker: Pyright

The check command was "lint, types, tests", but no type checker had been chosen. **Pyright in standard mode**, run as `uv run pyright` in the check command and in CI (allow rule `Bash(uv run pyright *)`).
- Test on 11 Dec (Linux): a file shaped like our backend and copies with planted bugs. ty, Pyright and mypy all caught the five normal bugs, and none gave a false alarm on SQLAlchemy 2.0 `Mapped[...]`. Only Pyright and mypy caught a string passed into a Pydantic `int` field (ty follows Pydantic's lax mode). None caught a wrong type passed to a SQLAlchemy model constructor.
- Why Pyright: it caught the most; it is mature; it is the engine of Pylance in VS Code, so the editor and the check agree; its language-server plugin is in Anthropic's official marketplace.
- **ty is watched.** Look again when Pyright takes over 30 s in CI, or at the end of milestone 1.

### E4. Python 3.14 (W-1)

- 3.13 has been security-only since its last bugfix release on 6 Oct 2026. 3.14 gets bug fixes until about Oct 2027 and security fixes until Oct 2030. 3.15 is two months old.
- Test on 11 Dec: our full library list resolves with ready-made wheels **for Windows and Linux** on 3.13, 3.14 and 3.15, with the same versions each time. A one-call-per-library smoke test passed 7/7 on 3.13.18 and 3.14.6, with deprecation warnings as errors; Pyright 0 errors; ruff clean.
- Slice 1: `requires-python = ">=3.14,<3.15"` and `.python-version` = `3.14`. Tooling step 9 installs 3.14.
- Found by the test, handled in slice 1: set `asyncio_default_fixture_loop_scope` for pytest-asyncio; import `CallbackAPIVersion` from `paho.mqtt.enums`; FastAPI's `TestClient` warns that `httpx` is deprecated there (check `httpx2`).
- **Move to 3.15** at the end of milestone 1 if CI passes on it.

## Rejected

- Several builders at once on one task; agents that run tests or commit (research/08).
- A docs-reminder Stop hook; a "% used" stop rule; agent memory for the reviewer.
- The reviewer in its own worktree; the built-in Explore on Opus.
- Part E: MCP servers in milestone 1; claude.ai connectors inside Claude Code; the Astral plugin and a second type checker; ty and mypy as the type checker (for now); Python 3.13 (security-only) and 3.15 (too new, not run here).

## Open risks

- Nothing here has run inside a real Claude Code session yet: hooks, settings, agent files, the `general-purpose` deny rule, `/goal` in the VS Code extension. Proof comes in tooling step 16 and repo step 4.
- Hooks run with the real `uv` and `ruff` only after step 2; whether Claude must re-read a file after ruff changed it is unknown.
- Haiku may miss files; one trial is a hint, not proof; Pro limits may make the experiments slow.
- Part E was tested in a Linux workspace, not on Windows. Untested: Pyright through `uv run` on the laptop; whether `disableClaudeAiConnectors` hides the connectors in the terminal and in the VS Code extension (`/mcp` must list none); the real token numbers. Proof in tooling step 2 and repo step 4.

## Why provisional

Matthew can follow these ideas but has not used them in a real build. Each choice follows what experienced engineers do (sources in the research files), and he judges it by trying it. A later ADR supersedes any part that does not hold up.
