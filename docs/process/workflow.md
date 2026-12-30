# Working manual — how a slice gets built

**Version:** 0.2 — 11 Dec 2026 (loops, hooks and agents from ADR-013; version 0.1 was 15 Nov 2026) · **18 Dec 2026:** §1 adds the chat with the connected folder and the desktop Code tab (handover DT-1) · **19 Dec 2026:** §2a planning, §2b lessons and checks, §2c how to review
**For:** Matthew, and any Claude session helping him. This is the "what do I do now" page. Rules come from ADR-009/010, `claude-code-setup.md`, `git-plan.md`, `milestone-1.md`. Priorities set by Matthew: **accuracy first, token efficiency second, speed last.**

---

## 1. The three places and what happens in each

| Place | Use it for | Never for |
|---|---|---|
| **Claude Project** (claude.ai, mentor) | deciding (decision cards → ADRs), understanding (explanations, glossary), reviewing designs and docs, retros, planning the next slice, updating docs | writing or running code |
| **Claude chat with the repo folder connected** (the Claude app, folder added through the desktop app) | the same as the Project, plus writing docs, notes and the handover directly in the folder: talks (like session 3b), research, guided laptop steps | writing or running code in the repo |
| **Claude desktop app, Code tab** | **not for smart-parking** (handover DT-1): its connectors arrive by themselves, and our setup was proven in the terminal and VS Code. It stays for the job scout (Application Desk) | smart-parking, until the DT-1 test passes |
| **Claude Code — VS Code extension** (the default) | building a slice: SPEC.md, code, tests, running Verify, drafting commit messages, reviewing a diff with the `reviewer` agent | Git state changes (hook blocks them), decisions |
| **Claude Code — CLI** (`claude` in a terminal) | the same as the extension, when VS Code is not open or for a quick question about the repo; `/context`, `/doctor`, `/model` | — |
| **Your own terminal (Git Bash / PowerShell)** | every `git add/commit/push`, `gh pr create`, `docker compose up`, `flutter run`, flashing firmware | — |

**After repo step 4 the docs live in the repo:** connect `C:\dev\smart-parking` to chats, not `Documents\smart-parking-v2`. Step 4's pull request was merged on 19 Dec 2026, so that copy is no longer needed as a backup; Matthew decides when to delete it.

Rule of thumb: *decide in the Project, build in Claude Code, commit in your terminal.* If you are unsure which, ask: "does this change what the system is (Project) or how it is written (Claude Code)?"

## 2. One slice, start to finish

```
 ┌─ Project ────────────────────────────────────────────┐
 │ 1. "Read Where we stopped. Next slice is N."          │
 │ 2. Any open decision for slice N? → card → ADR.       │
 │ 3. Agree the slice's goal, Verify command, Learn note.│
 └───────────────────────────┬───────────────────────────┘
                             ▼
 ┌─ Claude Code ─────────────────────────────────────────┐
 │ 4. /clear  →  git switch -c feat/m1-NN-name (you)      │
 │ 5. Plan: grilling → SPEC.md → attack; you approve (§2a)│
 │ 6. Plan mode (Shift+Tab): Claude plans; you approve.   │
 │ 7. Build in small steps; after each: run the Verify.   │
 │ 8. You review first, then the reviewer agent (§2c).    │
 │ 9. Fix findings; Verify; explain it in 5 sentences;    │
 │    write the lessons lines (§2b); draft the commit msg.│
 └───────────────────────────┬───────────────────────────┘
                             ▼
 ┌─ Your terminal ───────────────────────────────────────┐
 │10. git status · git diff · git add -p · git commit     │
 │11. git push -u origin <branch> · gh pr create --fill   │
 │12. Read Files changed + Checks; fix as new commits.    │
 │13. gh pr merge --squash · git switch main · git pull   │
 └───────────────────────────┬───────────────────────────┘
                             ▼
 ┌─ Project (5 minutes) ─────────────────────────────────┐
 │14. "Slice N merged. Update milestone status, Where we │
 │    stopped, decisions if any; list changed files."     │
 │15. Re-upload the changed files to the Project.         │
 └───────────────────────────────────────────────────────┘
```

