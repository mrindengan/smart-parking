# Survey — how people structure repos for agentic coding (Nov 2026)

**Date:** 15 Nov 2026
**Why:** Matthew asked for a reference check before answering the CLAUDE.md question batch: what do the popular repos, official docs, studies, courses and videos actually recommend for CLAUDE.md, folder layout, rules, skills and hooks?
**Method:** Shallow-cloned four repos into a scratch folder and read their files directly (andrej-karpathy-skills, everything-claude-code, awesome-claude-code, openai/agents.md, plus obra/superpowers and alexex1993/mcu-skills); read the official Claude Code memory and large-codebase docs; web search for the ETH Zurich study, HN/blog discussion, courses and videos. Scratch clones deleted afterwards.
**Status:** Input to agenda item 1. Nothing here is a decision.

---

## 1. The official position (Claude Code docs, read 15 Nov 2026)

- CLAUDE.md is **context, not enforcement**. For anything that must be blocked regardless, use a PreToolUse **hook**.
- **Target under 200 lines per file.** Longer files cost context and reduce adherence. `@imports` organise a long file but do not reduce its cost — imported files load with it.
- Keep CLAUDE.md to facts needed in **every** session: build commands, conventions, layout, "always do X". Multi-step procedures or things that matter for one part of the codebase go to a **skill** or a **path-scoped rule**.
- **Subdirectory CLAUDE.md files load on demand** — only when Claude first reads/edits a file in that subfolder. Root file loads at launch.
- `.claude/rules/*.md` with a `paths:` header load only when matching files are touched. Skills load only when invoked or judged relevant.
- Monorepo guidance (`large-codebases` page): a two-level split — **root** = rules that apply everywhere (coding standards, commit conventions, layout); **per-package CLAUDE.md** = that package's stack. Per-package `.claude/skills/` for procedures. Review CLAUDE.md edits in PRs like documentation. Revisit after major model releases — rules that worked around an old limitation become overhead.
- `/doctor prompt-audit` finds contradictions and bloat (v2.1.283+). `/context` shows which memory files loaded.
- `/init` can bootstrap a file; with `CLAUDE_CODE_NEW_INIT=1` it interviews you and proposes CLAUDE.md, skills and hooks before writing.

## 2. The most-starred reference: andrej-karpathy-skills

- **65 lines.** Four behavioural sections: think before coding (state assumptions, surface trade-offs, ask when unclear); simplicity first (no speculative abstractions, no unrequested configurability); surgical changes (touch only what the task needs, do not "improve" adjacent code, remove only orphans you created); goal-driven execution (turn tasks into verifiable goals, plan as step → verify-check).
- Not written or endorsed by Karpathy; a community distillation of his public post on LLM coding failure modes. 200k+ stars across mirrors.
- **Relevance:** it is a *behaviour* file, not a *project* file. Its own README says to merge it with project-specific instructions. Its principles overlap heavily with our brief (ask before assuming, small reviewable changes, verification criteria per task). We can adopt the four headings as the "working style" section of our root file and keep each to two or three lines.

## 3. The biggest framework: everything-claude-code (ECC)

- 100k+ stars; a Claude Code *plugin*. Counted in the clone: **71 agents, 620 skill files, 98 commands, 122 rule files (1,458 lines of rules), 27 hooks across 9 event types.** Rules split into `rules/common/` (git workflow, testing, security, coding style…) and per-language folders — including `rules/python/fastapi.md` (58 lines) and `rules/dart/` (coding style, testing, security, patterns; ~800 lines).
- Its own root CLAUDE.md is 88 lines: overview, running tests, architecture, key commands, development notes, contributing.
- Agents include `fastapi-reviewer`, `flutter-reviewer`, `dart-build-resolver`, `database-reviewer`.
- **Relevance:** a catalogue to *borrow from*, not to install. Installing it whole would load more instruction text than our entire codebase will have for months — exactly the context bloat the docs warn about. Candidates to read when writing our own skills (agenda item 8): `rules/python/fastapi.md`, `rules/common/git-workflow.md` (Conventional Commits, PR workflow), the `fastapi-reviewer` and `flutter-reviewer` agent definitions. Several commentators note ECC divides opinion for exactly this reason (kitchen-sink size).

## 4. The open standard: AGENTS.md

