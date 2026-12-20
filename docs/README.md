# Smart Parking v2: docs

Index of the documentation. Two groups: **what we build** (this folder) and **how we build it** ([`process/`](process/)).

## What we build

Read in this order when you meet the project for the first time.

| File | What it is |
|---|---|
| [`requirements.md`](requirements.md) | Functional and non-functional requirements in EARS form, each traced to an ADR; default parameters; retention table; open items |
| [`architecture.md`](architecture.md) | C4 diagrams (Mermaid), data flows, bay state diagram, failure modes, local / bench / real deployment and cost |
| [`decisions.md`](decisions.md) | One-line index of all Architecture Decision Records (ADRs) and the positions still provisional |
| [`decisions/`](decisions/) | The full ADRs `001`–`013`: context, options, trade-offs, decision, rejected options, open risks. Accepted ADRs are never edited; a later ADR supersedes them |
| [`interfaces.md`](interfaces.md) | MQTT, REST and WebSocket contracts in plain language; conventions, error codes, change control |
| [`openapi.yaml`](openapi.yaml) | Machine-readable REST contract (OpenAPI 3.1); the Dart client is generated from it; CI diffs FastAPI's output against it |
| [`hardware-spec.md`](hardware-spec.md) | Board, pin map, sensors, matrix power design, alternative indicators, BOM, bench checklist |
| [`test-plan.md`](test-plan.md) | Test levels, traceability to requirements, simulator and fixtures, CI pipeline, manual field sessions |
| [`milestone-1.md`](milestone-1.md) | Milestone 1 (one bay end to end with no hardware): definition of done, 11 slices, the Git loop, roadmap M2–M6 |
| [`specs/`](specs/) | One folder per slice with its approved `SPEC.md`: goal, check command, examples, files, out of scope |
| [`edge-cases.md`](edge-cases.md) | What went wrong in v1 and what to check next time; read by the `grilling` skill before each slice |
| [`glossary.md`](glossary.md) | Plain-language definitions of every technical term, with the smart-parking example |
| [`references.md`](references.md) | The external standards and guides the design is measured against, and what each informs |

## How we build: [`process/`](process/)

| File | What it is |
|---|---|
| [`process/workflow.md`](process/workflow.md) | The working manual: where to do what, the slice loop, calling skills, hooks and subagents, model and multi-agent policy, token habits |
| [`process/lessons.md`](process/lessons.md) | Log: lessons lines per slice, checks added after a repeated mistake, review comparison |
| [`process/claude-code-setup.md`](process/claude-code-setup.md) | Measured survey of skill and plugin repos with verdicts; the settings, hooks, subagents and install plan for Claude Code (ADR-013 wins where they differ) |
| [`process/tooling-setup.md`](process/tooling-setup.md) | Windows checklist with a prove-it command per step, settings, traps |
| [`process/git-plan.md`](process/git-plan.md) | Branch model, commits, pull requests, public-repository rules, licence, GitHub settings, releases, repository layout |
| [`process/survey-agentic-repo-conventions-2026-11-15.md`](process/survey-agentic-repo-conventions-2026-11-15.md) | What popular repos, official docs and studies say about CLAUDE.md, folder layout, rules, skills and hooks |
| [`process/research/`](process/research/README.md) | Research of 11 Dec 2026 behind ADR-013: which tools and skills, why, and our way of working. Start with its README |

## Files outside `docs/`

- `CLAUDE.md` (repo root): the working rules Claude Code reads in every session.
- `.claude/`: Claude Code settings, hooks, rules and agents.
- `private/`: working notes (handover, discovery notes, review, backups). **Git ignores this folder; it is never pushed.** Some documents here still name a file in `private/`; that file is a working note and is not in the repository.

## Licence

The documents and drawings in this folder are CC-BY-4.0 (see [`LICENSE`](LICENSE)). The code in the rest of the repository is MIT (see [`../LICENSE`](../LICENSE)). Decided in [ADR-010](decisions/010-repository-and-licence.md).

## Where files moved (18 Dec 2026)

The accepted ADRs are never edited, so they still use the names from before the move. Use this table to find the file.

| Name in older documents | Now |
|---|---|
| `workflow.md`, `claude-code-setup.md`, `tooling-setup.md`, `git-plan.md`, `survey-agentic-repo-conventions-2026-11-15.md` | `docs/process/` (same file names) |
| `research/` | `docs/process/research/` |
| `claude-files/`, `docs/claude-files/` | `.claude/` (settings, `hooks/`, `agents/`, `rules/`) |
| `docs/CLAUDE.md` (draft) | `CLAUDE.md` at the repo root |
| `discovery-notes-2026-11-14.md`, `handover-2026-12-11.md`, `claude-project.md`, `review-2026-12-11-november-docs.md`, `v1-firebase-rules-backup-2026-12-10.txt` | `private/` (not in Git) |
| `handover-2026-11-15.md`, `handover-claude-code-setup.md` | `private/old/` (not in Git) |
