# 04 · Deep reads: the strong candidates

One section for each candidate that could change how you work. I read the skill files, not only the README.

## The ten points, side by side

✅ good · 🟡 partly · ❌ a problem for us. These marks are my judgement; the reasons are below.

| Point | Plain Claude Code | Pocock | pstack | Superpowers | Compound | Addy | gstack |
|---|---|---|---|---|---|---|---|
| 1. Fits our requirements | ✅ | ✅ | 🟡 | 🟡 | 🟡 | 🟡 | ❌ |
| 2. Teaches you something | 🟡 | ✅ | ✅ | 🟡 | ✅ | ✅ | 🟡 |
| 3. Keeps work accountable | 🟡 | ✅ | ✅ | ✅ | 🟡 | ✅ | ✅ |
| 4. Real evidence of use | ✅ | 🟡 | 🟡 mixed | 🟡 | 🟡 | 🟡 | ✅ |
| 5. Still maintained | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 6. Works on Windows | ✅ | ✅ | 🟡 | ✅ | 🟡 | ✅ | 🟡 |
| 7. Token cost | ✅ | ✅ | 🟡 | 🟡 | ❌ | 🟡 | ❌ |
| 8. Security risk | ✅ | ✅ | 🟡 | ✅ | 🟡 | ✅ | 🟡 |
| 9. Who is behind it | ✅ Anthropic | ✅ teacher and builder | ✅ well-known engineer, uses it daily | ✅ long-time open source maker | ✅ uses it for own products | ✅ well-known engineer at Anthropic | ✅ head of Y Combinator |
| 10. Easy to remove | ✅ | ✅ | ✅ | ✅ | 🟡 | ✅ | 🟡 |

"Works on Windows" comes from reading files. **Nothing was tested on your laptop yet.**

---

## 1. Plain Claude Code (the base)

**What it is.** The tool without any pack, used the way the official docs say.

**The official recipe, in short:**
1. Let Claude interview you, then write SPEC.md.
2. Start a new session to build it.
3. Give Claude a check it can run itself (test, build, script).
4. Let a fresh reviewer look at the change. Tell it to skip style.
5. Ask for evidence (the output of the command), not "it works".

**Tools that are already inside:** plan mode, `/code-review`, `/security-review`, `/verify`, `/goal`, `/loop`, subagents, hooks, permission rules, rules per folder, separate work folders (`claude -w`).

**Evidence.** In the gstack team's test (100 ordinary bugs and features, Opus 5.5), no pack fixed measurably more than plain Claude Code. **Read this with care:** only gstack (and tstack, on ordinary work) really ran its own process in that test. Superpowers, GSD, pstack and agent-skills mostly did not, so the test says nothing about them, good or bad. Pocock and Compound were **not in the test**. In a second, small test (one website, one run), plain used ~200K tokens, Superpowers ~250K, GSD ~1.2M, with a similar result.

**Be careful:** this test measured "is the bug fixed?". It did not measure learning, good design over months, or if you can explain the code. Those are exactly your goals. So packs can still be useful for you, but for **discipline**, not for magic.

**Facts that change our setup:**
- Our November guard script has a hole. I tested it in my Linux workspace: when its helper program is missing, it lets `git push` pass. The deny rules in the same plan would still stop a normal `git push`, so you are not without protection, but the second lock is broken. Fix: the script must answer "block" when it cannot read the command. In addition, `"onFailure": "block"` (Claude Code 2.1.295 or newer) blocks when the hook cannot start or takes too long.
- Deny rules always count, but a script can go around them. The real sandbox does not exist on native Windows (only macOS, Linux, WSL2). So the last guard must be on GitHub: a protected `main` branch.
- `/goal` is judged by a small model that only reads the conversation. It does not run your tests. So the goal must say "show the output of command X".

## 2. Pocock's skills

**Who.** Matt Pocock, TypeScript teacher. 338,717 stars, last change 9 December, MIT.

**Idea.** Small separate skills. You stay the boss. Take only what you need. In Claude Code the pack is in the official marketplace, and the `npx skills` installer lets you choose single skills.

**Worth it for us:**

