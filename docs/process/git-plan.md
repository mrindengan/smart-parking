# Git and GitHub plan

**Version:** 0.1 draft — 15 Nov 2026 · **Updated 17 Dec 2026:** §6 steps 1–4 done (handover step 3); §10 set where it can be set now; §13 G-5 to G-7 new · **18 Dec 2026:** docs moved into the repo (repo step 4); §7 and §9 updated
**Status:** In use; changes arrive by pull request (until 22 Dec 2026 this line said "For Matthew's review"). Agenda item 9. Decided today (ADR-010): public repository from the start; MIT (code) + CC-BY-4.0 (docs, hardware drawings). Follows ADR-009 (Matthew runs Git; Conventional Commits; branch per slice; PRs into `main`).
**Audience:** two readers — Matthew learning Git, and the interviewer or customer who opens the repo cold. Every rule below serves one of them.

---

## 1. Terms (also in glossary.md)

- **Trunk-based development** — one long-lived branch (`main`), short-lived branches for each change, merged within days. The opposite of keeping `develop`, `release` and `hotfix` branches alive (Git Flow), which is more than a one-person repo needs.
- **Branch protection** — GitHub settings that refuse direct pushes to `main` and require a PR with green CI first. Makes the rule mechanical.
- **Squash merge** — all commits of a branch become one commit on `main` when the PR merges. `main` reads as one line per slice; the branch keeps its messy history until it is deleted.
- **Tag / release** — a named, immovable pointer to one commit (`v1.0-capstone`); a GitHub Release is a tag with notes and attachments.
- **SemVer** — version numbers `MAJOR.MINOR.PATCH`: breaking change / new feature / fix.
- **Push protection** — GitHub scans every push for secret-shaped strings (API keys, tokens) and rejects the push. Free on public repositories.
- **Dependabot** — GitHub's bot that opens PRs when a dependency has a security fix or a new version.
- **`git filter-repo`** — a tool that rewrites history to remove a file from every past commit. Powerful and destructive; everyone who cloned must re-clone.

## 2. One repository, two eras

**Decision (ADR-010):** keep the existing `github.com/mrindengan/smart-parking` repository and continue it as v2. The history then tells the true story — capstone to product — which is the portfolio point. v1 stays reachable forever at a tag and a branch.

| Pointer | What | Why |
|---|---|---|
| tag `v1.0-capstone` | the last v1 commit, `0dd5ca2` (25 Feb 2026; it only added the README, the app code is from Jan–Feb 2025, see G-5) | immovable reference for the CV: "this is what was submitted" |
| branch `v1` | same commit | lets v1 receive a fix (e.g. the README) without touching `main` |
| `main` | continues; next commit starts the v2 monorepo | one linear story; no history rewrite |

Rejected: a new `smart-parking-v2` repo (loses the story; two repos to explain) and rewriting history with `filter-repo` to purge `firebase_options.dart` (see §6 — the keys are already public; the fix is in Firebase, not in Git).

The local folder may stay named `smart-parking-v2`; the folder name is not the repository name.

## 3. Branch model

```
main ──●──●──●──●──●──●──●──●──●──●──   (protected; squash merges only; always green)
         \     /     \        /
          ●──●        ●──●──●
   feat/m1-03-state-machine   fix/m1-04-mqtt-reconnect
```

- `main` is the only long-lived branch. **Protected**: no direct push (even by Matthew), PR required, CI required, linear history, delete branch after merge.
- Branch name = `type/mN-NN-short-name`: `feat/m1-04-mqtt-ingest`, `fix/m1-06-grace-timer-tz`, `docs/m1-adr-011`, `chore/m1-ci-cache`. The milestone/slice prefix lets `git branch` read like the plan.
- One branch = one slice (or one bug, one doc change). If a slice grows two topics, it becomes two branches.
- Branches live days, not weeks. Rebase onto `main` only if `main` moved and the PR conflicts: `git fetch && git rebase origin/main` — Claude explains the conflict, Matthew resolves it.
- No `develop`, no release branches, no git-flow. Over-engineering for one person and a 20-bay lot.