- Markdown file at repo root (and optionally per subfolder); no schema; sections typically: dev environment tips, testing instructions, PR instructions. Started by OpenAI, now under Linux Foundation governance, adopted by 60k+ repos and 25+ tools. Nested files: the agent reads the closest one.
- Claude Code reads CLAUDE.md; since v2.1.277 it can also read AGENTS.md when no CLAUDE.md exists. Common pattern: AGENTS.md as the tool-neutral source, CLAUDE.md as a one-line `@AGENTS.md` import plus Claude-specific extras. **Windows note from the docs:** use the import, not a symlink (symlinks need admin rights and Git checks them out as text).
- **Relevance:** low priority for a one-person repo using one tool. Worth one line in the Git plan: if we ever want Codex/Cursor compatibility, rename to AGENTS.md and import it — content stays the same.

## 5. The evidence: context files are not free

- ETH Zurich 2026, *Evaluating AGENTS.md: Are repository-level context files helpful for coding agents?* — across four models and two benchmarks: **LLM-generated context files reduced task success by roughly 0.5–3 points and raised inference cost by ~20%**; **human-written files improved success by ~4 points but also cost ~19% more** (more agent steps). The benefit was largest in repos with poor documentation.
- A separate empirical study of 2,300+ agent READMEs found "never commit secrets" the most common constraint; a June 2026 "configuration smells" study found 91% of popular files carry at least one smell — most often duplicating linter rules the agent can read from config, and restating things visible in the codebase.
- Addy Osmani's reading: auto-generated overviews (what `/init` produces) are the problem; a hierarchy of small, scoped files is the fix. Another study found a focused human-written file cut median runtime ~29% and output tokens ~17%.
- Thoughtworks Radar names **"agent instruction bloat"** as a technique to avoid; hand-written beats LLM-generated.
- HumanLayer's essay (widely cited): frontier models follow roughly 150–200 instructions reliably, Claude Code's own system prompt already uses ~50, so the CLAUDE.md budget is small; their root file stays under 60 lines; use **progressive disclosure** — point to task files instead of embedding them. The test for every line: *would Claude get this wrong without it?*
- Boris Cherny (creator of Claude Code): the team's shared CLAUDE.md is about 2.5k tokens; rule is "when Claude does something wrong, add it to CLAUDE.md"; his personal file is two lines; "if you do it more than once a day, make it a skill".
- **Relevance:** the strongest argument for the plan already on the table — root file under ~80 lines, written by hand, only non-derivable facts, no architecture essay (that lives in `docs/architecture.md`, read when needed). It also argues *against* generating CLAUDE.md with `/init` and against copying ECC rules wholesale.

## 6. Spec-driven development tooling

- **GitHub Spec Kit** (100k+ stars): `.specify/memory/constitution.md` (project principles — the agent must respect them) + `specs/NNN-feature/{spec,plan,tasks}.md` per feature, driven by slash commands (specify → clarify → plan → tasks → analyze → implement).
- **obra/superpowers**: skills for brainstorming, writing-plans (saved to `docs/superpowers/plans/`), executing-plans, TDD, systematic debugging, verification-before-completion, code review. Its AGENTS.md is a 121-line contributor guide aimed at agents.
- **Relevance:** our ADRs + requirements doc already play the "constitution" role, and our planned per-slice `SPEC.md` matches Spec Kit's per-feature folder. Adopting Spec Kit itself adds a toolchain to learn; borrowing its folder shape (`specs/NNN-slice/`) costs nothing. Decide at agenda item 7.

## 7. Firmware-specific material

- **alexex1993/mcu-skills**: one skill per board (ESP32-S3 variants included) with pinout tables, strapping pins, PSRAM pin conflicts, `platformio.ini` recipes and a symptom → cause table. No generic ESP32-S3-DevKitC skill in the set; the closest are S3 camera/LCD boards. Useful as a *template* for our own `firmware` skill once the board variant is known.
- Public ESP32 + PlatformIO projects with a CLAUDE.md (OpenMQTTGateway, MoonLight) keep it to: build commands per environment (`pio run -e …`), where environments are defined, pin/layer ownership, and what not to touch. Same shape as the docs recommend.
- Monorepo examples with firmware + backend + web (various) converge on `firmware/`, `backend/` (or `server/`), `web/`/`app/`, `docs/`, `docker-compose.yml` at root, and commit prefixes by component (`[esp32] …`, `[backend] …`).