Steps 1–3 and 14–15 are short. Step 7 is where the time goes. Step 8 is the accuracy guard; never skip it on backend logic. The reviewer also checks the docs checklist (interfaces, openapi, decisions, milestone status); there is no docs-reminder hook (ADR-013).

**The check command** (the same in CI, ADR-013 E3): `uv run ruff check` → `uv run ruff format --check` → `uv run python -m pyright` → `uv run python -m coverage run -m pytest` → `uv run python -m coverage report` (the `python -m` form because Smart App Control blocks the `.exe` launchers on this laptop, W-4; it works the same on Linux). Since slice 3 the last step is red when a line or branch of `app/domain/` was never run by a test. Pyright is the type checker; VS Code's Pylance uses the same engine, so the editor and the check show the same errors. From slice 2, Postgres must be running first: `docker compose up -d postgres` in `backend/`.

### 2a. Planning a slice (from 19 Dec 2026; on trial in slices 1–3)

1. **Grill.** `grilling` reads `docs/edge-cases.md` first, then shows the slice in plain words (a small picture, each new term explained once), then asks one question per message, each with a recommended answer. Matthew is asked what he wants to see and why; Claude settles purely technical details itself and lists them. "Yes" without understanding is not a decision: show it live, or ask one concrete question.
2. **Example Mapping pass.** The grilling ends with three lists: the **rules** of the slice, at least one **example** per rule (WHEN … THEN …, with one where something goes wrong), and the open **questions**. An example without a clear THEN is a question for Matthew; Claude does not fill it in.
3. **Write SPEC.md** in `docs/specs/mN-NN-name/SPEC.md` (the same name as the branch). It starts with half a page in plain words. Then it contains: goal, check command, WHEN/THEN examples, **pattern files** (the files later slices will copy), **standard libraries used** (so nothing is written by hand that a library already does), files touched, out of scope, risk level, learn note.
4. **Spec attack.** The built-in Plan agent reads SPEC.md with fresh eyes and answers four questions: What is ambiguous? Which edge cases are missing? What goes wrong if an agent builds this literally? Which acceptance criteria are missing?
5. **Matthew decides each finding:** into SPEC.md, later (an open item), or no. Then he approves SPEC.md. Nothing is built before that.

### 2b. Lessons lines and "twice = a check" (on trial in slices 1–3)

Both lists live in [`lessons.md`](lessons.md).

- **Three lessons lines per slice** (ADR-013 A.2), written before the commit. Every surprise during the build gets a label: **spec gap** (SPEC.md changes, test first), **mistake** (SPEC.md was right, the code was not) or **preference** (a matter of taste; changes neither). A case worth asking about again also goes into `docs/edge-cases.md`.
- **Twice = a check.** The same mistake seen twice gets the strongest cheap check: first a ruff setting; if that cannot catch it, a test; a line in `.claude/rules/backend.md` only if nothing else fits. Log the date, the mistake and the check added.
- **Every bug fix says "cause → where fixed"**, in the commit message and to the reviewer.
- **One way to do one thing.** A better pattern replaces the old one everywhere in the same slice; two patterns side by side are not allowed.

### 2c. How I review a slice (on trial in slices 1–3)

In this order. If a step fails, stop there: the steps below it are not worth reading yet.

1. **The examples.** Read the WHEN/THEN list in SPEC.md again. Is it still what I want?
2. **The tests, before the code.** Does every example have a test? Pick one and ask: would a wrong implementation still pass it? Break the code on purpose, see the test go red, undo it.
3. **The behaviour.** Run it myself. Try the normal case and one bad input.
4. **The shape of the diff.** Files that SPEC.md does not name, new packages, suppressions (`noqa`, `type: ignore`), an `except` that catches everything, removed or weakened tests.
5. **The code, with questions.** Not line by line: ask "why this way?", "what happens if this fails?", "where else is this rule?". What I cannot explain in five sentences is not finished.

**Predict, then compare.** After step 5 and *before* reading the reviewer's report, write down three findings I expect. Then run the `reviewer` agent, compare, and log what it saw that I missed and what I saw that it missed. The gap shows what to practise next. Fewer than three is fine: then write "I don't know what to look for in …", which is worth logging too.