## 4. Commits

Format (ADR-009): Conventional Commits, scope = top-level folder.

```
feat(backend): add six-state bay state machine

Pure function next_state(current, event, ctx) with one unit test per
ADR-008 transition row. Effects (publish, notify) are returned, not
performed, so the tests need no broker or database.

Slice: M1-03
Refs: ADR-008
```

Rules:
- Types: `feat` `fix` `docs` `test` `refactor` `chore` `ci` `build`. Scopes: `backend` `app` `firmware` `docs` `ci` or none for repo-wide.
- Subject ≤ 72 characters, imperative ("add", not "added"), no trailing period.
- Body says **why**, not what (the diff says what). Footer: `Slice:` for milestone traceability, `Refs:` ADRs/requirements, `Closes #N` once GitHub issues exist (M2).
- Claude drafts; Matthew reads the diff (`git diff --staged`) before pasting the message. If the message does not match the diff, the message is wrong.
- Commit AI attribution: **yes, one trailer** — `Co-Authored-By: Claude <noreply@anthropic.com>` on commits where Claude wrote most of the code. Honest, cheap, and increasingly expected by reviewers. Design decisions stay Matthew's and are in `docs/decisions/`.

## 5. Pull requests

- Every change to `main` is a PR, including docs. The PR is the review ritual even with one person: it forces reading the diff once more, with CI results beside it.
- Template (`.github/pull_request_template.md`):

```markdown
## What
One or two sentences.

## Why
Link the slice (milestone-1.md §4 row N) or ADR.

## Verify
The command from the slice's Verify column and its output (paste the last lines).

## Docs touched
- [ ] decisions.md / ADR  - [ ] interfaces.md + openapi.yaml  - [ ] milestone status  - [ ] none needed (say why)

## Checklist
- [ ] Tests added or updated  - [ ] No secrets, no real plates  - [ ] CLAUDE.md still under 80 lines
```

- Review: Matthew reads **Files changed** top to bottom; runs **one** fresh reviewer locally (which one: decided by the trial at slice 3). Fix as new commits on the branch, never force-push over review history.
- Merge: **squash**, title = the Conventional Commit subject, body = the PR's What/Why. Then `git switch main && git pull && git branch -d <branch>`.

## 6. Housekeeping on the existing repository (first Git session, after tooling setup)

Facts from discovery (14 Nov): `firebase_options.dart` **and** `android/app/google-services.json` are committed; two zero-byte stray files at root (`Could`, `coreLibraryDesugaring`); README says private/unlicensed while the repo was public; placeholder clone URL; six of seven commits titled `commit`; `test/widget_test.dart` is the untouched template.

Steps, each one commit on the `v1` branch so the archive is honest and clean:

