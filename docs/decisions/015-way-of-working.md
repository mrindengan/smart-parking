# ADR-015 — Way of working after slices 1 to 3

**Status:** ACCEPTED — 30 Dec 2026 (provisional: Matthew judges it by using it; a later ADR replaces what does not hold up)
**Date:** 30 Dec 2026
**Deciders:** Matthew (decision), Claude (counting, options and recommendations)
**Amends:** ADR-013 (A2 to A4, A7, D2 to D4, D7, E2; the table below says what changes)
**Related:** `docs/process/lessons.md` (the log that was counted), `docs/process/workflow.md` §2a to §2c, `docs/specs/m1-03-state-machine/SPEC.md` §12

## The problem, as a story

After slice 3 all tests were green. Then Claude asked Matthew what should happen when Ani parks but forgets to scan. Matthew said: "she came". The system said `missed`. No test, no planted mistake and no made-up story could have found that. Other habits, like explaining a slice in five sentences, found nothing in three slices. So we counted what each habit found, and decided what stays.

## What the logs of slices 1 to 3 show

| Habit | What it found |
|---|---|
| A fresh agent attacks the SPEC before we build | 51 findings, 11 of them blocking |
| A fresh reviewer after the build | 28 findings in three first rounds |
| A second round, only on the fixes | done twice, and both times a mistake in a fix |
| Running the slice by hand | 8 problems, for example a dead connection after a Postgres restart |
| Three situations: "what would you want to happen?" | asked once; 3 out of 3 showed a wish that the rules did not know |
| Planted mistakes | 13 missing stories and one useless piece of code in slice 3 |
| Made-up stories | no broken rule in more than 60,000; *reading* some of them found rule R44 |
| Trying a new tool before using it | twice a package that Windows blocks, before any code was written |
| Explaining the slice in five sentences | nothing written down |
| Three predictions before the review | none were made; it felt like a test |
| The test guard | no real case yet, only our own trials; it needed three repairs |

Two limits of this count. The log cannot show what a rule quietly prevented. And the number of surprises per slice did not fall (8, 12, 12): it shows how hard we look, not how well we plan.

## Decisions

### 1. Matthew judges how it works and how it behaves in real life
In every slice, four things:
1. **Approve the examples** in the SPEC, before anything is built.
2. **Follow one real event through the slice.** Claude tells it as a story with a small picture: a car arrives, what happens next, which part does which job, why that part exists, and what a driver or staff notice when it fails. Code is shown only when it helps, or when Matthew asks.
3. **Answer three situations:** somebody forgets something, somebody presses the wrong thing, somebody nobody expected. Matthew says what should happen; only then Claude shows what the system does. Matthew may add situations.
4. **Look at the list of files** just before the commit. Claude points out every file that the SPEC does not name.

After the review Claude shows the most serious finding in a few lines: which question led to it, and what was wrong. There is no test and no quiz.

**Trying it by hand:** until there is something to click, Claude does this in the terminal and shows the real output: one normal case, one wrong input, one restart or wrong setting. As soon as there is a screen or a working prototype, Matthew tries every slice there.

### 2. Claude does the technical checks, and the risk decides how many
| Slice | Planted mistakes | Made-up stories |
|---|---|---|
| 4 sensor messages | for clocks, late messages and double messages | one new question: does reading one day back give the same sign as reading everything? |
| 5 login, 6 bookings, 7 check-in and staff | for every rule | the ones we have |
| 8 to 11 | one or two, to see a test turn red | the ones we have |

- One planted mistake for each "and", "or" and "unless" in a rule. Only the ones that no test caught go into the log.
- When a bay rule changes, Claude also reads about ten made-up stories.
- A new migration gets a second look in a fresh session, by trying rows that should be refused. In slice 2 this found two cases that nobody had named.

### 3. The review
- **The reviewer looks again after every review that led to fixes**, and looks only at those fixes. Every fix gets a failing test first, and a planted mistake. At most three rounds.
- This holds for every slice until 3 January 2027, while the usage limit is doubled. Then Matthew decides: for everything, or only for high-risk parts (bay rules, login, database structure, CI, guards).
- **One trial in slice 4: two different reviewers.** Ours checks against the SPEC. The second does not get the SPEC and asks only "what goes wrong here in real life?". For this we use the built-in `/code-review`; if our settings block it, our own reviewer gets that question. Claude checks every finding, and Matthew gets one list. If the second one finds at least one real mistake that the first missed, we repeat it in the next high-risk slice. If not, it goes.

### 4. A mistake that comes back
"Twice = a check" stays, with two changes. First ask whether the mistake does harm; if something already stops it safely, build nothing. And a sentence in `CLAUDE.md` does not count as a check. A harmless mistake that happens a third time and costs real time goes to Matthew.

