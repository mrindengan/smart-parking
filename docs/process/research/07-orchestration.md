# 07 · Orchestration: who does what, and when

**Status:** agreed by Matthew on 11 December: the four experiments, and the dev container from slice 3. The questions at the end were decided the same evening in ADR-013 part D, after [08-multi-agent-roles.md](08-multi-agent-roles.md). Question 1 changed: the reviewer works in the same folder, because a worktree copy starts from `main`.

**16 Dec:** Matthew wants to talk about orchestration again (open item **OR-1** in `private/handover-2026-12-11.md` §3; topic still to be named). Until then, ADR-013 part D stands; any change becomes a note or a new ADR.

**18 Dec:** talked through in session 3b. Part D stands; new habits are notes N-1 to N-8 in `private/handover-2026-12-11.md` §3. Notes in `private/discovery-notes-2026-11-14.md` §9, 18 Dec.

**Orchestration** = deciding which agent does which job, in which order, and who checks the result.

## What our docs already say

- `docs/process/workflow.md` section 5 (November): one builder, then one `reviewer`. An `explorer` agent for questions. No parallel builders.
- [06-recommendation.md](06-recommendation.md) (December): four levels, from "pair" to "night shift".

**The gap:** the two do not match. November says *no* parallel builders. December says *yes, later, at level 3*. And nobody has written down the exact rules: which agents exist, what each one may touch, and who may start them.

## What Claude Code offers today

From the official page [Run agents in parallel](https://code.claude.com/docs/en/agents.md), read on 11 December 2026.

| Way | In simple words | State | For us |
|---|---|---|---|
| **Subagent** | A helper inside your session. Does one job, comes back with a short answer | Normal | Now: reviewer, explorer |
| **Worktree** | Not an agent. A second copy of the project folder, so two sessions never edit the same files | Normal | Level 3 |
| **Agent view** (`claude agents`) | One screen to start and watch several background sessions | Research preview | Level 3 |
| **Dynamic workflow** | A script that runs many helpers and compares their results | Off by default on Pro | Maybe for one big audit |
| **Projects** (threads) | One long conversation that starts its own sessions, also in the cloud | Public beta, also on Pro | Look at it again at level 3–4 |
| **Agent team** | Several sessions that talk to each other, with one leader | Experimental, off by default | Not planned |

The docs say clearly that several agents at once multiply token use. They also say: for work in order, for work on the same files, or with many dependencies, one session or subagents are better. That describes slices 1–9.

## What must be set up now, and what can wait

**Now (before slice 1), small:**
1. The `reviewer` agent file: its job, its tools, its model, "a finding needs proof", maximum 3 rounds.
2. One rule in `docs/process/workflow.md`: who may start agents, and how many.
3. Agent teams stay off.

**Later, nothing to install:** worktrees, agent view and the rest are already inside Claude Code. We only need to decide **when** we allow them. So waiting costs nothing.

## Learning by trying, inside the Pro limits

Matthew, 11 December: he wants to try multi-agent work and find the balance himself. The Pro limit is part of the exercise: productive **and** accurate **and** efficient.

So we do small experiments, from cheap to expensive. Each one has a question, a limit, and a decision at the end.

| # | Experiment | When | Agents | What we learn |
|---|---|---|---|---|
| E1 | One fresh reviewer after each slice | Slices 1–2 | 1 helper | What does one helper cost? |
| E2 | Two reviewers at the same time: one for our rules, one for the spec | Slice 3 (it is part of the Pocock run) | 2 helpers, reading | Do two find more than one? |
| E3 | **Two builders at the same time:** the sensor simulator and the MQTT receiver | Slice 4 | 2 builders, separate copies | Does parallel building save time, or create repair work? |
| E4 | A small agent team on one research question or a hard bug | After milestone 1 | 2–3 that talk | Is talking between agents worth it? |

**Why slice 4 is perfect for E3:** `milestone-1.md` already says the simulator must be written only from `interfaces.md`, never from the backend code. So the two parts may not look at each other anyway. If they fit together at the end, the contract is good. If not, we found a hole in it.

**Rules for each experiment:**
1. Write the limit first, for example "maximum 25% of one 5-hour window". Stop when it is reached.
2. Look at `/usage` before and after. It shows the share of subagents.
3. Log one line: tokens or %, time, real problems found, repair work needed.
4. Keep it only if it found more, or saved time, **without** more repair work.

**Ways to save that the official docs name:** a cheaper model for simple helpers, small teams, short and exact tasks, `/clear` between tasks, medium effort. They also say that agent teams use about 7 times more tokens than a normal session when the helpers run in plan mode. That is why E4 comes last.

## A closed environment (sandbox)

Matthew asked: is a sandbox not best practice? **Yes.** It answers a different question than the reviewer's own copy:

| Protection | Protects | Does not protect |
|---|---|---|
| Own copy of the project (worktree) | The builder's files | Your laptop, passwords, GitHub login |
| Closed environment | Your laptop, passwords, GitHub login | The project folder inside it: Claude must be able to write there |

So a careful setup uses both. The official docs say isolation matters most when Claude asks less often or works alone.

| Option | Works for us? | Good | Bad |
|---|---|---|---|
| Built-in sandbox (`/sandbox`) on Windows | **No.** Not supported on native Windows | — | — |
| Built-in sandbox inside WSL2 (Linux in Windows) | Partly | Light. WSL2 comes with Docker anyway | Covers only shell commands. `docker` does not work inside it. Two worlds: Linux for Claude, Windows for Flutter and USB |
| **Dev container** (Claude Code runs inside Docker, VS Code connects to it) | **Yes, for the backend** | Everything Claude runs is inside. The same environment each time. Without your GitHub login inside, Claude **cannot** push. **But VS Code shares that login by default**, so it must be switched off and tested | Setup work, uses memory. Not practical for Flutter on a phone or for flashing the ESP32 |
| Cloud session | Yes, for some tasks | Nothing to install, runs on Anthropic's machine | Needs a GitHub connection. You see less |
| CI on GitHub | Yes, always | A clean computer for the final check | Only checks, does not build |

**Agreed (11 December):** slices 1–2 on normal Windows, with you approving the commands. Build the dev container when `docker-compose.yml` exists, and use it from slice 3. Then both trial runs also have exactly the same environment. The laptop has 16 GB of memory. The steps to keep the GitHub login out are in `docs/process/claude-code-setup.md`, S-9.

Source: [Choose a sandbox environment](https://code.claude.com/docs/en/sandbox-environments.md), read on 11 December 2026.

## Questions to decide

| # | Question | My proposal | Why |
|---|---|---|---|
| 1 | May the reviewer run commands? *(fits the agreed closed environment, only confirm)* | Yes, tests, in its own copy of the project, and from slice 3 inside the closed environment | It must prove findings. A pure reader can only guess |
| 2 | Our own `explorer`, or the built-in one (`Explore`)? | Built-in first | Less to maintain. Our November reason was a cheaper model, so we must check which model it uses |
| 3 | How many agents at the same time? | Follow the experiments E1 to E4. Never more than you can read | You learn the balance by measuring |
| 4 | Which work may run in parallel first? | Research and review first, then parts that only meet in `interfaces.md` | The official docs also advise to start with research and review |
| 5 | When do we go up one level? | The rules in 06, part 4 | Proof, not feeling |
| 6 | Who starts agents? | You, or a command you typed. No agent starts another builder | "The human is the orchestrator" |

## Loops are a separate topic

Loops = one agent repeats until a check is green (`/goal`, `/loop`, Stop hook). That is topic 6 in our plan and also still open. Orchestration is *who*, loops are *how long*.