## 8. Courses and video (for Matthew's own learning, not for the repo)

- **Anthropic Academy** (anthropic.skilljar.com, free, certificates): *Claude Code 101* and *Claude Code in Action*. Launched March 2026; 20+ courses now.
- **DeepLearning.AI — Claude Code: A Highly Agentic Coding Assistant** (free short course, ~2 h).
- **Frontend Masters — Claude Code** (Lydia Hallie, Anthropic, free, ~2 h) — covers CLAUDE.md, plan mode, permissions.
- Video: Anthropic's own "Claude Code best practices" talk (Cal Rueb, Code w/ Claude) and the CLAUDE.md primer on Anthropic's channel are the ones that match the docs; most third-party tutorials are flagged by reviewers as toy-repo demos that skip CLAUDE.md and permissions.
- Boris Cherny's tip threads (Jan–Feb 2026) and the Every/YC podcast interviews are the best primary sources on how the Claude Code team itself works.

## 9. What this changes in the CLAUDE.md proposal

| Earlier proposal | After the survey |
|---|---|
| Root file ~80–120 lines | **Target ≤ 80 lines**, hard ceiling 120. Hand-written. |
| Nested CLAUDE.md per sub-project when each is born | Confirmed by the official monorepo guide; keep. Add per-package `.claude/skills/` later (item 8). |
| "Working style" section of my own wording | Use the four Karpathy headings (think first, simplicity, surgical, goal-driven) in 2–3 lines each — well-tested wording, recognisable to reviewers. |
| Architecture summary in CLAUDE.md | **Drop it.** Point to `docs/architecture.md`; studies show architecture sections add cost without changing behaviour. |
| Off-limits list in CLAUDE.md | Keep as a short list, but the enforcement is a hook (item 8) and `permissions.deny` in `.claude/settings.json` — both are configuration, not prose. |
| Generate with `/init` | **No.** Write by hand; evidence says generated overviews hurt. |
| Install ECC / a framework | **No.** Borrow two or three files as reading material for our own skills. |
| AGENTS.md | Not now; one line in the Git plan as a future option. |

## 10. Weak points in the sources themselves

- Star counts measure popularity, not quality; several of the most-starred repos are catalogues whose own authors warn against installing everything.
- The ETH study measured single-task success on benchmark repos, not long multi-session projects like ours; its cost finding is robust, its success finding is small either way.
- Most "best practice" blog posts restate the official docs with less precision; where they conflict with the docs, trust the docs (several reviewers say the same).
- Everything here moves monthly. Re-check the docs pages at tooling setup (agenda item 11).

## Sources

- Claude Code docs — memory: https://code.claude.com/docs/en/memory.md ; large codebases: https://code.claude.com/docs/en/large-codebases.md ; best practices: https://code.claude.com/docs/en/best-practices
- andrej-karpathy-skills: https://github.com/forrestchang/andrej-karpathy-skills (mirror: multica-ai)
- everything-claude-code: https://github.com/affaan-m/everything-claude-code
- awesome-claude-code: https://github.com/hesreallyhim/awesome-claude-code
- AGENTS.md: https://github.com/openai/agents.md ; https://codex.danielvaughan.com/2026/04/07/agents-md-open-standard-cross-tool-portability/
- ETH Zurich study coverage: https://heise.de/-11245317 ; https://addyosmani.com/blog/agents-md/ ; https://academy.dair.ai/blog/agents-md-evaluation
- Thoughtworks Radar, agent instruction bloat: https://www.thoughtworks.com/es/radar/techniques/agent-instruction-bloat
- HumanLayer essay (via summaries): https://www.humanlayer.dev/blog/writing-a-good-claude-md
- Boris Cherny / Claude Code team: https://www.infoq.com/news/2026/01/claude-code-creator-workflow ; https://every.to/podcast/how-to-use-claude-code-like-the-people-who-built-it
- Spec Kit structure: https://learn.microsoft.com/en-us/training/modules/spec-driven-development-github-spec-kit-enterprise-developers/3-examine-github-spec-kit
- superpowers: https://github.com/obra/superpowers ; mcu-skills: https://github.com/alexex1993/mcu-skills
- Courses: https://anthropic.skilljar.com/ ; https://www.deeplearning.ai/courses/claude-code-a-highly-agentic-coding-assistant ; https://frontendmasters.com/courses/claude-code/
