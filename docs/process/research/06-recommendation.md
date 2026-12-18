# 06 · Recommendation: where to start, where to aim

This was my proposal. Matthew's answers of 11 December are in the [README](README.md). Nothing is installed.

## The short answer

Build **our own light process**, with plain Claude Code as the base. Add a few small skills from **Pocock**. Test on one slice if they really help. Then add single skills from **pstack** (explaining and decision log). Give the agents more freedom only after the checks have proven themselves.

**Why not pstack as the second main candidate?** I planned that. Then I found a real test where its model check did much worse than a simple request for a test (details in [04](04-deep-reads.md)). Its ideas are still some of the best in this research, so we borrow them.

---

## Part 1. The base process for every slice

| Step | Who | What | Proof that stays |
|---|---|---|---|
| 1. Agree | You + Claude | Claude says the goal back in its own words, then asks you questions (`grilling`) | — |
| 2. Spec | Claude writes, **you approve** | SPEC.md: goal, 3–6 WHEN/THEN examples, the check command, not included, risk level | SPEC.md |
| 3. Build | Claude, in a **new** session | Small steps. Failing test first for logic | Tests |
| 4. Check | A program, not Claude | One command: lint, types, tests. Same in CI | Output of the command, green CI |
| 5. Review | A **fresh** reviewer agent that did not build | Compares the change with the spec and our rules. Each finding needs proof. Maximum 3 rounds | Findings in the PR |
| 6. Explain | **You** | 5 sentences: what changed, why, what can break, how we know it works, how to undo it | PR text |
| 7. Git | **You** (slices 1–3) | `git add -p`, commit, push, PR, merge | Git history |
| 8. Learn | You + Claude | 3 lines: what went wrong, why, which check stops it next time | SPEC.md, "lessons" |

**Accountable** means: you can open any PR months later and see who approved the plan, what proved it, and why it was done.

### How careful? It depends on the risk

Adapted from Anthropic's own review rules. They use two people for high risk. You are alone, so I changed that line (my idea, not theirs).

| Risk | In smart-parking | Before merging |
|---|---|---|
| **High** | `domain/`, login and roles, database migrations, CI and deploy files, MQTT permissions, pins and power, everything that deletes data | Reviewer + you read **every line** + look again on another day |
| **Medium** | API endpoints, WebSocket, app screens, simulator | Reviewer + you read the change |
| **Low** | Docs, comments, formatting | Checks green + quick look |

---

## Part 2. The verdicts

### Try first

| What | When | Why | Always-loaded cost (about) |
|---|---|---|---|
| Plain Claude Code features: plan mode, fresh reviewer, rules per folder, `/security-review` | Slice 1 | Official and free | — |
| Pocock: `grilling`, `tdd`, `codebase-design`, `diagnosing-bugs` | Slice 1 | Small, clear, teach you | 210 tokens |
| Pocock: `code-review` | Trial at slice 3 | Checks our rules and the spec separately | 110 |
| Safe git guard + protected `main` + small CI | Slice 1 | Checks Claude cannot change | 0 |
| Supabase Postgres skill | Slice 2 | Official knowledge | 210 |
| Property tests (Trail of Bits skill + Hypothesis) | Slice 3 | Best protection for the bay rules | 210 |
| ccusage | Slice 3 | To measure the trial | 0 |
| EMQX `mqttx-cli` skill | Slice 4 | Official knowledge | 90 |

Together about 830 tokens in every session by slice 4. All of ECC would be about 25,000.

### Try later

| What | When | What must be true first |
|---|---|---|
| pstack, **called by name only**: `how`, `why`, `teach`, `show-me-your-work` (about 200 tokens more) | Right after the trial | You want deeper explanations and a decision log |
| pstack `statechart` | After slice 3 works, optional | You want to learn the method. Each finding becomes a normal test |
| pstack `interrogate` | If our reviewer gives many false alarms | — |
| Our own `/ship` command that asks every time | After slice 3 | You typed the whole Git routine yourself several times |
| Built-in `/verify` with `/run-skill-generator` | After slice 4 | There is an app to start |
| `/goal` with a limit | After slice 4 | The check command catches real mistakes |
| OpenAI `security-threat-model`, `/security-review` on each branch | Slices 5–7 | Login design is written |
| Sentry `gha-security-review` | Slice 10 | The big CI exists |
| Official Flutter plugin, impeccable **or** ui-ux-pro-max | M2 | App work starts |
| PIO Agent, Wokwi | M3 | Firmware starts |
| Render skills (3), OpenTelemetry, full Cloudflare audit | M5 | Real deployment is near |
| Superpowers | If our process is not strict enough | You skipped steps in two slices |
| Compound Engineering | After milestone 1 | You used the "lessons" lines and want more |
| Probity | If Claude skips tests | It happened more than once |

### Borrow a part (copy the idea, do not install)