| # | Action | Command sketch | Learn |
|---|---|---|---|
| 1 | ✅ **Done 17 Dec 2026.** Clone, inspect (clone at `C:\dev\smart-parking`; 7 commits in one line, only `main`, no tags) | `git clone … && cd smart-parking && git log --oneline --graph` | reading history |
| 2 | ✅ **Done 17 Dec 2026.** Tag and branch v1. The tag went up at once; the `v1` push was **refused** by GitHub's email privacy check (GH007: the newest commit's author is a private Gmail address) and went up with step 3's commit instead, whose author is the noreply address (G-7). The tag message says "Feb 2026"; the submission was Jan–Feb 2025 (G-5) | `git tag -a v1.0-capstone -m "Capstone submission, Feb 2026" && git branch v1 && git push origin v1.0-capstone v1` | tags vs branches |
| 3 | ✅ **Done 17 Dec 2026** (`a0ace1b`). On `v1`: delete stray files, add `.gitignore` for Flutter, remove `widget_test.dart` template. The `.gitignore` was already Flutter's standard file; it got a secrets block (`.env*`, `*.key`, `*.jks`, `*.keystore`, `key.properties`); `git ls-files -ci --exclude-standard` showed no tracked file matching it. `google-services.json` stays tracked on `v1` (G-2); v2's own `.gitignore` lists it | `git switch v1 && git rm Could coreLibraryDesugaring …` | `git rm`, `.gitignore` |
| 4 | ✅ **Done 17 Dec 2026** (`0ce9f55`). On `v1`: README — correct licence statement (MIT as of today), correct clone URL, add "archived capstone; v2 on `main`" banner. Also: the full MIT text with `Copyright (c) 2025-2026 Matthew Rindengan` in the README (there is no `LICENSE` file on `v1`), the clone line `git clone -b v1 …` and `cd smart-parking`, "Platform Support: Android only", and the banner names the real dates (code Jan–Feb 2025, last code commit `9164c3c` of 19 Feb 2025; README 25 Feb 2026) and says the Firebase database is locked | edit, `git add -p`, commit `docs: correct licence and clone URL; mark v1 archived` | `add -p`, writing a real message |
| 5 | ✅ **Done 10 Dec 2026** (rules set to deny-all; project kept, not deleted). **Firebase keys**: do not rewrite history. In the Firebase console: delete the v1 project (or restrict the API key to nothing and lock RTDB rules to deny-all). Record the date in ADR-005's risk note. | console, not Git | why rewriting public history does not un-leak a key |
| 6 | Back on `main`: start v2 with one commit that removes the v1 app tree and adds the monorepo skeleton + `docs/` + LICENSE files | `git switch main`, slice 1 of milestone 1 | the "v2 begins" commit |

**Facts corrected on 17 Dec 2026** (from the clone): v1 was built in Jan–Feb 2025 (commits 27 Jan to 19 Feb 2025). The newest commit, `0dd5ca2` of 25 Feb 2026, only added `README.md`, two Copilot prompt files and a re-resolved `pubspec.lock`; `lib/`, `android/` and `pubspec.yaml` did not change. Five commits are titled `commit` (plus `first commit` and the 2026 one), not six.

