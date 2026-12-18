# 02 · Compare by step: from idea to maintenance

Which repo helps at which step? For each step: what we already have, who does it well, and my pick. Reasons and details are in [04-deep-reads.md](04-deep-reads.md).

## Overview

| Step | We already have | Best candidates | My pick |
|---|---|---|---|
| 1. Idea | Product brief, decision cards | Pocock `grilling`, pstack `reframe`, Addy `idea-refine` | Pocock `grilling` |
| 2. Requirements | Requirements doc, `milestone-1.md`, SPEC.md per slice | Official "interview me", spec-kit, OpenSpec | Official interview + our SPEC.md, with WHEN/THEN examples |
| 3. Planning and design | Architecture doc, ADRs, plan mode | Pocock `codebase-design` and `prototype`, pstack `architect` and `statechart` | `codebase-design`. `statechart` only as a learning experiment |
| 4. Building | Slice plan | Plain Claude Code, Pocock `tdd`, Superpowers | Plain Claude Code + `tdd` |
| 5. Testing and proof | Test plan, property test in slice 3 | Built-in `/verify` + `/run-skill-generator`, Trail of Bits `property-based-testing` | Both, at different moments |
| 6. Review | Planned `reviewer` agent | Built-in `/code-review`, Pocock `code-review`, pstack `interrogate`, gstack `/review` | **One** reviewer first. Compare in the trial |
| 7. Deployment | Deployment doc | Render skills, Addy `shipping-and-launch` | Addy's checklist now, Render skills later |
| 8. Maintenance | Nothing yet | Pocock `diagnosing-bugs`, pstack `correct`, Compound's learning notes | `diagnosing-bugs` + a small "lesson → check" habit |

---

## 1. Idea: "is this worth building, and what exactly?"

| Candidate | What it does | Good | Not good for us |
|---|---|---|---|
| Pocock `grilling` (477 tokens) | Asks you hard questions, one at a time, until the plan is clear | Very small. You do the thinking. Good for learning | Can take long. Stop it when the questions get small |
| pstack `in-your-own-words` (78 tokens) | Claude says your goal back in its own words | Finds misunderstandings in one minute. Lauren Tan says it is her most used prompt | Too small to need an install: just type the sentence |
| pstack `reframe` | Teaches you the expert words for your problem | Nice for you, because you are self-taught | Only sometimes needed |
| gstack `/office-hours`, `/plan-ceo-review` | Product questions from a "CEO" | Interesting questions | ~33,000 tokens each run. Their own tests found no measured gain from plan reviews |

**Pick:** `grilling` for big choices. For small ones, the sentence "say my goal back in your own words first".

## 2. Requirements: "what must be true when it is done?"

| Candidate | What it does | Good | Not good for us |
|---|---|---|---|
| Claude Code docs: "interview me, then write SPEC.md" | Claude asks, you answer, Claude writes the spec. A **new** session builds it | Official, free, fits our SPEC.md idea | You must read the spec well |
| GitHub spec-kit | Constitution → specify → plan → tasks | Complete and well known | We already have requirements, ADRs and a milestone plan. Two systems would disagree one day |
| OpenSpec | Each change is a small proposal; requirements have WHEN/THEN examples | Close to how our requirements are written | Needs Node and its own folders |
| Pocock `to-spec`, `to-tickets` | Turns a talk into a spec and small tickets on GitHub | Small | Needs his setup skill first. Useful from milestone 2 |

**Pick:** keep our SPEC.md. Add 3–6 WHEN/THEN examples to each one, written or at least approved by you. Example: *WHEN a driver reserves bay A3 and a second driver asks for A3 at the same moment, THEN only one reservation exists.*

## 3. Planning and design: "how will it be built?"

| Candidate | What it does | Good | Not good for us |
|---|---|---|---|
| Plan mode (built in) | Claude plans and cannot edit | Free | Some engineers stopped using it: newer models plan by themselves. Others still use it. For learning, I would keep it |
| Pocock `codebase-design` (1,516) | Words and rules for simple, deep modules | His `tdd` skill uses it. Teaches you design | — |
| Pocock `prototype` (648) | Builds a small throw-away demo to test an idea | You could click through the bay states before building | Must really be thrown away |
| pstack `statechart` (3,324) | Describes a state machine in a small maths language (TLA+), and a checker tries **every** path | Good way to **think** about a design: a lost sensor, a late check-in | In a real test it was much worse than simply asking for a test (31% against 70%, see [04](04-deep-reads.md)). Needs extra programs (Node 22.18+, `mise`, Java) |
| Superpowers `writing-plans` | Very detailed plan | Disciplined | Long, and it makes big plan files |

**Pick:** `codebase-design` from the start. `statechart` only if you want to learn the method, after slice 3 works.

## 4. Building: "write the code"

