# 08 · Many agents with roles: what people really do

**Date:** 11 December 2026 · **Status:** research for Matthew. Nothing decided. The topic 3 proposals are parked in `private/discovery-notes-2026-11-14.md` §9 until he has read this.

**Why this file.** Matthew's picture: several agents with roles, each with its own model, tools, hooks or memory. Opus plans and reviews, several Sonnet builders write code, Haiku agents run tests and do small jobs such as commits. He asked: what do people in the industry really do, and where is this picture wrong?

**Sources:** official Claude Code docs, Anthropic engineering posts, Cognition (Devin), Addy Osmani's talk at O'Reilly AI CodeCon (March 2026), Boris Cherny (creator of Claude Code) as reported by InfoQ and the Pragmatic Engineer podcast, Steve Yegge's Gas Town, one measured test by Flavio Copes, model benchmarks by Requesty and The New Stack, and repos from `01-longlist.md` (gstack, BMAD, wshobson/agents, oh-my-claudecode). List at the end.

---

## 1. The short answer

Matthew's picture is **mostly real**. Claude Code can do every part of it: each helper can have its own model, tools, hooks, memory, turn limit and work folder. Companies do run "planner + workers + reviewer" setups.

But four parts of the picture are **misconceptions**, and one is **an open question that must be measured**:

| Part of the picture | Verdict | Why, in one line |
|---|---|---|
| Roles with their own model, tools, hooks, memory | ✅ Real | All are fields in a Claude Code agent file |
| Opus plans and reviews | ✅ Real, well supported | Anthropic, Cognition and Addy all put the strongest model in planning or review |
| Sonnet builds | ⚖️ Open, must be measured | Anthropic's support page says Sonnet for most coding; the creator of Claude Code uses Opus for everything; tests disagree |
| **Several builders at the same time on one task** | ❌ Misconception for our project | Writers working in parallel make conflicting choices. It works only for parts that do not depend on each other |
| **Haiku agents that run the tests** | ❌ Misconception | Running tests is a command, not a job for a model. A program does it for free and never lies about the result |
| **Haiku writes the tests** (if meant) | ❌ Misconception | The tests are the check that judges all other work (topic 1). They need the strongest thinking, not the cheapest |
| **Haiku agents that commit** | ❌ Misconception | A commit is a command. It needs no agent. And in our rules you type Git yourself |
| Splitting work over cheap and expensive models saves money | ⚠️ Not always | One measured test: the split cost 16% to 40% more |

---

## 2. What the evidence says, topic by topic

### 2.1 Roles with their own model, tools, hooks and memory: real

An agent file in `.claude/agents/` can set: `model`, `tools`, `disallowedTools`, `hooks`, `memory` (its own notes in `.claude/agent-memory/<name>/`), `maxTurns`, `effort`, `permissionMode` and `isolation: worktree`. So the "toolbox" for roles exists. The question is not *can* we, but *when is it worth it*.

### 2.2 The strongest model for planning and review: well supported

- **Anthropic's research system:** a lead agent on Opus with helpers on Sonnet did 90.2% better than Opus alone, on Anthropic's own research test.
- **Claude Code has this built in:** the model setting `opusplan` uses Opus in plan mode and Sonnet when building. Anthropic's support page calls "plan with Opus, build with Sonnet" a common pattern.
- **Advisor:** `/advisor opus` lets a cheaper model ask a stronger model for advice at hard moments. Cognition calls the same idea "Smart Friend" and says it works.
- **Cognition (Devin):** stronger models work well as advisors and reviewers. Their reviewer works best with a clean context that sees only the change.
- **Addy Osmani:** his permanent reviewer runs on Opus, read-only.

### 2.3 Sonnet as the builder: an open question

| For Sonnet | For Opus everywhere |
|---|---|
| Anthropic's support page: Sonnet for most coding (features, tests, known bugs); Opus for hard problems. On Pro, Opus uses the limit faster | Boris Cherny, creator of Claude Code, uses Opus with thinking for **everything**: you steer it less and it uses tools better, so it is faster in the end |
| Requesty benchmark (Nov 2026, 129 backend tasks): Sonnet 5.5 solved 87.6% at $0.59 per solved task; Opus 5.5 solved 92.2% at $1.01 | Cognition: a cheaper model as the main worker did **not** succeed; the weaker model set the quality ceiling |
| The New Stack (Oct 2026): Sonnet 5.5 won 2 of 3 tests | Same article: on one test Sonnet cost **more** per run than Opus, because it thought too long |