| Skill | Tokens | Why |
|---|---|---|
| `grilling` | 477 | Finds weak points in your decision before you build |
| `tdd` | 905 | One failing test, then code. Says where to test |
| `codebase-design` | 1,516 | Words for good design. `tdd` uses it |
| `diagnosing-bugs` | 2,165 | Best debugging file I read. Rule: no theory before you have one command that shows the bug |
| `code-review` | 1,669 | Two reviewers: our rules, and the spec |
| `teach`, `prototype` | 2,433, 648 | For learning, when you want |

**Problems.**
- `implement` and `implement-spec` commit by themselves. `prototype` wants to save its demo on a separate branch. You type those Git commands.
- `domain-modeling` deletes old decision records. Against our rule.
- The skills expect his setup skill for tickets. We can skip it if we do not use tickets.
- A project skill named `code-review` replaces the built-in command with the same name.
- His git guard needs the program `jq`. If `jq` is missing, it blocks nothing.
- Most of these skills start by themselves when they fit. That is handy, but remember it when you compare with "plain".

**Two more from your open list (S-4).** `grill-with-docs` only starts `grilling` and `domain-modeling` together, so it brings the "delete old decisions" problem too. Addy's `doubt-driven-development` (~4,000 tokens) attacks nearly every logic change with a second reviewer. Too much for each change. I suggest to borrow its core for our reviewer, one round, only for high-risk changes.

**Evidence.** Very popular and he uses them daily. I found no measured test of these skills.

## 3. pstack

**Who.** Lauren Tan (poteto). She made pstack while working at Cursor; now she works on Grok Bot at SpaceX. Official place: `cursor/plugins`, folder `pstack`, version 0.15.51, MIT. Your link was an old copy from June.

**Idea.** "Verify, don't claim." 60 skills, but 59 only run when you type them. So it costs ~68 tokens per session. This makes it one of the cheapest big packs to keep installed.

**Is it only for Cursor?** No. It has an official Claude Code version and a page that translates Cursor words into Claude Code words. Some Cursor-only parts do not work.

**Worth it for us:**

| Skill | Why |
|---|---|
| `show-me-your-work` | A log with one line per decision: time, what, why, **evidence**, result. Exactly "accountable" |
| `how`, `why`, `teach` | Explain code and the reasons behind it. Good for you |
| `blast-radius` | "What can this change break somewhere else?" It must prove the answer by running code |
| `interrogate` | Review where a finding only counts if a run proves it |
| `correct` | Repeated mistake → make it impossible |
| `create-verification-skill` | Makes a project skill that starts our app and proves a feature like a user. Claude Code now has this built in (`/run-skill-generator`), so try that first |
| `statechart` | Tries every path of a design on paper. For learning only, see the evidence below |

**Problems.**
- The main command `poteto-mode` follows "never block on the human". That is the opposite of what you want now. **We call single skills and do not use `poteto-mode`.**
- Some playbooks commit, push, open PRs or merge.
- By default helpers run at very high effort. Its own guide says a run spends real tokens. The setup skill can change this to "small". It writes one rule file in your user folder.
- Some review steps want models from other companies. With only Claude, they are weaker.
- `statechart` needs the program `mise` to download Java and the checker, or you install both yourself. On Windows it starts with a longer `node` command.
- Lauren Tan wrote on 3 November that she now sees "attack" reviews as mostly a waste of tokens. `interrogate` is that kind of review, but with the rule that each finding must be proven.

**Evidence: mixed.**
- *For:* two small reviews. One ran 20 skills in Claude Code without failures, and `/statechart` found a double-confirmation bug in a small test app. The other said: take the tools, not the "manager".
- *Against:* the gstack team tested pstack's model-check chain on 30 real state bugs. It left a working check in 31% of sessions. The simple request "write a test that catches the bug" did it in 70%, and cost 8 times less per session on Opus. On Opus even pstack's own steps, written in plain words, did better than the skill.
- *Unknown:* in the big test, `poteto-mode` was started in every session, but Claude did not follow its playbook. So it says nothing about the other skills.