**How much of it, and when.** All five steps for slices 1–3. After that, a low-risk slice needs only steps 1, 3 and 4. The first review (slice 1) is guided step by step. After slice 3, one practice round: a bug is planted on a throwaway branch and I look for it.

## 3. How to call things in Claude Code

| Thing | How | Notes |
|---|---|---|
| A skill | From slice 1: `/grilling`, `/tdd`, `/codebase-design`, `/diagnosing-bugs`. Later: `/code-review` (slice 3), the others when their slice starts (ADR-013 E2). Our own `/adr`, `/slice` once written. Or just describe the task; Claude loads a matching skill by its description | Type `/` to see the list. Project skills live in `.claude/skills/`. Every installed skill costs its description in every session, so a skill is installed when its slice starts, not before. |
| A subagent | "Use the **reviewer** agent to review this branch against SPEC.md and CLAUDE.md." / "Use **Explore** to find where bay state is recomputed." | Defined in `.claude/agents/` (`reviewer` on Opus, `Explore` on Haiku). Both report back; neither edits. `general-purpose` is denied (ADR-013). |
| A hook | nothing — hooks fire by themselves (Git guard before Bash; after each edit: format, then the test guard) | If a Git command is blocked, that is correct: run it yourself. If the test guard stops Claude, read which test line changed and decide yourself. |
| Plugins and MCP tools | None in milestone 1. A new one only after the rules in ADR-013 E1: a real, repeated need that no CLI or script covers; the trifecta check (private data, untrusted content, a way out: cut one); read the plugin's hooks, MCP servers and agents first | Claude must ask before `claude mcp`, `claude plugin` or editing `.mcp.json`. After any install: `/context`. The claude.ai connectors (Gmail and others) are off in Claude Code. |
| Plan mode | `Shift+Tab` until *plan* shows; Claude proposes steps without editing; approve or change; `Shift+Tab` back | Cheapest way to catch a wrong direction early. |
| Context hygiene | `/clear` at the start of every slice; `/compact` if a slice runs long; `/context` to see what is loaded | Every message carries the whole context; a clean context is both cheaper and more accurate. |
| Model | `/model` | see §4 |
| Usage | `/usage` (or the status line) | 5-hour window and weekly cap; shared with the Project chat. |
| Permissions | the prompt asks before an unlisted command; `settings.json` pre-approves exact safe ones (`uv run python -m pytest`, `uv run ruff`, `uv run python -m pyright`, `docker compose up/ps/logs`, read-only Git) | Never answer "always allow" to a Git write command. |
| Health | `/doctor` | checks Git Bash, hooks, settings. |

## 4. Which model, where (accuracy first, tokens second)

Model names change; the principle does not: **the strongest model for anything that is hard to undo or hard to check; the cheaper model for anything the tests will catch.**

| Work | Model | Why |
|---|---|---|
| Decision cards, ADRs, architecture reasoning, retros (Project) | strongest available (Opus-class) | wrong decisions are the expensive kind; these sessions are short |
| State machine, auth/RBAC, reservation rules, anything in `domain/` | strongest | logic errors here are the ones tests may not catch |
| `reviewer` subagent | strongest | a weaker reviewer than the author is pointless |
| Skeletons, CI YAML, migrations, Dockerfiles, formatting, docs edits, the simulator | mid-tier (Sonnet-class) | mechanical; CI and tests catch mistakes; ~5× cheaper per token |
| `Explore` subagent, "where is X" questions | cheapest (Haiku-class) | reading and summarising only |
| Firmware (M3) | strongest for the state/buffer logic; mid-tier for boilerplate | same rule |

Set the default per slice with `/model` after `/clear`; set subagent models in their definition files (done in `.claude/agents/`). Keep `CLAUDE_CODE_SUBAGENT_EFFORT` at default.

**Model plan for the first slices (ADR-013, logged as hints, not proof):** slice 1 Sonnet, slice 2 `opusplan` (Opus in plan mode, Sonnet when building), slice 3 trial Opus in both runs. After each slice write down: model, `/usage` share, repair work. Different slices are different tasks, so only the slice 3 trial is a fair comparison.

**Model choice is not review level.** A cheaper model may write a migration; it is still reviewed as high risk (`research/06` part 1). `/advisor opus` is a later experiment, in a slice where nothing else new is tried.