**Conclusion:** "Sonnet builds" is reasonable for mechanical work, and our `docs/process/workflow.md` §4 already says so (skeleton, CI, migrations, simulator on the mid model; state machine and login on the strongest). But it is a **trade-off to measure** (cost per *finished* task, including repair work), not a rule.

### 2.4 Several builders at the same time: the main misconception

- **Cognition:** multi-agent works when "agents contribute intelligence while writes stay single-threaded". Every edit carries hidden choices about style, patterns and edge cases. Parallel writers make conflicting choices, and the product becomes fragile. They call free agent swarms "mostly a distraction".
- **Anthropic** (research system): tasks where all agents must share the same context, or with many dependencies between agents, are not a good fit for multi-agent systems.
- **Anthropic** (quoted in a 2026 report): multi-agent "doesn't make sense for 95% of agent-assisted development tasks".
- **Boris Cherny runs 5 to 15 sessions at once.** This is often read as "5 builders on one task". It is not. It is **5 separate tasks**, each on its own branch in its own work folder. He is one person running five independent pieces of work, and his team's job becomes reviewing.
- **Steve Yegge's Gas Town:** 20 to 30 agents with roles (mayor plans, "polecats" build, refinery merges, witness watches). The most famous version of Matthew's picture. Yegge himself warns people **not** to use it seriously; it costs thousands of dollars a month, and users call it chaotic.
- **Addy Osmani:** teams of 3 to 5 are the sweet spot, one reviewer per 3 to 4 builders, and "delegate the tasks, not the judgment". Verification, not writing, is the bottleneck.

**For us:** our slices are built in order, each one on the last, so they are the "many dependencies" case. Parallel builders fit only where two parts meet *only* through a written contract. That is exactly experiment E3 (simulator and MQTT receiver, slice 4).

### 2.5 Haiku for tests and commits: use a program, not an agent

- **Anthropic, "Building effective agents":** find the simplest solution possible, and only add complexity when needed. Sometimes that means no agent at all.
- **Topics 1 and 2 of this session:** the check must be a program, not the model's opinion. `uv run pytest` gives a true answer for free. An agent that "runs the tests" adds tokens and one more place to make a mistake.
- **Writing tests** is the opposite: it is the most important thinking in a slice, because the tests judge everything else. In our process the tests come from the approved SPEC.md, written by the strong builder and checked by you.
- **Commits:** a command. A model may *draft* the commit message (any model is fine). Background sessions in Claude Code already commit and push by themselves, which is exactly what our guard blocks.
- **Where Haiku does fit:** reading and searching a lot ("where is X used?"), simple yes/no checks. The official best-practices page gives these as examples.

### 2.6 Splitting over models does not always save money

Flavio Copes measured it (December 2026, one run each, so a hint, not proof):

| Task | One model | Split | Result |
|---|---|---|---|
| Tiny bug | Haiku alone: $0.0001; Fable alone: $0.0085 | — | Same result; the small model was 77× cheaper |
| 14 files | Fable alone: $2.15 | Fable + 2 Haiku helpers: $3.02 | Split cost **40% more** and took twice as long |
| 33 files | Fable alone: $10.73 | + Haiku: $12.49 (+16%); Fable plans, Opus writes: $14.00 (+30%) | All passed the same checks |

**Why:** the helpers read cheaply, but the big model wrote twice as much to brief them and still had to review all their work. Output tokens are the most expensive kind. His rule: **use one model for a task, the cheapest that finishes it**. Splitting may pay off only when there is very much to *read*.

Anthropic's own numbers point the same way: agents use about 4× the tokens of a chat, and multi-agent systems about 15×. Agent teams use about 7× (from `07-orchestration.md`).

---

## 3. Matthew's picture, corrected

The roles are right. What changes is **when** they run and **what** they are.