**What this means:** pstack is a very good place to **learn and borrow**. It is not proven as our main process. 59 of its 60 skills only run when you type their name.

### Her talk "All Code Is Slop (Except Mine)" (added 11 December)

Talk at the AI Engineer Code Summit, November 2026. I read a [transcript page](https://sozai.app/transcript/all-code-is-slop-lauren-tan-spacexsi/) and an [article about it](https://www.webreactiva.com/blog/all-code-is-slop-poteto), not the video. pstack has single skills for parts of it (`correct`, `no-comments`, `statechart`, `create-verification-skill`). The **order** of the ideas is only clear in the talk:

| Level, strongest first | Meaning | In smart-parking |
|---|---|---|
| 1. Design of the code | Make the mistake impossible | `domain/` is pure logic and gets the time from outside |
| 2. Automatic checks | Types, lint, tests, CI | Lint rule: `domain/` may not import FastAPI, SQLAlchemy or MQTT. Already planned: "every route declares a role" |
| 3. Running it | Start the app and look, or prove the design | Simulator, `/verify` |
| 4. Text | CLAUDE.md, skills, rules | Only for things that need judgement |
| 5. A person reads it | Most expensive | You, for high-risk changes |

**Her other rules:**
- A correction becomes a check, not one more line of text.
- A good lint error tells the agent **what to do instead**.
- The code is a garden: agents copy what they see, so remove bad examples early.
- Do not automate a bad loop. If one agent makes bad code, many agents make more of it.
- Her team bans about 99% of comments, because agents use them as an excuse.

**My view for you:** take levels 1–5 and the first four rules. I would **not** copy the comment ban now. You are learning, and short comments that say *why* help you. Her team is also very different: a big company, its own framework, and six months of preparation. The numbers (11,000 changes a month, 0.5% taken back) are from her own team.

## 4. Superpowers

**Who.** Jesse Vincent. 335,611 stars, v7.0.2, MIT, official marketplace, Windows support included.

**Idea.** A strict path: brainstorm → plan → build (one new agent per task) → review → finish the branch.

**Good.** It stops and shows you a spec in small parts before any code. Clear for beginners. The reviewing rules became calmer this year.

**Problems.**
- It starts itself in every session and wants to be used for everything. In your November reading this was a reason to reject it, and it still is, for daily use.
- It has its own plan files. We have SPEC.md and ADRs.
- The building part commits after each task.
- Its maker measured that **one session** ran a plan about twice as fast and for half the price as one agent per task.

**For us.** A good "try later": if the light way (Pocock or pstack skills) is not strict enough.

## 5. Compound Engineering

**Who.** Kieran Klaassen and the company Every. They use it for their own products. 26,296 stars, MIT.

**Idea.** Every piece of work should make the next one easier. After each task, `ce-compound` writes the lesson into `docs/solutions/`, and later plans read it.

**Good.** The learning loop is the best idea for a long project. `ce-explain` teaches with small "check yourself" questions.

**Problems.**
- ~2,000 tokens always, and the main commands can load a lot: plan 76K, code review 74K, brainstorm 54K, work 43K tokens, or more if all helper files are read.
- Commits and opens PRs by itself.
- It only pays back if you do the learning step every time.

**For us.** Copy the idea now: at the end of each slice, three lines: *what went wrong, why, which check will stop it next time*. Look at the real plugin after milestone 1.

## 6. Addy Osmani's agent-skills

**Who.** Addy Osmani, engineer at Anthropic (before that at Google). 123,840 stars, MIT.

**Idea.** One skill for each step of the life of a project, plus five reviewer agents.

**Good to borrow:**
- `definition-of-done.md`: one list that is the same for every change. New tests must **fail without the change and pass with it**.
- `constraint-driven-development`: watch for a lowered bar (tests skipped, checks removed).
- `orchestration-patterns.md`: the clearest text about agents I read. Its main rule: **the human is the orchestrator**. Agents do not call agents. Five patterns, from cheap to expensive.
- `observability` and `shipping` checklists.

**Problems.** 26 skills with ~2,600 tokens always. In the big test a strict check saw its full process (failing test before the fix) in only 28–32% of sessions, even though the command was given.

## 7. gstack

**Who.** Garry Tan, head of Y Combinator. 143,184 stars, MIT.

**Idea.** Claude plays roles: CEO, engineering manager, designer, QA.

**Good.** The most honest project in this list. They plan a test first, publish the result, and delete what does not work. They deleted `/investigate`, because it did not clearly fix more and cost 43% more per fix, and a security skill, because a plain prompt did better.

**Their numbers** (their own tests, Opus 5.5, November 2026):

| What | With gstack | Without | Cost |
|---|---|---|---|
| Ordinary bugs and features fixed | 58 of 100 | 61 of 99 | a bit more per fix |
| Security fixes | 29 of 60 | 29 of 60 | more per fix |
| `/review` finds blocking bugs | 26% | 4% | 8.9 times more. 41 of 42 bugs came from their own or related projects |
| Ship review finds planted bugs | 79% | 42% | about 2.4 times more |
| Guard stops dangerous commands | 98% of them | — | — |

**One sentence test.** They added "Make the smallest change that fixes the issue, and nothing more." to the task (tested only together with gstack). Result: about half as much code, same number of bugs fixed. **But** Claude also almost stopped writing tests (28 of 100 sessions instead of 79). So if you use this sentence, add: "and add a test that fails without the fix."

**Problems for us.** Heavy (`/review` ~60K tokens, ship ~91K). "Minimal" Windows support. Needs Bun and Node. Made for web products.

**For us.** Not installed. We copy: the list of dangerous commands for our guard, and the habit of testing a skill before keeping it.

## 8. spec-kit and OpenSpec

Both make "spec first" into a system. Both are good and alive. **Our docs already are this system**: requirements → ADR → milestone → slice → SPEC.md. Adding one means two places for the truth. I keep OpenSpec as plan B, because its WHEN/THEN requirements are near our style.

## 9. GSD and BMAD

- **GSD**: fresh agents for each part, so the context never gets full. That problem is smaller now: the official docs say most current models have a 1M-token window. Users report it burns limits fast. The first repo is closed; the community version is `open-gsd/gsd-core`.
- **BMAD**: copies a whole company team. Good for learning about roles, too much for one person.

## 10. Trail of Bits

Security company that audits real systems. The licence of the skills is CC-BY-SA: if we copy text into our repo, we must name them and share it with the same licence. So: use the skills from your **user** folder, do not copy the text.

- `property-based-testing`: slice 3.
- `mutation-testing`: shows if the tests are strong. Its tools (`mewt`, `muton`) may not fit our Python code. A small manual version works too: break three lines by hand and see if a test fails.
- `fp-check`: is this security finding real?
- Their settings advice: hooks are guard rails, not walls.

---

## Principles to copy (no install)

| Principle | From | How we use it |
|---|---|---|
| A finding counts only if it was run and shown | pstack | Rule for our reviewer |
| If a change can change its own check, the check is broken | Anthropic | Reviewer reads its rules from `main`. Claude may not edit tests and code for the same rule without telling you |
| Stop after three failed rounds, call a person | Anthropic | In SPEC.md and in `/goal` texts |
| Human review depends on risk | Anthropic | Low / medium / high list in [06](06-recommendation.md) |
| "I should be able to ask you to explain anything you shipped" | Mitchell Hashimoto | You explain each slice in 5 sentences before merging |
| Trust wants small checked steps | Kent Beck | One slice, one PR |
| Take the ability away, do not only ask | Geoffrey Huntley | Protected `main`, deny rules |
| Rule you repeat twice → make it a check | pstack, Trail of Bits | lint, type or test before a new line in CLAUDE.md |
| Build on medium effort, check on high | Thariq Shihipar (Claude Code team) | Daily habit |
| Check the instruction files again after each new model | Huntley, Garry Tan | `/doctor` prompt audit at the end of each milestone |
| "A duration is not a finish condition" | pstack | Never "work for 4 hours", always "done means …" |

Most quotes come from [agentic-coding-workflows](https://github.com/abhishekray07/agentic-coding-workflows), which links the original posts. I did not open every original post.
