# 01 · Long list: everything I looked at

Research date: 10–11 December 2026. Part of the Claude Code setup research. Start with [README.md](README.md).

## How to read the tables

- **Stars** = popularity, not quality. No date means 10 December 2026 (from the daily list in `quemsah/awesome-claude-plugins`). "(Nov)" means the [agenorit article](https://www.agenorit.com.au/insights/top-github-repositories), 11 November 2026. "(article)" means a number I only saw in a blog. "—" means I found no number I trust.
- **Last change** = date of the last commit in the copy I downloaded.
- **Skills** = how many skill files are in the repo. Some repos keep copies or examples, so treat this as a rough size.
- **Always loaded** = my estimate of the tokens Claude reads at the start of **every** session if you install everything (characters ÷ 4). Skills that only run when you type their name are not counted.
- **Verdict** = my opinion for smart-parking, not a general judgement.

I downloaded every repo in these tables. How deep I read depends on the fit: the strong ones I read deeply (see [04-deep-reads.md](04-deep-reads.md)), most others README and main files, and the very large collections and clear mismatches only README and skill list. I did not install or run any of them.

**What the numbers show:** stars and usefulness do not match. The collections with the most skills would load 11,000–172,000 tokens into every session. The Pocock and pstack packs load fewer than 1,000 together.

## A. Complete ways of working (a whole process, start to finish)

| Repo | What it is | Stars | Last change | Licence | Skills | Always loaded | Verdict |
|---|---|---|---|---|---|---|---|
| [cursor/plugins](https://github.com/cursor/plugins) | **pstack** by Lauren Tan (folder `pstack/`). 22 playbooks, 24 principles, 60 skills in the Claude Code build; 59 only run when you call them, so ~68 tokens always loaded | — | 2026-12-10 | MIT (file checked) | 60 | ~68 for pstack | **Borrow / try later** (single skills) |
| [poteto/plugins](https://github.com/poteto/plugins) | Old copy of pstack (v0.9.0, June). This is the link you had open | — | 2026-06-06 | no file at top level | 67 | 1,470 | Skip: use the official one above |
| [mattpocock/skills](https://github.com/mattpocock/skills) | **Matt Pocock**. Small separate skills: grilling, spec, tickets, tdd, code-review, diagnosing-bugs, teach | 338,717 | 2026-12-09 | MIT | 40 | 853 | **Try first** (chosen skills) |
| [obra/superpowers](https://github.com/obra/superpowers) | **Jesse Vincent**. Brainstorm → plan → build with subagents → review → finish the branch | 335,611 | 2026-11-03 | MIT | 15 | ~1,370 (573 + a start text) | Try later |
| [EveryInc/compound-engineering-plugin](https://github.com/EveryInc/compound-engineering-plugin) | **Every (Kieran Klaassen)**. Brainstorm → plan → work → write down what was learned | 26,296 | 2026-12-08 | MIT | 40 | 2,082 | Try later; borrow the "learning notes" idea now |
| [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) | **Addy Osmani**. 26 skills, 10 commands, 5 reviewers, good checklists | 123,840 | 2026-12-02 | MIT | 26 | 2,585 | Borrow parts |
| [garrytan/gstack](https://github.com/garrytan/gstack) | **Garry Tan**. 72 skills with roles (CEO, engineer, QA). Publishes its own tests, also the bad results | 143,184 | 2026-12-10 | MIT | 72 | 2,273 | Borrow ideas; not installed |
| [github/spec-kit](https://github.com/github/spec-kit) | **GitHub**. Rules → specify → plan → tasks → implement | 149,284 (Nov) | 2026-12-10 | MIT | 2 | 147 | Skip: our docs already do this |
| [Fission-AI/OpenSpec](https://github.com/Fission-AI/OpenSpec) | Propose → apply → archive, requirements with WHEN/THEN examples | — | 2026-12-08 | MIT | 15 | 1,039 | Borrow the WHEN/THEN style; backup plan if SPEC.md is not enough |
| [open-gsd/gsd-core](https://github.com/open-gsd/gsd-core) | GSD ("get shit done"). Discuss → plan → execute → verify → ship, many fresh agents | 11,634 (article) | 2026-12-10 | MIT | 73 | 1,322 | Skip: too many tokens on Pro |
| [bmad-code-org/BMAD-METHOD](https://github.com/bmad-code-org/BMAD-METHOD) | Role agents (analyst, PM, architect, developer, tester) | 55,470 (article) | 2026-12-06 | MIT | 31 | 2,673 | Skip: made for teams |
| [t3dotgg/tstack](https://github.com/t3dotgg/tstack) | **Theo Browne**. Pull request routine: merge, stop before merge, watch the PR | 3,422 (10 Nov, article) | 2026-12-05 | MIT | 10 | 169 | Borrow the "stop before merge" idea |
| [humanlayer/humanlayer](https://github.com/humanlayer/humanlayer) | Research → plan → implement skills; now mostly a product | — | 2026-12-06 | Apache-2.0 | 57 | 1,850 | Principles to copy |
| [buildermethods/agent-os](https://github.com/buildermethods/agent-os) | Light standards and spec folders | — | 2026-10-07 | MIT | — | — | Skip: overlaps our docs |
| [automazeio/ccpm](https://github.com/automazeio/ccpm) | GitHub issues + parallel agents | — | 2026-11-04 | MIT | 1 | 224 | Skip: made for teams |
| [eyaltoledano/claude-task-master](https://github.com/eyaltoledano/claude-task-master) | Splits a requirements document into tasks | 28,615 | 2026-04-23 | MIT + Commons Clause (no selling) | — | — | Skip: last change April 2026, and we have a slice plan |
| [OthmanAdi/planning-with-files](https://github.com/OthmanAdi/planning-with-files) | Keeps plan, findings and progress in files | 28,461 | 2026-12-09 | MIT | 7 | 898 | Skip: our SPEC.md does this; its hooks run on many events |
| [gastownhall/beads](https://github.com/gastownhall/beads) | Task graph stored in its own database | 29,543 | 2026-12-10 | MIT | 2 | 289 | Skip: replaces our Markdown plans |
| [maxritter/pilot-shell](https://github.com/maxritter/pilot-shell) | Now leads to a paid product (QualityLayer) | — | 2026-12-10 | see repo | 6 | 279 | Skip |
| [snarktank/ralph](https://github.com/snarktank/ralph) | Simple bash loop that repeats a prompt | — | 2026-02-01 | MIT | 2 | 121 | Skip: `/goal` and `/loop` are built in now |
| [SuperClaude-Org/SuperClaude_Framework](https://github.com/SuperClaude-Org/SuperClaude_Framework) | Modes and 20 agents | — | 2026-12-03 | MIT | 6 | 270 | Skip: overlaps, no test evidence found |
| [BaseInfinity/claude-sdlc-harness](https://github.com/BaseInfinity/claude-sdlc-harness) | Forces a fixed process with hooks | — | 2026-11-16 | no file at top level | 6 | 283 | Skip: 11,395-token main skill |
| [john-wilmes/claude-agentic-coding-playbook](https://github.com/john-wilmes/claude-agentic-coding-playbook) | Playbook with six skills | — | 2026-04-06 | MIT | 6 | 404 | Read only |
| [VeryGoodOpenSource/vgv-wingspan](https://github.com/VeryGoodOpenSource/vgv-wingspan) | Workflow from a well-known Flutter company | — | 2026-12-10 | MIT | — | — | Read at M2 |

## B. Very large collections

| Repo | What it is | Stars | Last change | Licence | Skills | Always loaded | Verdict |
|---|---|---|---|---|---|---|---|
| [affaan-m/ECC](https://github.com/affaan-m/ECC) | Everything Claude Code: 329 skills, 77 agents | 315,439 | 2026-11-19 | MIT | 329 | ~25,000 | Skip as install; borrow single files (Flutter/Riverpod patterns) |
| [wshobson/agents](https://github.com/wshobson/agents) | 184 skills, 134 agents, in ~90 small plugins | 43,123 | 2026-12-08 | MIT | 184 | 11,760 | Borrow single files (Postgres tables, runbook, postmortem) |
| [ruvnet/ruflo](https://github.com/ruvnet/ruflo) | 331 skills, 84 agents, swarms | 82,793 | 2026-12-10 | MIT | 331 | 11,517 | Skip |
| [Yeachan-Heo/oh-my-claudecode](https://github.com/Yeachan-Heo/oh-my-claudecode) | 85 skills, 19 agents, hooks on almost everything | 41,290 | 2026-12-02 | MIT | 85 | 3,184 | Skip |
| [alirezarezvani/claude-skills](https://github.com/alirezarezvani/claude-skills) | 470 skills | 30,785 | 2026-12-03 | MIT | 470 | 27,119 | Skip |
| [jeremylongshore/tons-of-skills-marketplace](https://github.com/jeremylongshore/tons-of-skills-marketplace) | 3,296 skills | — | 2026-12-10 | MIT | 3296 | 171,886 | Skip |
| [ComposioHQ/awesome-claude-skills](https://github.com/ComposioHQ/awesome-claude-skills) | 864 skills, mostly for online services | — | 2026-07-24 | no file at top level | 864 | 23,283 | Skip |
| [Jeffallan/claude-skills](https://github.com/Jeffallan/claude-skills) | 72 skills; has FastAPI, Flutter, embedded | — | 2026-12-09 | MIT | 72 | 8,178 | Read `fastapi-expert` only |
| [LambdaTest/agent-skills](https://github.com/LambdaTest/agent-skills) | 92 testing skills | — | 2026-12-08 | MIT | 92 | 11,815 | Skip: tied to their product |
| [msitarzewski/agency-agents](https://github.com/msitarzewski/agency-agents) | Many role prompts | 167,721 (Nov) | 2026-12-03 | MIT | — | — | Skip: roles, not checks |
| [VoltAgent/awesome-claude-code-subagents](https://github.com/VoltAgent/awesome-claude-code-subagents) | Subagent examples | 26,882 | 2026-11-02 | MIT | — | — | Read only when writing our own |
| [rohitg00/awesome-claude-code-toolkit](https://github.com/rohitg00/awesome-claude-code-toolkit) | Mixed toolkit | — | 2026-05-12 | Apache-2.0 | 40 | 1,096 | Skip: last change May 2026 |
| [wondelai/skills](https://github.com/wondelai/skills) | 66 skills from business and engineering books | — | 2026-11-30 | MIT | 66 | 12,261 | Skip |
| [phuryn/pm-skills](https://github.com/phuryn/pm-skills) | 72 product manager skills | 28,443 | 2026-11-08 | MIT | 72 | 4,457 | Skip for now; read one when planning a new feature |
| [steipete/agent-scripts](https://github.com/steipete/agent-scripts) | **Peter Steinberger**'s own rules and skills | — | 2026-12-04 | MIT | — | — | Principles to copy |
| [ckorhonen/swe-skills](https://github.com/ckorhonen/swe-skills) | 17 engineering skills | — | 2026-09-26 | MIT | 17 | 2,048 | Skip: overlaps |

## C. Official, from Anthropic

| Repo | What it is | Stars | Last change | Licence | Skills | Always loaded | Verdict |
|---|---|---|---|---|---|---|---|
| [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official) | Official plugins: feature-dev, pr-review-toolkit, code-review, security-guidance, hookify, language servers | 48,930 | 2026-12-09 | Apache-2.0 | 58 | 6,583 | Borrow parts; language server to try later |
| [anthropics/skills](https://github.com/anthropics/skills) | Official example skills, skill-creator | 203,345 | 2026-12-04 | no file at top level | 20 | 2,359 | Use skill-creator for our own skills |
| [anthropics/claude-code](https://github.com/anthropics/claude-code) | The tool itself, examples | 157,815 | 2026-12-10 | see repo | — | — | Reference |
| [anthropics/claude-code-action](https://github.com/anthropics/claude-code-action) | Claude inside GitHub Actions | — | 2026-12-04 | MIT | — | — | Skip now: needs an API key or token in CI |

## D. Testing, review and proof

| Repo | What it is | Stars | Last change | Licence | Skills | Always loaded | Verdict |
|---|---|---|---|---|---|---|---|
| [trailofbits/skills](https://github.com/trailofbits/skills) | Security company. Property-based testing, mutation testing, spec-to-code check, false-positive check | — | 2026-11-12 | CC-BY-SA | 97 | 8,680 | Borrow (property testing at slice 3, mutation testing after) |
| [trailofbits/claude-code-config](https://github.com/trailofbits/claude-code-config) | Their own Claude Code settings and advice | — | 2026-08-24 | no file at top level | — | — | Principles to copy |
| [nizos/probity](https://github.com/nizos/probity) | Blocks code when there was no failing test first | — | 2026-12-06 | MIT | — | — | Try later |
| [nizos/tdd-guard](https://github.com/nizos/tdd-guard) | Older version of Probity | — | 2026-12-06 | MIT | 1 | — | Skip: its author says to move to Probity |
| [alibaba/open-code-review](https://github.com/alibaba/open-code-review) | Review tool that needs its own model set up | 57,935 | 2026-12-10 | Apache-2.0 | 2 | 219 | Skip |
| [hamelsmu/claude-review-loop](https://github.com/hamelsmu/claude-review-loop) | Second review by Codex | — | 2026-03-14 | no file at top level | — | — | Skip: needs Codex |
| [getsentry/skills](https://github.com/getsentry/skills) | **Sentry**'s own skills: GitHub Actions security, find-bugs | — | 2026-11-14 | Apache-2.0 | 31 | 2,373 | Borrow `gha-security-review` at slice 10 |
| [garrytan/gstack-evals](https://github.com/garrytan/gstack-evals) | The test results behind gstack | — | 2026-12-09 | MIT | — | — | Evidence source |

## E. Backend, database, MQTT

| Repo | What it is | Stars | Last change | Licence | Skills | Always loaded | Verdict |
|---|---|---|---|---|---|---|---|
| [fastapi/fastapi](https://github.com/fastapi/fastapi) | The official FastAPI skill comes **inside the pip package** | — | 2026-12-09 | MIT | 1 | 67 | Borrow: read when we write our backend rules |
| [supabase/agent-skills](https://github.com/supabase/agent-skills) | Official Supabase and Postgres skills | — | 2026-10-02 | MIT | 2 | 405 | Try at slice 2 (Postgres skill only) |
| [crystaldba/postgres-mcp](https://github.com/crystaldba/postgres-mcp) | Lets Claude look at a database, read-only mode | — | 2026-11-29 | MIT | — | — | Later, only if queries get slow |
| [emqx/MQTTX](https://github.com/emqx/MQTTX) | Official EMQX repo, has an `mqttx-cli` skill | — | 2026-12-09 | Apache-2.0 | — | — | Try at slice 4 |
| [emqx/emqx-mcp-server](https://github.com/emqx/emqx-mcp-server) | Lets Claude control the broker | — | 2026-02-06 | Apache-2.0 | — | — | Skip: it can disconnect clients and publish |

## F. Flutter, design, UI

| Repo | What it is | Stars | Last change | Licence | Skills | Always loaded | Verdict |
|---|---|---|---|---|---|---|---|
| [flutter/agent-plugins](https://github.com/flutter/agent-plugins) | **Official Flutter and Dart plugin** + MCP server | — | 2026-11-18 | BSD | 25 (+6 for its makers) | ~1,500 | Install at M2 |
| [dart-lang/skills](https://github.com/dart-lang/skills) | Dart skills (also inside the plugin above) | — | 2026-12-07 | BSD | 15 | 1,012 | Covered by the one above |
| [VeryGoodOpenSource/vgv-ai-flutter-plugin](https://github.com/VeryGoodOpenSource/vgv-ai-flutter-plugin) | Flutter company. Uses Bloc; we use Riverpod | — | 2026-12-04 | MIT | — | — | Read at M2; not installed |
| [pbakaus/impeccable](https://github.com/pbakaus/impeccable) | Design critique and polish, 24 commands, knows mobile | 124,676 | 2026-12-10 | Apache-2.0 | 2 | 153 | Try at M2 |
| [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | Searchable design rules with a Flutter file | 157,072 | 2026-12-10 | MIT | 7 | 665 | Try at M2, compare with impeccable |
| [emilkowalski/skills](https://github.com/emilkowalski/skills) | Animation and web detail | 64,209 | 2026-12-10 | MIT | 22 | 2,230 | Borrow the "break the UI" idea |
| [Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill) | Marketing websites | 124,828 | 2026-11-27 | MIT | 1 | 226 | Skip: wrong kind of product |
| [Nutlope/hallmark](https://github.com/Nutlope/hallmark) | Single HTML pages | 67,422 | 2026-11-11 | MIT | 1 | 63 | Skip |
| [VoltAgent/awesome-design-md](https://github.com/VoltAgent/awesome-design-md) | Design files that describe known brands | 126,690 (Nov) | 2026-12-06 | MIT | — | — | Skip: do not copy brand looks; the DESIGN.md format is useful |

## G. Firmware and hardware

| Repo | What it is | Stars | Last change | Licence | Skills | Always loaded | Verdict |
|---|---|---|---|---|---|---|---|
| [jl-codes/platformio-mcp](https://github.com/jl-codes/platformio-mcp) | **PIO Agent**: build, flash, monitor and pin check for PlatformIO | — | 2026-11-07 | MIT | 12 | 800 | Try at M3 |
| [pedrominatel/awesome-esp-ai](https://github.com/pedrominatel/awesome-esp-ai) | List used in Espressif's own workshop | — | 2026-08-10 | no file at top level | — | — | Read at M3 |
| [espressif/skills](https://github.com/espressif/skills) | Official, but **empty**: only a placeholder file | — | 2026-04-24 | Apache-2.0 | — | — | Check again at M3 |
| [ezrover/ESP32-AI-Agent-Skill](https://github.com/ezrover/ESP32-AI-Agent-Skill) | ESP32 rules and pin traps | — | 2026-04-14 | MIT | 1 | 99 | Borrow at M3 after checking against the S3 datasheet |
| [adamlipecz/esp32-firmware-engineer-skill](https://github.com/adamlipecz/esp32-firmware-engineer-skill) | Good rule: do not continue until the hardware is clear | — | 2026-02-24 | no file at top level | 1 | 231 | Idea only (no licence file) |
| [laurigates/mcu-tinkering-lab](https://github.com/laurigates/mcu-tinkering-lab) | Real hobby lab: crash table, wiring docs, enclosure | — | 2026-12-09 | MIT | 40 | 1,832 | Read at M3 |
| [H1D/agent-skills-esp32](https://github.com/H1D/agent-skills-esp32) | Serial commands | — | 2026-01-25 | MIT (in README) | 2 | 101 | Skip: very small |
| [wokwi/skills](https://github.com/wokwi/skills) | Simulator skills, made for ESP-IDF | — | 2026-11-16 | MIT | 4 | 343 | Later |
| [wokwi/wokwi-cli](https://github.com/wokwi/wokwi-cli) | Run ESP32 firmware in a simulator | — | 2026-10-23 | MIT | — | — | Try at M3 (needs an account token) |
| [earthtojake/text-to-cad](https://github.com/earthtojake/text-to-cad) | 3D models as code, for the sensor box | 28,025 | 2026-12-10 | MIT | 9 | 890 | Later |

## H. Security

| Repo | What it is | Stars | Last change | Licence | Skills | Always loaded | Verdict |
|---|---|---|---|---|---|---|---|
| [cloudflare/security-audit-skill](https://github.com/cloudflare/security-audit-skill) | Full audit with checked findings | 69,813 (Nov) | 2026-12-09 | MIT | 1 | 116 | Later, once, before real deployment |
| [openai/skills](https://github.com/openai/skills) | Has a good threat-model skill that asks you to confirm assumptions | — | 2026-06-23 | no file at top level | 43 | 3,278 | Borrow `security-threat-model` at slice 5 |

## I. CI/CD, hosting, monitoring

| Repo | What it is | Stars | Last change | Licence | Skills | Always loaded | Verdict |
|---|---|---|---|---|---|---|---|
| [render-oss/skills](https://github.com/render-oss/skills) | Official Render skills | — | 2026-12-09 | MIT | — | — | Try at deployment, 2–3 of them |
| [ollygarden/opentelemetry-agent-skills](https://github.com/ollygarden/opentelemetry-agent-skills) | OpenTelemetry knowledge | — | 2026-12-10 | Apache-2.0 | 21 | 2,609 | Later (M5), `otel-python` only |
| [akin-ozer/cc-devops-skills](https://github.com/akin-ozer/cc-devops-skills) | Dockerfile and GitHub Actions writers + checkers | — | 2026-07-11 | Apache-2.0 | 31 | 684 | Read; use the normal tools `hadolint` and `actionlint` |
| [docker/mcp-gateway](https://github.com/docker/mcp-gateway) | Runs MCP servers in containers | — | 2026-11-19 | MIT | — | — | Skip |

## J. Memory, context and cost

| Repo | What it is | Stars | Last change | Licence | Skills | Always loaded | Verdict |
|---|---|---|---|---|---|---|---|
| [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) | "Do the smallest change" | 203,776 | 2026-12-10 | MIT | 6 | 180 | Skip: repeats a rule that is already in our CLAUDE.md |
| [obsidianmd/obsidian-skills](https://github.com/obsidianmd/obsidian-skills) | **Steph Ango** (kepano, head of Obsidian). Official. Teaches Claude the Obsidian file types and its command line. Added 11 Dec | 57,725 | 2026-11-26 | MIT | 7 | ~460 | Skip for this repo: it teaches `[[links]]` that do not work on GitHub. Fine for a private notes folder |
| [multica-ai/andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills) | Four short working rules | 237,878 | 2026-04-20 | no file at top level | 1 | 54 | Already in our CLAUDE.md |
| [thedotmack/claude-mem](https://github.com/thedotmack/claude-mem) | Remembers past sessions | 122,402 | 2026-12-10 | Apache-2.0 | 37 | 2,477 | Skip: our docs are the memory |
| [mksglu/context-mode](https://github.com/mksglu/context-mode) | Keeps tool output out of context | 35,503 | 2026-12-10 | see repo | 4 | — | Skip now |
| [rtk-ai/rtk](https://github.com/rtk-ai/rtk) | Shortens command output | — | 2026-12-10 | Apache-2.0 | 12 | 597 | Later, only if usage is a problem |
| [Graphify-Labs/graphify](https://github.com/Graphify-Labs/graphify) | Map of a big codebase | 159,193 | 2026-12-09 | Apache-2.0 | 1 | 92 | Skip until the code is big |
| [oraios/serena](https://github.com/oraios/serena) | Finds code by meaning | — | 2026-12-10 | GPL-3.0 (parts MIT) | — | — | Skip until the code is big |
| [upstash/context7](https://github.com/upstash/context7) | Up-to-date library docs | 66,192 | 2026-12-10 | MIT | 4 | 298 | Try at slice 1 (only if Claude uses old APIs) |
| [jarrodwatts/claude-hud](https://github.com/jarrodwatts/claude-hud) | Status line with usage | 29,368 | 2026-12-08 | MIT | 1 | 62 | Nice to have |
| [ryoppippi/ccusage](https://github.com/ryoppippi/ccusage) | Shows token use per session | — | 2026-12-10 | MIT | 19 | 921 | Try first: we need it to measure the trial |
| [muratcankoylan/Agent-Skills-for-Context-Engineering](https://github.com/muratcankoylan/Agent-Skills-for-Context-Engineering) | Lessons about context | — | 2026-11-26 | MIT | 26 | 2,411 | Read only |
| [tjboudreaux/cc-thinking-skills](https://github.com/tjboudreaux/cc-thinking-skills) | Thinking models | — | 2026-08-07 | MIT | 28 | — | Skip |

## K. Other tools

| Repo | What it is | Stars | Last change | Licence | Skills | Always loaded | Verdict |
|---|---|---|---|---|---|---|---|
| [microsoft/playwright-mcp](https://github.com/microsoft/playwright-mcp) | Controls a web browser | — | 2026-12-09 | Apache-2.0 | — | — | Later (M4); the CLI is lighter |
| [github/github-mcp-server](https://github.com/github/github-mcp-server) | GitHub through MCP | — | 2026-12-10 | MIT | 18 | 1,207 | Skip: `gh` is enough |

## L. Guides and lists (to read, not to install)

| Repo | What it is | Stars | Last change | Licence | Skills | Always loaded | Verdict |
|---|---|---|---|---|---|---|---|
| [abhishekray07/agentic-coding-workflows](https://github.com/abhishekray07/agentic-coding-workflows) | What known engineers do, with links and dates | — | 2026-12-02 | MIT (in README) | — | — | **Best single reading list** |
| [shanraisshan/claude-code-best-practice](https://github.com/shanraisshan/claude-code-best-practice) | Best practice collection | — | 2026-12-10 | MIT | 9 | 365 | Read |
| [FlorianBruniaux/claude-code-ultimate-guide](https://github.com/FlorianBruniaux/claude-code-ultimate-guide) | Very long guide | — | 2026-12-10 | CC-BY-SA | 102 | 2,726 | Look things up |
| [humanlayer/12-factor-agents](https://github.com/humanlayer/12-factor-agents) | Principles for building agents | — | 2025-09-21 | Apache-2.0 | — | — | Read (2025, partly old) |
| [disler/claude-code-hooks-mastery](https://github.com/disler/claude-code-hooks-mastery) | Example for every hook | — | 2026-02-01 | no file at top level | — | — | Look up when writing hooks |
| [hesreallyhim/awesome-claude-code](https://github.com/hesreallyhim/awesome-claude-code) | The main list | — | 2026-12-10 | see repo | — | — | List |
| [quemsah/awesome-claude-plugins](https://github.com/quemsah/awesome-claude-plugins) | Counts stars of plugins every day | — | 2026-12-10 | no file at top level | — | — | **Source of most star numbers here** |
| [VoltAgent/awesome-agent-skills](https://github.com/VoltAgent/awesome-agent-skills) | List | — | 2026-12-07 | MIT | — | — | List |
| [travisvn/awesome-claude-skills](https://github.com/travisvn/awesome-claude-skills) | List | — | 2026-04-28 | no file at top level | — | — | List |
| [jqueryscript/awesome-claude-code](https://github.com/jqueryscript/awesome-claude-code) | List | — | 2026-11-30 | see repo | — | — | List |
| [ianwieds/awesome-claude-code](https://github.com/ianwieds/awesome-claude-code) | List | — | 2026-11-20 | see repo | — | — | List |
## Seen, but not opened

These came up in lists or searches. I did not download them this time.

| Name | Why not |
|---|---|
| JuliusBrussee/caveman (124,269 stars) | Makes Claude answer in very short "caveman" English. You want explanations you can learn from. Already rejected in November |
| michael-denyer/pstack-claude | A copy of pstack for Claude Code by another person. The official pstack supports Claude Code now, so we do not need it |
| DeusData/codebase-memory-mcp (49,714), GitNexus (49,120) | Maps of big codebases. Our code is still empty |
| ChromeDevTools/chrome-devtools-mcp (63,099) | For web pages. Look again at milestone 4 |
| `claude-code-security-review` (Anthropic) | Needs a paid API key in CI (November finding, not checked again) |
| cathrynlavery/diagram-design (77,307) | Our diagrams are Mermaid in Markdown |

## Articles, papers and official pages

"Strength" = how much I trust it as proof.

| Source | What it gives us | Strength |
|---|---|---|
| [Claude Code docs: best practices](https://code.claude.com/docs/en/best-practices) and hooks, permissions, `/goal`, skills pages | How the tool works today | Strong (official) |
| gstack-evals, results [GEVA-540](https://github.com/garrytan/gstack-evals/tree/main/wiki/board/2026-11-19-geva-540-skill-pack-h2h-results) and [correction GEVA-565](https://github.com/garrytan/gstack-evals/tree/main/wiki/board/2026-11-20-geva-565-skill-pack-h2h-correction) | The only big head-to-head test of skill packs I found: 1,320 sessions on Opus 5.5 | Good. The plan was fixed before the test and they published results against their own product. But the team tested its own tool, and there was no Python |
| gstack-evals, [GEVA-521: pstack's model check](https://github.com/garrytan/gstack-evals/tree/main/wiki/board/2026-11-17-geva-521-pstack-checks-results) | On 30 real state bugs, "write a test that catches the bug" worked in 70% of sessions, pstack's model-check chain in 31% | Good, same limits. It tested known bugs, not new designs |
| [SkillsBench](https://arxiv.org/html/2602.12670v1) (paper, Feb 2026) | Skills written by people help: +16.2 points on average, but only **+4.5 for software engineering**. Skills the model wrote for itself gave nothing | Good, but older models |
| How the Claude Code team thinks about verification (Anthropic, 16 Nov 2026), [copy on youmind](https://youmind.com/landing/x-viral-articles/claude-code-verification-strategy) | Proof instead of claims; checks the agent cannot change; stop after three failed rounds | Good. Their own numbers about their own team |
| How the Claude Code team does code review (Anthropic, 15 Oct 2026), [summary](https://www.developersdigest.tech/blog/claude-code-team-code-review-risk-tiers-2026) | Human review depends on risk | Good, same limit. I read a summary, because the original page could not be opened |
| [agentic-coding-workflows](https://github.com/abhishekray07/agentic-coding-workflows) (2 Dec 2026) | What known engineers say they do, with a link for every quote | Medium: opinions, but from people who build |
| [Chase AI: GSD vs Superpowers vs plain Claude Code](https://chaseai.io/blog/gsd-vs-superpowers-vs-claude-code) (Apr 2026) | Plain ~200K tokens, Superpowers ~250K, GSD ~1.2M, similar result | Weak: one website, one run each |
| [The AI Engineer: Superpowers vs GSD vs Compound](https://theaiengineer.substack.com/p/superpowers-vs-gsd-vs-compound-engineering) (Aug 2026) | Explains where each one stops and asks you | Medium: clear, no tests |
| [zerofuturetech: three harness skills](https://zerofuturetech.substack.com/p/i-deep-tested-three-claude-code-harness) | Compound is only worth it if you use its learning step every time | Weak to medium: one person |
| [100+ skills tested, 7 survived](https://pub.towardsai.net/i-tested-100-claude-code-skills-plugins-and-workflows-in-2026-7-survived-c4529c11afc6) | Nothing we can use | Weak: no tasks, scores or data shown |
| [Snyk ToxicSkills](https://snyk.io/fr/blog/toxicskills-malicious-ai-agent-skills-clawhub) (Feb 2026), [MalSkillBench](https://arxiv.org/html/2606.07131v2) (Jun 2026) | Some public skills are malware. Snyk found 76 confirmed bad ones in 3,984 | Good |
| [agenorit: top GitHub repositories](https://www.agenorit.com.au/insights/top-github-repositories) | Names only | Not used as proof |

## A safety warning I found on the way

One public skill directory lists an installable skill called "mqtt". Its repo name is the name of **MalSkillBench**, a research collection of **malicious** skills. So: never install a skill from a directory search. Only from the maker's own repo, after reading the file.
