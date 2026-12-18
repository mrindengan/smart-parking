# 05 · Gaps, overlaps and options

## Part A. Gaps: things no repo gives us

| Gap | Why it matters | What I suggest | When |
|---|---|---|---|
| **A check outside Claude's reach** | Hooks and deny rules run on your laptop and can be bypassed | ADR-010 already says `main` is protected. Really switch it on at slice 1, and add "checks must be green" | Slice 1 |
| **CI comes only at slice 10** | For nine slices, nobody except Claude and you checks the code | Move a **small** CI to slice 1: install, lint, tests. The big one stays at slice 10 | Slice 1 |
| **The git guard script fails open** | If its helper program is missing, it blocks nothing (tested). The deny rules from November still stop a normal push | The script says "block" when it cannot read the command, uses no helper program, and gets `"onFailure": "block"`. Test on your laptop (W-2) | Before slice 1 |
| **FastAPI + WebSocket rules** | No good skill found | Write our own rules at slice 8 | Slice 8 |
| **The links between the parts** | One change in an MQTT message touches firmware, backend and app | `interfaces.md` first, then code. One PR for both | Slice 4 |
| **Alembic migrations** | A wrong migration can destroy data | High risk: you read it. CI runs it on an empty database and back | Slice 2 |
| **Proof with real hardware** | A simulator does not show power and distance problems | Our own short test list on paper: distance, water, power loss, reset | M3 |
| **Knowing if a skill really helps you** | Nearly nobody tests this | Our small trial in [06](06-recommendation.md), and one question at each milestone: "did I use it? did it find something?" | Slice 3 |
| **You understanding the code** | The biggest risk when AI writes | "Explain it in 5 sentences" before each merge | Always |

## Part B. Overlaps: choose only one

Two tools for the same job give you two sets of rules, and Claude mixes them.

| Job | Who wants to do it | Choose |
|---|---|---|
| The whole process | Superpowers, Compound, GSD, BMAD, spec-kit, OpenSpec, gstack, `poteto-mode`, **our own docs** | Our own docs |
| Interview before building | Official interview, Pocock `grilling`, Superpowers `brainstorming`, Addy `interview-me`, gstack `office-hours`, `ce-brainstorm` | `grilling` |
| Tests first | Pocock `tdd`, pstack `tdd`, Superpowers, Addy, Probity | Pocock or plain, decided in the trial |
| Review | Built-in `/code-review`, Pocock, pstack `interrogate`, Addy, gstack, Compound, pr-review-toolkit, our `reviewer` agent | One, decided in the trial |
| Find the cause of a bug | Pocock `diagnosing-bugs`, Superpowers `systematic-debugging`, Addy, `ce-debug` | `diagnosing-bugs` |
| Memory between sessions | claude-mem, planning-with-files, beads, built-in memory, **our docs** | Our docs |
| "Keep it small" | ponytail, Karpathy rules, Pocock, **our CLAUDE.md** | Our CLAUDE.md |
| Design help | impeccable, ui-ux-pro-max, taste-skill, frontend-design, your `principles-check` | One of the first two at M2 |

## Part C. The options for your way of working

### Option 1: one big framework (Superpowers, Compound or gstack)

- **Good:** complete, somebody else thought about every step.
- **Bad:** you learn *their* process. It fights with your docs. More tokens on Pro. Some commit by themselves.

### Option 2: plain Claude Code only

- **Good:** lightest, official. In the biggest test no pack was measurably better (but most packs were not really exercised there).
- **Bad:** all discipline must come from you. You are still learning what good discipline is.

### Option 3: our own light process + a few borrowed skills ← my pick

- **Good:** you understand every part, because you chose it. Light: ~320 tokens always for the Pocock skills, about 1,000 with everything from slices 1–4. Easy to change one piece. Fits your docs.
- **Bad:** you must remember to call the skills by name. Nobody has tested our exact mix, so we test it ourselves.

### Option 4: a team of many agents from the start

- **Good:** looks impressive, fast when the checks are strong.
- **Bad:** without strong checks, you only get more wrong code, faster. One engineer ran an unattended "software factory" for 35 hours: about 1 billion tokens, about $1,200, and by his own words nothing of value. Also too much for a Pro plan.

**Why not Option 4 if you "aim high"?** Because strong engineers get there in this order: first good checks, then more freedom for the agent. Anthropic's team says the same: without checks you can only run one or two agents, because you must look at everything yourself. With checks you can run many. So Option 3 is not the small version of Option 4. It is the first part of the road to it.

## Part D. What changes compared to November

| November idea | Now | Why |
|---|---|---|
| addyosmani: borrow three files | Borrow four other parts: definition of done, "never lower the bar", orchestration patterns, observability questions | They fit accountability better |
| pstack: not in the list | Borrow now, single skills later | Has a Claude Code version and great ideas, but its model check did badly in a real test |
| Superpowers: skip | Try later | Better than before, still heavy for daily use |
| Cloudflare audit at slice 10 | Full audit once before real deployment. `/security-review` on the branches of slices 5–7 | The cost: $17–51 for a medium repo in their README |
| Pocock git guard, extended | Same idea, but must fail closed | Tested: it fails open |
| Backend rules as a skill (S-2) | Path rule file `.claude/rules/backend.md` | Official feature, loads only in that folder |
| Two reviewers? (S-1) | Start with one, measure in the trial | Nearly all sources warn about endless reviews |
| Engineering skills (S-4) | `codebase-design` and `diagnosing-bugs`: yes. `domain-modeling`, `grill-with-docs`, `doubt-driven-development`: borrow ideas only | Reasons in [04](04-deep-reads.md) |
| Graphify (S-3) | Only when Claude often fails to find code | Our code is still empty |
| Claude never runs Git | You type it for slices 1–3, then you decide. Force-push and push to `main` always blocked | Your decision today. Needs a new decision record |