### 5. Git
Matthew keeps typing every Git command, one per message. The routine is six commands: new branch, add, commit, push, open the pull request, merge (the merge command also cleans up). No `/ship`.

### 6. Prepared for changes, big and small
Whether a rule is *fair* is judged with the finished system, in a real scenario. Until there is a screen, Matthew sees the behaviour only through what Claude tells. That is why every decision is provisional, also the accepted ones, and why we expect big and small changes. Until then:
- wishes from the three situations are written down for that moment; they do not have to be settled during the build;
- a change stays cheap: every rule and number in one place, a test for each rule, a new ADR instead of a rewritten one;
- we build no switches or options that nobody asked for;
- **we save the raw facts** (readings, times, silences), because a day that was not saved can never be played again with other rules.

### 7. What stays as it is
- **Planning:** questions first, then examples, then the attack on the SPEC. The reasoning order is: the need, what production teams do and why, the fit for this project.
- **The first proof in every SPEC:** try each new tool or package before writing code.
- **Checks that run by themselves:** the ruff rules, the reason next to every switched-off warning, the test guard and the "up to date" rule on `main`. None of them got in the way. The test guard is not extended until something real slips past it.
- **Log:** three lessons lines per slice, every surprise with its label, and `/usage` at the start *and* the end of a session.

## What changes in ADR-013

| Part | Was | Now |
|---|---|---|
| A2 | Matthew explains the change in five sentences; types Git in slices 1 to 3 | decision 1; keeps typing Git |
| A3 | for high risk, Matthew reads every line, and again on another day | decisions 1 and 2; the second look at a migration stays, by Claude |
| A4 | build slice 3 twice, plain and with borrowed skills | dropped, not done |
| A7 | dev container from slice 3 | before slice 6, when `/goal` lets Claude work longer alone |
| D3 | at most three review rounds | the same, and a second round after fixes is now normal |
| D4 | a model per slice, compared in slice 3 | no comparison was possible (start numbers were missing). The strongest model until 3 January, then Matthew decides again |
| D7 | two reviewers in slice 3; two builders in slice 4 | two reviewers in slice 4; two builders wait until after that trial, because we try one new thing per slice |
| E2 | borrowed `code-review` skill; Trail of Bits skill with Hypothesis; `ccusage` | not needed: the built-in review, our own story maker (Windows blocks Hypothesis), `/usage` |

Everything else in ADR-013 stays.

## What this costs, and what we do about it

| Downside | What limits it | Sign that it was wrong |
|---|---|---|
| Nobody checks whether Matthew can explain a slice | the walk through one real event tells it each time | Matthew wants to show the project to somebody and cannot tell its story |
| Claude chooses the situations and has blind spots | Matthew may add situations; the second reviewer asks about real life too | two slices in a row where the situations show nothing new |
| Until there is a screen, Matthew sees behaviour only through what Claude tells | Claude shows real output; the reviewer checks it separately | the first prototype surprises Matthew on something an earlier slice had called done |
| Matthew sees less code | the most serious finding is shown each time; any line on request | a mistake reaches `main` that was visible in the code |
| More review rounds cost usage and time (the second round of slice 3: about 207,000 tokens) | it looks only at the fixes; decided again on 3 January | three second rounds in a row find nothing real |
| A planted mistake cannot show that a rule is unfair | the situations do that | two slices in a row where every planted mistake is caught at once: then a few are enough |
| Our story maker is 300 lines of our own code | only one new question for it, in slice 4 | it needs another repair and still finds nothing |
| A mistake we call harmless may not be | it is still logged | it reaches `main`, or costs more than an hour |
| Pasting Git commands is not a check, and it breaks the flow | the list of files before the commit | finished work waits a day for the commands, or it annoys Matthew |

**Checkpoint for everything here: after slice 6.** Earlier when a sign shows up.

## Rejected options
- **Keep the five sentences and the predictions:** they found nothing and felt like a test.
- **A practice round with a hidden planted mistake:** that is a test too.
- **Matthew runs every slice by hand in the terminal:** it shows that a program answers, not what a driver sees.
- **A second review round only for high-risk fixes:** this was Claude's advice; Matthew wants it for everything while the limit is doubled.
- **Claude does add, commit and push:** it saves about four minutes per pull request, but the Git guard would have to be loosened.
- **The built-in `/ship`:** it also reviews, fixes and watches the pull request by itself, far more than we need.
- **More tools against small repeated mistakes:** the guard already stops them, and they did no harm.

## Open
- **What is the first thing Matthew can click, and when?** In the plan that is the driver app in milestone 2, after eight more slices. To discuss when slice 4 is planned: a simple page with the four bays, earlier.
- The two-reviewer trial may be blocked in part by our own settings. We see it in slice 4.
