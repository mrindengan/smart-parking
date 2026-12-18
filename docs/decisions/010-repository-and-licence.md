# ADR-010 — Repository strategy, visibility and licence

**Status:** ACCEPTED — 15 Nov 2026
**Date:** 15 Nov 2026
**Deciders:** Matthew (decision), Claude (options and recommendation; licence was Matthew's delegation, confirmed)
**Related:** ADR-003 (portfolio and "possibly sellable" goals), ADR-005 (Firebase keys in v1 history), ADR-009 (Git roles, commit style)

## Context

The v1 repository `mrindengan/smart-parking` is public, has Firebase config files committed, stray files, a README that calls the project private and unlicensed, and six of seven commits titled `commit`. v2 is a monorepo. Matthew wants the repository to work as a portfolio an interviewer, HR or a company user can open, while keeping the option that the product is sold one day.

## Decisions

1. **Same repository, continued.** `main` continues into v2; v1 is frozen at tag `v1.0-capstone` and branch `v1`. No history rewrite.
2. **Public from the start.** Reasons: portfolio value, unlimited GitHub Actions minutes and free secret scanning / push protection on public repos, and the discipline of never committing a secret from day one.
3. **Licence: MIT for code; CC-BY-4.0 for docs, diagrams and hardware drawings.** Reasons: most recognised and least demanding for a reader; "sellable" is served by selling the installed system (hardware, install, hosting, support), not by restricting code; as sole author Matthew can place any *future* version under a stricter licence (AGPL-3.0 or a source-available licence) — only already-published versions stay MIT.
4. **Firebase exposure handled in Firebase, not in Git:** delete or lock the v1 Firebase project; `git filter-repo` purge is optional and off by default.
5. **Trunk-based branching, squash merges, protected `main`, Conventional Commits with folder scope, PR template, Co-Authored-By trailer on Claude-written commits** — detailed in `git-plan.md`.

## Rejected options

- **New `smart-parking-v2` repository** — loses the capstone-to-product story; two repos to explain.
- **Private until M1** — hides the early, honest commits that are the learning evidence; loses free CI minutes and push protection.
- **AGPL-3.0 now** — the protective choice; kept as the documented alternative if a competitor hosting the code without contributing back becomes a real concern. Not needed for a portfolio, and relicensing later is possible.
- **Apache-2.0** — patent clause irrelevant here; NOTICE-file ceremony.
- **Rewriting history to purge Firebase files** — the keys are already public; rewriting does not un-leak them and breaks every clone.

## Open risks

1. A public repo with a bench lot photo or fixture data could leak a real plate — rule in `git-plan.md` §7; fake plates only.
2. MIT allows anyone to use the code commercially; accepted knowingly.
3. Branch protection with admin bypass off means Matthew cannot "quickly fix main" either — intended.