- Addy: definition of done, "never lower the bar", "the human is the orchestrator", questions for monitoring
- Compound: learning notes after each slice
- OpenSpec: WHEN/THEN examples
- gstack: list of dangerous commands; test a skill before you keep it
- pstack: "a finding counts only if a run proves it"; decision log with evidence; order for repeated mistakes: design → types → lint → test → docs last; overnight contract
- Trail of Bits: break the code by hand and see if a test notices
- Addy `doubt-driven-development`: one round of doubt in our reviewer, only for high-risk changes
- Anthropic: risk levels, three rounds, reviewer reads its rules from `main`
- FastAPI official skill, Jeffallan `fastapi-expert`, ECC Flutter patterns: facts for our own rules
- adamlipecz (idea only, no licence): no firmware code before the hardware is clear

### Skip

| What | One-line reason |
|---|---|
| ECC, ruflo, oh-my-claudecode, alirezarezvani, jeremylongshore, ComposioHQ | Far too big, no clear test results |
| GSD, BMAD, ccpm | Many agents or whole teams; too many tokens for Pro |
| spec-kit, agent-os, task-master, beads, planning-with-files | Our docs already do this |
| gstack as install | Heavy, minimal Windows support, made for web products |
| claude-mem, context-mode, Graphify, Serena | Solve problems we do not have yet |
| ponytail, caveman | Repeats a rule we have, or makes explanations worse |
| taste-skill, hallmark, awesome-design-md | Wrong kind of product |
| emqx-mcp-server, GitHub MCP | Risky or not needed |

---

## Part 3. The trial on slice 3

**Question: do the Pocock skills really help us, or is plain Claude Code just as good?**

**Slice 3, the bay state machine.** It has no network and no screen, so mistakes are easy to see. It is also the most important logic, so building it twice is not wasted. It is a medium slice, so plan more than one usage window for it.

| | Run A: plain | Run B: Pocock |
|---|---|---|
| Build | The spec, the check command, and "write the tests from the spec first" | `tdd` + `codebase-design` |
| Review | Built-in `/code-review` | Pocock `code-review` |

**Rules to keep it fair:**
1. Same SPEC.md, same model, same effort. Two branches from the same commit. A new session for each.
2. In Run A the Pocock skills must be **off**. They start by themselves, so check with `/context` that they are really gone.
3. Before you start, **you** write 5 secret test situations on paper. No run may see them. We use them at the end.
4. Write down the numbers right after each run.

**What we measure:**

| Question | How |
|---|---|
| Does it work? | How many of your 5 secret situations pass |
| Are the tests strong? | Break 3 lines by hand. How many does a test catch? |
| Was the review useful? | Real problems found / false alarms |
| What did it cost? | Tokens (ccusage) and your time |
| Do you understand it? | Explain the code for 5 minutes without looking |
| How big is it? | Lines of code without tests |

**How to decide:** "works" and "you understand it" count most. If they are close, take the lighter one. One trial is a hint, not proof, so we look again at the end of milestone 1. The second run is always easier for **you**, so do not trust small differences in your time.

**Run C: pstack** (`tdd`, `interrogate`, `show-me-your-work`) **stays open** (Matthew, 11 December). I said it costs a lot on Pro, but nobody has measured that. So: do A and B, look at the real usage in `/usage`, then decide about C.

---

## Part 4. The road up: four levels

This is how to aim high without losing control. You go up when the proof is there, not when it feels right.

| Level | Who does what | Go up when | Probably |
|---|---|---|---|
| **1. Pair** | One builder, one fresh reviewer. You approve the spec, read the changes, type Git | 3 slices where you explained everything, and no serious mistake was found after merging | Slices 1–3 |
| **2. Closed loop** | Claude works until the check command is green, with a limit ("or stop after 20 turns"). The built-in `/verify` starts the app and proves it. Perhaps `/ship` that asks | Checks caught real mistakes, and your secret situations pass most of the time | Slices 4–11 |
| **3. Orchestra** | 2–3 agents at the same time in separate work folders, for parts that only meet in `interfaces.md` (for example app and backend). You are the conductor | Parallel work gave no contract mistakes twice | M2–M4 |
| **4. Night shift** | One agent works alone on one well-checked task. Written contract: goal, "done means", separate folder, decision log, when to stop | You read the log in the morning and agree with nearly every decision | Later, inside Pro limits |

**What never changes, also on level 4:** you approve the spec, the builder is not the checker, high-risk changes are read by you, no force-push, no direct push to `main`.

On a Pro plan, level 3 and 4 can use up your limit quickly. If you want to go there often, we look at the cost again first.

---

## Part 5. What I need from you

1. **Option 3** (our own light process + borrowed skills): yes or no?
2. **Trial at slice 3:** plain against Pocock (my pick), or also a third run with pstack?
3. **Small CI** already at slice 1, not only at slice 10: yes or no?
4. **Full Cloudflare audit** moves from slice 10 to before real deployment, and `/security-review` runs on slices 5–7: yes or no?
5. Is there something in "skip" that you want to look at again?

After your answers: final list, then a new decision record (ADR-013), then the updates to the setup doc, workflow and glossary.