| Candidate | What it does | Good | Not good for us |
|---|---|---|---|
| Plain Claude Code | You give the goal, the spec and the check command | In the biggest test I found, **no pack was measurably better than no pack** at fixing ordinary bugs (most packs did not really run their own process there, see [04](04-deep-reads.md)) | You need to bring the discipline |
| Pocock `tdd` (905) | Failing test first, then code, one small piece at a time | Small, fits our slices | — |
| Superpowers `subagent-driven-development` (4,906) | A new agent for each task, with a review after each | Fresh attention for each task | Its own author measured that one session was about twice as fast and half the price. It commits by itself |
| Parallel builders, swarms (GSD, ruflo, gstack) | Many agents build at the same time | Fast for big independent work | Merge problems, many tokens, less understanding for you |

**Pick:** one builder session + `tdd` for logic. Parallel work comes at level 3 (see [06](06-recommendation.md)).

## 5. Testing and proof: "how do we know it works?"

This is the step that matters most. Almost every good source agrees: **proof, not claims**.

| Candidate | What it does | When |
|---|---|---|
| One check command (our own) | One command runs lint, types and tests | Slice 1 |
| Built-in `/verify` and `/run-skill-generator` | Writes a project skill that teaches Claude to start our app and check a change in the running app. **Nothing to install** | After slice 4, when there is something to run |
| pstack `create-verification-skill` (1,677) | The same idea, with more rules about evidence | Read it, if the built-in one is too weak |
| Trail of Bits `property-based-testing` (1,071) | Rules that must always hold, tested with thousands of random inputs | Slice 3. Needs your yes for the Hypothesis package |
| Trail of Bits `mutation-testing` (1,548) | Breaks the code on purpose and looks if the tests notice. **Checks the tests themselves** | Borrow the idea at slice 3, by hand. Its tools may not fit Python |
| Addy `constraint-driven-development` | A written quality bar, and a warning when somebody lowers it (skipped tests, removed checks) | Borrow the "never lower the bar" list at slice 1 |
| Probity | A hook that blocks code when there was no failing test | Try later, if Claude often skips tests |
| Superpowers `verification-before-completion` (899) | "No claim without running the command" | Already one line in our CLAUDE.md |

**Pick:** check command first, then property tests, then the verification skill.

## 6. Review: "is the work really good?"

| Candidate | How it works | Good | Not good for us |
|---|---|---|---|
| Built-in `/code-review` | A fresh reviewer reads the change | Nothing to install, updated by Anthropic | General |
| Pocock `code-review` (1,669) | Two separate reviewers: one for **our rules**, one for **the spec** | Finds "good code, wrong thing". Two reviewers, not eight | Same name as the built-in one: if we put it in the project, it **replaces** the built-in |
| pstack `interrogate` (625) | A finding only counts if it can be shown by running something | Fewer false alarms | Best with several companies' models; we only have Claude. Its own author wrote in November that she now sees such "attack" reviews as mostly a waste of tokens |
| gstack `/review` | Big checklist review | Their own test: found 26% of blocking bugs, a simple review 4% | ~60,000 tokens per run, 8.9 times the cost, and most bugs in that test came from their own project |
| Compound `ce-code-review` | Many reviewers | Complete | ~74,000 tokens if it loads all its files |
| Trail of Bits `fp-check` | Checks if a finding is real | Good second step for security findings | Not for every PR |

**How Anthropic's own team does it** (October 2026): low-risk changes need no human after the checks pass, medium needs one person, high needs two. An agent's approval never counts as a person. They stop after three review rounds and think about the approach again. The reviewer reads its rules from the `main` branch, so the change cannot change its own rules.

**Pick:** one reviewer, findings must have proof, maximum three rounds, and you read every high-risk change yourself.

## 7. Deployment: "put it online safely"

| Candidate | What it does | When |
|---|---|---|
| Addy `shipping-and-launch` (2,930) | Checklist: checks, monitoring, way back | Borrow the checklist at slice 10 |
| Render official skills (22) | `render-blueprints`, `render-deploy`, `render-debug` | When we deploy. Only 2–3 of them |
| Sentry `gha-security-review` (2,229) | Finds security holes in GitHub Actions | Slice 10 |
| gstack `/ship`, tstack `full-send`, Compound `lfg` | Commit, push, PR, sometimes merge, all automatic | Not now. After slice 3 you decide about our own `/ship` that asks each time |

## 8. Maintenance: "fix, learn, keep it clean"

| Candidate | What it does | When |
|---|---|---|
| Pocock `diagnosing-bugs` (2,165) | First build one command that shows the bug. Only then look for the cause | From slice 1 |
| pstack `correct` (619) | If Claude repeats a mistake, make it impossible: design → types → lint → test → only last a written rule | Borrow the order now |
| Compound `ce-compound` | After work, write down what was learned | Borrow: 3 lines in a "lessons" part of SPEC.md |
| Pocock `retro` (1,094) | Looks back at a session | End of milestone 1 |
| Sentry `iterate-pr`, OpenAI `gh-fix-ci` (912) | Help when a GitHub check fails. OpenAI's version waits for your yes | Slice 10, read first |
| wshobson `postmortem-writing` | Template for "what went wrong and why" | Milestone 5 |

---

## What I see in this table

1. Every step has at least one good candidate, so we do not need one big framework.
2. The big frameworks mostly repeat what your docs already have: brief, requirements, ADRs, milestones, slices.
3. The real holes are **proof** (step 5), **honest review** (step 6) and **learning from mistakes** (step 8).
