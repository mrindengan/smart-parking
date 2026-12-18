# ADR-009 — Working rules for AI-assisted building (CLAUDE.md)

**Status:** ACCEPTED — 15 Nov 2026
**Date:** 15 Nov 2026
**Deciders:** Matthew (decision), Claude (options and recommendation)
**Related:** ADR-003 (scope, definition of done), ADR-004/006/007 (stacks named in the commands block)

## Context

Claude Code reads a `CLAUDE.md` at the repo root in every session. The official docs target under 200 lines and say it is context, not enforcement; the 2026 ETH Zurich study and follow-ups found long or generated instruction files cost ~20% more and can lower task success. See `docs/survey-agentic-repo-conventions-2026-11-15.md`. Matthew has no Git experience beyond commit-to-main and wants to learn it by hand.

## Decisions

1. **Layout:** monorepo with `backend/`, `app/` (one Flutter project), `firmware/`, `docs/`, `.github/`.
2. **Backend tooling:** `uv` + `ruff` + `pytest`.
3. **CLAUDE.md shape:** one hand-written root file, target ≤ 80 lines; nested `CLAUDE.md` per sub-project created only when that folder exists; no architecture section (pointer to `docs/`); working-style section adapted from the four Karpathy headings. Not generated with `/init`; no community framework installed.
4. **Git roles:** Matthew runs every `git add/commit/push` and opens every PR; Claude drafts messages and gives step-by-step commands with expected output.
5. **Git minimum fixed now:** Conventional Commits with scope = folder; one branch per vertical slice; PRs into `main`; no direct commits to `main`. Rest of the Git plan in agenda item 9.
6. **Protected paths** are written once as `permissions.deny` in `.claude/settings.json` (agenda item 8); CLAUDE.md only points to it. Initial list: `docs/decisions/**` once accepted, applied migrations, `firmware/platformio.ini`, the pin map, `**/.env*` and credential files, the `v1` branch.
7. **Dependencies:** ask before adding or upgrading any package, including dev-only tools, for milestone 1. Revisit (allow dev-only with report) when it becomes a drag.
8. **Language:** English for code, comments, commits, docs and v2.0 UI strings.

## Rejected options

- Root file of 120+ lines with an architecture summary — evidence says it costs more than it helps.
- Generating CLAUDE.md with `/init` — produces the codebase overview the studies found harmful.
- Installing everything-claude-code or similar frameworks — 1,400+ lines of rules and 27 hooks for a codebase that does not exist yet.
- Claude committing and pushing — would remove the Git practice Matthew wants.
- Dev-only packages added without asking — rejected for milestone 1 only, for learning value.
- Protected paths duplicated as prose in CLAUDE.md — two copies drift.

## Open risks

- CLAUDE.md is advisory until the hook and deny rules exist (item 8).
- Rules written before any code exists will need pruning at the end of milestone 1.
- Tool versions move monthly; commands are stable, versions are pinned in lockfiles at tooling setup (item 11).