Optional, decided by Matthew later: `git filter-repo` to purge the key files from history for a cleaner audit trail. Cost: every clone (including GitHub's own caches of forks) must be redone; benefit: cosmetic once the Firebase project is gone. Default: **no**.

## 7. Public repository rules (from day one)

- **Never a secret in a commit.** Three layers: `.gitignore` (`.env*`, `*.key`, `google-services.json`), the Claude Code deny rules (cannot even read `.env`), and GitHub **push protection + secret scanning** (free on public repos) — enabled in Settings → Code security before the first v2 push.
- **No personal data in the repo.** Fixtures use fake plates (`B 0000 TST`), fake emails (`@example.com`). No photos of the real lot where plates are readable. Bench videos: blur or avoid plates.
- **Privacy notice text and retention table live in `docs/`** — a public artefact that shows PDP awareness; fine.
- **The lot owner's details** (if a real building ever hosts the bench) are not in the repo.
- **Private working notes stay out of the repo (agreed 11 Dec 2026).** They live in a folder `private/`, which is in `.gitignore`. Claude Code can still read them on the laptop. Private: `private/discovery-notes-2026-11-14.md`, `private/handover-2026-12-11.md`, `private/claude-project.md`, `private/review-2026-12-11-november-docs.md`, `private/v1-firebase-rules-backup-2026-12-10.txt`, and the archived handovers in `private/old/`. Everything else in `docs/` may be public. **Done in repo step 4 (18 Dec 2026), before the first push:** the files were moved, the links that pointed to them were changed, and `git status` and `git diff --staged --stat` showed that none of them is listed. Public docs that still name a private file point to a working note that is not in the repository.

## 8. Licence (ADR-010)

| Part | Licence | File |
|---|---|---|
| Code (`backend/`, `app/`, `firmware/`, tools, CI) | **MIT** | `LICENSE` at root |
| Docs, diagrams, hardware drawings, BOM (`docs/`) | **CC-BY-4.0** | `docs/LICENSE` + one line in `docs/README.md` |

Reasoning recorded in the ADR: MIT is the most recognised portfolio licence and imposes nothing on a reader; "possibly sellable" is served by selling the installed system (hardware, install, hosting, support), not by restricting code; as sole author Matthew can relicense future versions. **Alternative kept on file:** AGPL-3.0 if a day comes when a competitor hosting the software without contributing back is a real concern. Not Apache-2.0: its patent clause is irrelevant here and it adds a NOTICE file ceremony.

Hardware note: CC-BY covers drawings and text; it does not cover the parts themselves (nothing to license) or firmware (MIT).

## 9. Repository layout and front page

```
smart-parking/
  README.md            # the portfolio page (below)
  LICENSE              # MIT
  CLAUDE.md            # working rules for Claude Code, loaded every session
  .claude/             # settings.json, hooks/, rules/, agents/, skills/   (docs/process/claude-code-setup.md)
  .github/             # workflows/, pull_request_template.md, dependabot.yml, SECURITY.md
  .gitignore  .editorconfig
  backend/ (with tools/)  app/  firmware/
  docs/                # what we build (public). README.md is the index
    requirements.md  architecture.md  interfaces.md  openapi.yaml  hardware-spec.md
    test-plan.md  milestone-1.md  decisions.md  decisions/  glossary.md  references.md
    process/           # how we build (public)
      workflow.md  claude-code-setup.md  tooling-setup.md  git-plan.md
      survey-agentic-repo-conventions-2026-11-15.md  research/
  private/             # git-ignored working notes, never pushed (§7)
    handover-2026-12-11.md  discovery-notes-2026-11-14.md  claude-project.md
    review-2026-12-11-november-docs.md  v1-firebase-rules-backup-2026-12-10.txt
    old/               # archived handovers
```

Layout agreed 18 Dec 2026 (session 3b) and carried out in repo step 4: the top of `docs/` went from 25 items to 13.

README order (what an interviewer sees in the first 30 seconds):
1. One-line what it is + one screenshot/GIF of the live board and a photo of the bench node (no plates).
2. Status badges: CI, licence, latest tag.
3. "How it works" — the C4 container diagram (Mermaid) and three sentences.
4. "Run it in 5 minutes" — `git clone`, `docker compose up`, `cd backend`, `uv run python tools/sim_node.py` — the M1 demo.
5. "Design decisions" — link to `docs/decisions.md` with the ADR titles listed.
6. "Status and roadmap" — milestone table from `milestone-1.md` §7.
7. "History" — v1 capstone (tag link), what changed and why, one paragraph. It contains this sentence (agreed by Matthew, 11 Dec): *"v1 (2025) was my capstone, with code written with ChatGPT. v2 is a redesign where I make and document the decisions."*
8. "Built with" — stack list; one honest line: *"Built with Claude Code as pair-programmer; architecture and decisions are documented in docs/decisions and are mine."*
9. Licence line.

Also at root: `SECURITY.md` (how to report a vulnerability: email, 72-hour acknowledgement — the same number as NFR-PRV-05), minimal `CONTRIBUTING.md` ("personal project; issues and questions welcome; PRs discussed first in an issue").

## 10. GitHub settings to switch on (checklist for the first session)

*Status 17 Dec 2026 (handover step 3), each item proven with `gh repo view --json …` or `gh api …`:*

- [x] ✅ 17 Dec. Repository public (already); description + topics (`iot`, `esp32`, `fastapi`, `flutter`, `mqtt`, `smart-parking`).
- [x] ✅ 17 Dec, except status checks. Classic rule on `main`: pull request required with **0 approvals** (GitHub does not let you approve your own PR), linear history, no force-push, no deletion, "Do not allow bypassing the above settings" on. Also on: squash merging only (merge commits and rebase off), squash message = PR title and description, auto-delete head branches. **Waits:** "require status checks" until slice 1's first CI run. **Proved 19 Dec 2026:** a direct push of an empty commit to `main` was rejected with `GH006: Protected branch update failed … Changes must be made through a pull request` (the local test commit was then removed with a reset), and the first pull request (#1, squash commit `27ebc6f`) merged normally. Original item: Branch protection on `main`: require PR now; switch on "require status checks" after the first CI run of slice 1 exists (GitHub can only require a check it has seen) (backend, docs; firmware/app when they exist), require linear history, no force-push, auto-delete head branches. Admin bypass **off** — the rule applies to Matthew too.
- [x] ✅ 17 Dec, partly. Secret scanning and push protection were already on; Dependabot **alerts** turned on (0 visible right after). **Waits:** Dependabot **security updates** until after slice 1's "v2 begins" commit (G-6), and version updates until a `dependabot.yml` is on `main`. Original item: Code security: secret scanning + push protection on; Dependabot security updates on; Dependabot version updates weekly, grouped, for `pip`, `pub`, `github-actions` (`dependabot.yml`).
- [x] ✅ 17 Dec (already so). Actions enabled; workflow permissions read-only by default.
- [x] ✅ 17 Dec (Discussions was already off; Wiki and Projects turned off). Discussions off; Wiki off (docs live in `docs/`); Projects off until M2 (then `to-tickets` → Issues, optional board).
- [ ] Waits for M2. Issue templates: added at M2 together with `to-tickets`.
- [x] Nothing to set. GitHub Actions minutes: unlimited for public repositories on standard runners — one reason "public" was the right call.

## 11. Tags and releases

- `v1.0-capstone` (step 2 above).
- `v2.0.0-m1` … `v2.0.0-m5` at each milestone's definition of done; `v2.0.0` after the 14-day bench run (ADR-003). Pre-release flag on GitHub until then.
- Release notes = the milestone file's "lessons learned" section, trimmed.

## 12. The Git learning path (what Matthew will have done by M1's end)

clone · branch · `add -p` · commit with a real message · push · open and merge a PR · tag · rebase once · resolve one conflict · read `git log --graph` · revert one commit (`git revert`, on purpose, in slice 9 — reverting a resilience test to see CI go red and back). Each first occurrence gets the "type this, expect this" treatment in Claude Code.

## 13. Open items

| # | Item |
|---|---|
| G-1 | Keep `main` linear via squash (proposed) vs merge commits that preserve slice history. Squash chosen for readability; revisit if the lost detail is ever missed. |
| G-2 | `filter-repo` purge of Firebase files: default no (confirmed 15 Nov). The Firebase database is locked since 10 Dec 2026; the project is kept. |
| G-3 | ✅ Co-Authored-By trailer: confirmed by Matthew on 15 Nov (`decisions.md`). |
| G-4 | Repository rename (`smart-parking` → something product-like) — not now; renames redirect, but the capstone link in the CV should stay valid. |
| G-5 | **New 17 Dec.** The tag `v1.0-capstone` says "Capstone submission, Feb 2026", but v1 was built and submitted in Jan–Feb 2025; the tagged commit (25 Feb 2026) only added the README. The code under the tag is the 2025 code. **Kept as it is:** a pushed public tag is not moved or deleted. The README banner on `v1` gives the right dates and names `9164c3c` (19 Feb 2025) as the last code commit. Not proven: that the submitted version equals `9164c3c` (only Matthew's submission file could show it). |
| G-6 | **New 17 Dec.** Settings that wait: "require status checks" (after slice 1's first CI run); Dependabot **security updates** (after slice 1's "v2 begins" commit, so Dependabot does not open fix PRs for v1 Flutter packages that slice 1 deletes); Dependabot version updates (need `dependabot.yml` on `main`); issue templates and Projects (M2). **22 Dec 2026, after slice 1 merged (#5):** ✅ "require status checks" is set for `backend` (together with "up to date" and linear history); ✅ Dependabot security updates are on. **Still waiting:** version updates (`dependabot.yml`), issue templates and Projects. |
| G-7 | **New 17 Dec.** The v1 commits show the author `MattRindengan <matthew.rindengan@gmail.com>`; public since they were pushed, kept (G-2). GitHub's "Block command line pushes that expose my email" (on, keep it) refuses a push whose newest commit has that address (GH007). So any new branch from an old v1 commit needs a noreply commit on top before its first push. Lesson: one `git push` with several names can half succeed; use `git push --atomic` when a push carries more than one name. |