## 5. Multi-agent policy (ADR-013, 11 Dec 2026)

**Roles are stages in a row, not a crowd:** plan (you + main session in plan mode) → build (one builder) → check (programs) → review (fresh `reviewer`) → you. Helpers may think; **one agent writes**. Background: `research/08-multi-agent-roles.md`.

- **Jobs a program can do are programs:** tests (check command, CI), formatting and the test guard (hooks), Git rules (guard, deny rules). You type Git.
- **Agents that exist:** `reviewer` (Opus, read-only, same folder, a finding needs proof, max 3 rounds, no memory), `Explore` (Haiku, read-only), built-in Plan. `general-purpose` is denied.
- **Switched off in `settings.json`:** forks (a fork can edit in the background), helpers starting helpers, agent view and background sessions (they commit and push by themselves), agent teams.
- **Who starts agents:** you, or Claude for the read-only helpers. No agent starts a builder.
- **Experiments, each with a limit written first** (`research/07`): E1 one reviewer (slices 1–2), E2 two reviewers, counting real findings against noise (slice 3), E3 two builders in separate worktrees for the simulator and the MQTT receiver (slice 4; agent view on again for it), E4 a small agent team (after milestone 1). Keep a practice only if it found more or saved time **without** more repair work.
- **Rule:** one branch, one builder. If a slice feels big enough to want two builders, it is two slices (outside E3).

## 5a. Loops (ADR-013)

- Claude already loops inside a normal turn (build, test, read the error, fix). Slices 1–5 use normal turns.
- **`/goal` from slice 6**, for example: `/goal every booking error code has a test, "uv run python -m pytest" exits 0 and the output is shown, no existing test was changed, or stop after 10 turns`. The turn limit is soft (a small model judges it from the chat); the hard brakes are the settings, the guards, CI and Esc.
- **Claude stops and asks** at the third repeat of the same failure, before changing an existing test, when `interfaces.md` and SPEC.md disagree, and at any ask or deny rule (also in CLAUDE.md).
- No "% used" stop rule. Before a big run, write a budget (for example "at most 25% of one window") and check `/usage` before and after.
- Automatic continue at the usage limit is off, so a forgotten loop cannot eat the next window.
- `/loop` is for polling ("is CI green yet?"), not for build-and-fix. A Stop quality gate is for level 2.

## 6. Token habits that also improve accuracy

1. `/clear` between slices — stale context causes wrong assumptions.
2. Plan mode before any slice touching more than three files.
3. Point Claude at the file, not the topic: "read `docs/interfaces.md` §A.3" beats "remember the MQTT payloads".
4. Paste error output, not descriptions of it.
5. Keep CLAUDE.md under 80 lines; check `/context` after installs.
6. Run Verify yourself when it is one command — reading the output is learning, and cheaper than asking.
7. In the Project: one topic per message; end sessions with the update ritual rather than letting them drift.
8. Security: `/security-review` on each branch with login, reservations or check-in (slices 5–7). The full Cloudflare audit only once, before real deployment (11 Dec).

## 7. Weekly rhythm (no promised hours — this is shape, not schedule)

- A **slice** is the unit; one slice per sitting is a good day; two is a very good day.
- Every **milestone end**: retro in the Project (what was over-built, what docs were wrong, which numbers to tune), prune CLAUDE.md, tag the release, record `/context`.
- Every **first session after a break**: "Read Where we stopped" — the docs are the memory, not the chat.

## 8. When something goes wrong

| Situation | Do |
|---|---|
| Claude wants to change wiring, pins, a dependency, the broker, an ADR | it should stop and ask (CLAUDE.md); if it did not, point to the rule and revert the change |
| A hook blocked something you wanted | run it yourself in your terminal; that is the design |
| A test is flaky | fix or delete it the same week (test-plan §6) |
| Usage limit hit mid-slice | commit a WIP on the branch (`git commit -m "wip(backend): …"`), note where you stopped in SPEC.md; squash merge hides the WIP later |
| Claude and a doc disagree | the doc wins until an ADR changes it; say so in the Project |
| Lost track of state | `git status`, `git log --oneline -10`, read SPEC.md, read Where we stopped — in that order |