| Role | In Matthew's picture | Corrected | Model | Agent or program? |
|---|---|---|---|---|
| Planner | Opus agent | **You + the main session in plan mode** (`grilling` → SPEC.md) | Opus | Main session |
| Builder | Several Sonnet agents in parallel | **One builder at a time.** Several only for independent parts (E3) | Opus for high-risk code, Sonnet for mechanical code (`docs/process/workflow.md` §4); try `opusplan` or Sonnet + `/advisor opus` and measure | Main session |
| Explorer | — | Read-only helper for "where is X" | Haiku | Subagent |
| Test writer | Haiku agent (?) | **The builder, from the approved spec. You check the tests** | Strong | Main session |
| Test runner | Haiku agent | **A program:** check command, `after-edit` hooks, CI | none | Program |
| Reviewer | Opus agent | Fresh, read-only, sees only the change and the spec | Opus | Subagent |
| Committer | Haiku agent | **You** (slices 1–3). Later perhaps our own `/ship` that asks every time | none | You / program |
| Memory per role | Different memories | Possible (`memory:` field). But the research says: turn a repeated mistake into a **check**, not into a note an agent may ignore | — | — |

**The idea in one sentence:** the roles become *stages in a row* (plan → build → check → review → you), each stage with the right model, and every job that a program can do is done by a program.

---

## 4. Questions for Matthew (to decide in topic 3)

1. Do you accept the corrected picture in §3 as the base?
2. **Model for building:** add a small measurement? For example slice 1 (skeleton, mechanical) on Sonnet, slice 2 on `opusplan`, and the slice 3 trial on Opus as planned. Write down tokens (`/usage`) and repair work after each.
3. `/advisor opus` while building on Sonnet: try it once, or leave it?
4. Agent memory (`memory:` field) for the reviewer: not now (my proposal), or try it?
5. The parked topic 3 proposals (forks off, no nested helpers, `general-purpose` denied, background sessions off until slice 4, reviewer read-only in the same folder, Explore on Haiku, backend rule file): still OK after this report?

---

## Sources (read 11 December 2026)

- Claude Code docs: [Subagents](https://code.claude.com/docs/en/sub-agents), [Model configuration](https://code.claude.com/docs/en/model-config) (`opusplan`), [Advisor](https://code.claude.com/docs/en/advisor), [Agent teams](https://code.claude.com/docs/en/agent-teams), [Memory](https://code.claude.com/docs/en/memory), [Best practices](https://code.claude.com/docs/en/best-practices)
- Anthropic support: [Models, usage, and limits in Claude Code](https://support.claude.com/en/articles/14552983-models-usage-and-limits-in-claude-code)
- Anthropic engineering: [How we built our multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system); [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents)
- Cognition: [Multi-Agents: What's Actually Working](https://cognition.com/blog/multi-agents-working)
- Addy Osmani: [The Code Agent Orchestra](https://addyosmani.com/blog/code-agent-orchestra/) (talk at O'Reilly AI CodeCon, 26 March 2026)
- Boris Cherny: [InfoQ](https://www.infoq.com/news/2026/01/claude-code-creator-workflow); [Pragmatic Engineer podcast](https://newsletter.pragmaticengineer.com/p/building-claude-code-with-boris-cherny)
- Steve Yegge's Gas Town: [Maggie Appleton](https://maggieappleton.com/gastown); [Every: inside the 100-agent software factory](https://every.to/napkin-math/inside-the-100-agent-software-factory)
- Measured: [Flavio Copes, splitting a coding task across models](https://flaviocopes.com/one-model-for-everything.md); [Requesty, Opus vs Sonnet](https://www.requesty.ai/blog/claude-opus-vs-sonnet); [The New Stack, Sonnet 5.5 vs Opus 5.5](https://thenewstack.io/claude-sonnet-5-5-vs-opus-5-5/)
- Reviewer disagreement: [kenimo49, dev.to](https://dev.to/kenimo49/i-asked-3-claude-code-sub-agents-to-review-the-same-pr-they-disagreed-on-41-of-the-comments-2m57)
- Earlier research: `01-longlist.md` (gstack, BMAD, wshobson/agents, oh-my-claudecode, Gas Town's beads), `04-deep-reads.md` (Addy's orchestration patterns), `07-orchestration.md`
