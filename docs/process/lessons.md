# Lessons and checks log

The rules are in [`workflow.md`](workflow.md) §2b and §2c. Short lines only; newest at the bottom.

## Lessons lines

Three per slice, plus one for every surprise during the build. Label: **spec gap**, **mistake** or **preference**.

| Date | Slice | Label | What happened, and what we do next time |
|---|---|---|---|
| 22 Dec 2026 | M1-01 | lesson 1 of 3 | Test first showed us something we did not expect: writing the code-rule tests before the settings showed that ruff 0.17's defaults are far wider than the SPEC assumed. Next time a failing test, not a belief, tells us what a tool does. |
| 22 Dec 2026 | M1-01 | lesson 2 of 3 | The by-hand rows worked best when Matthew ran one command and pasted the output, and Claude read the logs next to it (the port error on Windows said "forbidden", not "in use"; `docker compose ps` and `netstat` showed the real cause). Next time: one command per message, ask for the pasted output. |
| 22 Dec 2026 | M1-01 | lesson 3 of 3 | The reviewer found three things that tests and ruff could not (a way around our own rule C6, a test pattern that skips startup code, a "done" mark set too early). Matthew found two the reviewer could not (a rule that did not act in the real panel, a redirect found by running the app). Both views are needed; reviewing the behaviour by running it is not optional. |
| 20 Dec 2026 | M1-01 | spec gap | SPEC assumed ruff's default rules are E4, E7, E9 and F. In ruff 0.17.8 hundreds are on by default (BLE001, S110, E722, RUF100 among them), and `datetime.utcnow()` also fires DTZ003. Effect: C1 expects `{TID251, DTZ003}` for that one case; C2 checks "no TID251", as the SPEC words it; C3 tests would pass even without our settings. Next time: run `ruff check --show-settings` before a SPEC talks about defaults. |
| 20 Dec 2026 | M1-01 | mistake | The first `docker-compose.yml` was invalid YAML: the password error message had a `: ` inside an unquoted value. Found by `docker compose config`, fixed by quoting. Next time: run `docker compose config` after every edit to the file. |
| 21 Dec 2026 | M1-01 | spec gap | SPEC did not say what `/healthz/` (slash at the end) does. FastAPI answers 307 and redirects. Matthew chose "later" (provisional): `docs/edge-cases.md` EC-18; checkpoint: the hosting decision in M5. |
| 22 Dec 2026 | M1-01 | spec gap | Reviewer: the C6 test matched only the exact text `noqa` and `type: ignore`, so `# NOQA` or `# type:ignore` got through while ruff and Pyright accept them. Matthew chose "this slice": SPEC §4 changed, test first (it failed, 1 of 5 spellings found), then a case-insensitive pattern. The stricter scan also caught our own comment on its first run. |
| 22 Dec 2026 | M1-01 | spec gap | Reviewer: `TestClient(create_app())` without `with` never runs the app's startup code, and later slices copy this file (slice 2 adds the startup code). Matthew chose "this slice": a `client` fixture that uses `with`. No test could fail first (no startup code exists yet); a throwaway probe showed the difference (False without, True with). |
| 21 Dec 2026 | M1-01 | spec gap | SPEC §9 "ask rule": editing `backend/docker-compose.yml` did not ask, and `uv add` did not ask either, while the panel was in Accept edits mode (S4-1 said it starts in Manual; this session started in Accept edits). Cause not found. In Manual mode every edit asks anyway, so the test proves nothing there. **Open** (Matthew, 21 Dec): a later session tries the rule forms in a throwaway folder, in Accept edits mode. Next time: read the mode label before any rule proof. |
| 20–22 Dec 2026 | M1-01 | mistake | Claude wrote Bash commands that the Git guard blocked three times in total: `git fetch` (a real Git command), and two `echo` lines that contained Git words (S4-2, first seen 18 Dec). Seen twice or more, so it earns a check; a proposal is waiting for Matthew's decision (see "Checks added"). |
| 22 Dec 2026 | M1-01 | spec gap | SPEC §9 "test guard" proof, after the merge: the guard stopped Claude when an `assert` line was weakened, but did **not** notice when an expected answer in the table of cases was changed (`(True, False, "degraded")` to `"ok"`). It checks only lines with `assert`, `pytest.raises` and `def test_`; our test pattern keeps the expected answers in data. **Open:** Matthew decides whether the guard should also watch data tables (the guard's own comment calls its definition provisional; editing `.claude/hooks/` asks first). Until then the reviewer and `git diff main -- backend/tests` are the check for table changes. |
| 22 Dec 2026 | M1-01 (after the merge) | note | **Workflow check** against the latest Claude Code docs and blog (Matthew asked): our workflow holds up (spec first, tests before code, a short `CLAUDE.md`, one fresh reviewer round, hard rules in hooks and CI). Eight points to reconsider, BP-1 to BP-8, in a private digest. **A likely explanation of the ask-rule gap above (not proved):** a rule path that starts with `./` is relative to the session's *current folder*, while a bare name matches at any depth. Our deny rule `Read(.env)` is bare and worked; our ask rules start with `./`, and the session's folder switched between the repo root and `backend/`. Next time: prove an ask rule in Accept edits mode, from both folders, before relying on it. |
| 22 Dec 2026 | M1-02 (planning) | preference | Matthew: "it is already planned" is never a reason, and "easier" or "better for learning" are not main reasons. Order: the need → what production teams do and why → the fit for this project's users and usage. Learning may only break a tie, labelled as such. Applied at once: one recommendation changed (migration 001 gets only milestone 1 columns) and one gained a production argument for the other option (laptop and CI can drift, fixed by a version test). Now in `CLAUDE.md` (working style). |
| 24 Dec 2026 | M1-02 | lesson 1 of 3 | Planting a mistake showed how thin the guard can be: of 104 rule tests, exactly one caught "active bookings no longer block". Next time: break the most important rule on purpose during review and count what goes red. |
| 24 Dec 2026 | M1-02 | lesson 2 of 3 | Running it by hand found what the tests did not (a dead connection after a Postgres restart, a wrong password). Next time: the by-hand rows include a restart and a wrong setting. |
| 24 Dec 2026 | M1-02 | lesson 3 of 3 | The reviewer found 10 things, mostly by asking what a check does **not** catch, what happens at the same moment, and whether the running thing is the current code. Next time: use those three questions for the prediction. |
| 24 Dec 2026 | M1-02 | spec gap | Smart App Control blocked the unsigned library inside `psycopg[binary]`; the driver silently used PostgreSQL's library instead and Windows showed a pop-up. Chosen: the user variable `PSYCOPG_IMPL=python` on the laptop. |
| 24 Dec 2026 | M1-02 | spec gap | After a Postgres restart the first `/healthz` said `db: false`. Added A8: `pool_pre_ping`, test first. |
| 24 Dec 2026 | M1-02 | spec gap | A wrong password failed with the "Postgres is not reachable" message. Added the password sentence to T1. |
| 24 Dec 2026 | M1-02 | spec gap | The local-only guard read the host but not the settings after `?` or `PGHOSTADDR`, so it could accept an address that connects elsewhere. Now both are refused. |
| 24 Dec 2026 | M1-02 | spec gap | "The second booking waits and is refused" was seen once and written as a rule. 300 races showed a deadlock error now and then. Next time: a claim about two things at once needs many runs, not one. |
| 24 Dec 2026 | M1-02 | spec gap | The database accepted the same email in other capitals and an empty plate; a second seed did not restore switched-off or deleted test rows. All fixed before 001 was frozen. |
| 24 Dec 2026 | M1-02 | mistake | A shared test setup forced 7 tests that need no database to use Postgres. |
| 24 Dec 2026 | M1-02 | mistake | The one-line "not reachable" message was printed under a long driver traceback; the by-hand check searched for the message only and did not see it. Next time: read the whole output. |
| 24 Dec 2026 | M1-02 | mistake | The test guard missed constants written as `A, B = ...` (reviewer). Fixed with a guard test. |
| 24 Dec 2026 | M1-02 | mistake | Claude ran the guard from `backend/` and got a false alarm; it runs from the repo root. |
| 24 Dec 2026 | M1-02 | mistake | A `/context` output pasted twice inflated the P3 measurement by about 4.7k. |
| 24 Dec 2026 | M1-02 | note | One `pytest` run hung for more than 120 s and was stopped. Not seen again, cause unknown. If it recurs, investigate before anything else. |
| 24 Dec 2026 | M1-02 | preference | Matthew knows the concept but not the link to the syntax. Show the line, then the same line with the values filled in. |
| 25 Dec 2026 | M1-02 | note | **Exception to SPEC §8** (Matthew's choice): the second read of migration 001 was not on a really different day. It began on 24 Dec at 23:51, nine hours after 001 was written, and ended after midnight in the same sitting. It covered every table and the two lines changed after the review. Signal that this was wrong: a mistake in 001 that a rested reader would have seen. |
| 25 Dec 2026 | M1-02 | spec gap | The second read, done by trying rows on the real database, found two cases that no document named: a plate with dots counts as another car, and a driver can book with someone else's car. Both go to slice 6 (SPEC §11, items 11 and 12). Next time: for every rule, also try a row that should be refused but is not on the list. |
| 25 Dec 2026 | M1-02 (after the merge) | note | T2 and T3 were proved with pull request #9 (closed, never merged): the `backend` check was red when a test was weakened, and green after the label `test-change-approved` was added. |
| 26 Dec 2026 | M1-02 (after the merge) | mistake | The test guard missed a repeated line: one of two equal `assert` lines could be weakened unseen (SPEC §11, item 13). Cause: it looked for the text anywhere in the file → fixed in `test-guard.sh`, `check_file`. It was the third hole in this guard; each time we had tested only the examples we thought of. Removing all 118 guarded lines one at a time showed all 15 misses in one run. Next time: test a guard by breaking everything it guards, not by examples. |
| 26 Dec 2026 | M1-02 (after the merge) | mistake | Claude's first repair compared the check lines in order over the whole file. The reviewer showed that a new test with the same line, placed directly below the weakened one, still hid it (Claude had tried only the end of the file), and that a missing `diff` let everything pass. The second repair, per test, gave false alarms for a new test above a decorator or a table (second review). Both fixed, tests first. Next time: try a change at every place in the real tests, both one that must be red and one that must stay green, and let the reviewer look at every change to a guard. |
| 29 Dec 2026 | M1-03 | spec gap | Smart App Control blocked the compiled file inside `hypothesis`, and then no test at all could start, because pytest loads it by itself. Found in the first step, before any code. Matthew chose the safest way: no package, our own small story maker (SPEC m1-03 §5). Next time: the safety check before a package also asks "does it contain compiled files?", because an unsigned one can be blocked on this laptop. |
| 29 Dec 2026 | M1-03 | spec gap | H4 ("a booking with a scan is never missed") contradicted R5 for a driver who scans just after her booking was missed. Found by walking a second time through the rows, after Claude had already said that nothing was in the way. Matthew decided: missed is final (R41). Next time: before "nothing blocks the build", test every "always" and "never" sentence against the rows. |
| 29 Dec 2026 | M1-03 | spec gap | H3 did not hold when somebody looks between two saved readings that arrive after a silence. H3 is more exact now, and slice 4 must wait until all saved readings are in (SPEC m1-03 §11, item 2). |
| 29 Dec 2026 | M1-03 | spec gap | Playing a story by hand showed a false "wrong bay" alert: Cici scans Ani's code by mistake, and after Ani's check-out the sign blamed Cici. New rule R43. Next time: after a new rule, also play what happens **after** the story ends. |
| 29 Dec 2026 | M1-03 | spec gap | Reading made-up stories showed "Ani overstays" for a stranger who came after her booking had ended. None of the four "always true" rules was broken: the computer made the story, but reading it showed that the answer was odd. New rule R44. Next time: also read some of the random stories, not only their result. |
| 29 Dec 2026 | M1-03 | note | A test that passes at once proves nothing yet. In steps 6 to 9 mistakes were planted right after each step: 13 stories were missing, and one piece of code did nothing (removed). At the end all 49 mistakes (50 with R45, added after the review) were caught. Next time: plant mistakes per step, not only at the end. |
| 29 Dec 2026 | M1-03 | spec gap | Asked "what would you want to happen?" about a driver who parks but forgets to scan, Matthew said "she came"; the system said `missed`. All tests were green, because they only check that the rule is followed, not that it is fair. Goes to slice 6 and milestone 2 (FR-RES-04, FR-CHK-07). Next time: ask for the wish first, show the answer after. |
| 29 Dec 2026 | M1-03 | spec gap | The same question about staff who press the wrong bay: the sign turned amber over Ani's car, and she had to scan again for a mistake that was not hers. Matthew wants staff to be asked first (slice 7, FR-OPS-04). Next time: for every button, also play the wrong press. |
| 29 Dec 2026 | M1-03 | spec gap | And about a stranger in Ani's bay during lunch: Matthew wants staff there immediately and another bay for Ani. An immediate alert would fire for every normal arrival, so the app asks Ani first (milestone 2, EC-26). Next time: when a rule has to wait because the system does not know something, ask who does know. |
| 30 Dec 2026 | M1-03 | mistake | The reviewer found a green sign over a car: staff set `free`, and a driver who booked another bay parks there and scans. Cause: only scans for this bay ended the staff sign, although the SPEC says "any QR scan" → fixed in `_sign_ends_at`. No made-up story could find it, because the rule "never green over a car" (H1) leaves out staff signs. Next time: for every "always true" rule, ask what it leaves out, and test that part by hand. |
| 30 Dec 2026 | M1-03 | mistake | The reviewer found that a scan after "park now" did not count when an earlier booking of the bay had been cancelled or checked out by mistake. Cause: the rule asked only about the bay being emptied, not about who parked first → fixed in `_counts` (R35). Next time: play each "park now" story again with a cancelled booking before it. |
| 30 Dec 2026 | M1-03 | spec gap | A restarted sensor that says "car" left a staff `free` green. Matthew decided: red (R45, SPEC §12 Q13). Next time: for every sign, ask what a restart of the sensor means. |
| 30 Dec 2026 | M1-03 | note | Five rules had a planted mistake that was caught, and still a second way to break them that no test saw. One mistake per rule is too few for a rule with two halves. Next time: one planted mistake for each "and", "or" and "unless" in the rule. |
| 30 Dec 2026 | M1-03 | note | Fresh runs of made-up stories failed twice, but no rule was broken: two tests of the story maker itself are true only for the usual 500 stories. They now always use those. It also showed that "stays too long" is rare in the made-up stories (3 of 500), so that rule rests mainly on the hand-written ones. Next time: keep the whole output of a long run, not only its last line. |
| 30 Dec 2026 | M1-03 | mistake | The second review found that Claude's fix after the first one went too far: with "park now" and a tap from home, Dewi took over Ani's car after Ani's check-out. Cause: the new reason "she parked first" also trusted a tap → fixed in `_counts` (R35, Matthew decided Q14). It also found five ways to break the fixes that no test noticed. Next time: a fix after a review gets its own review and its own planted mistakes. |
| 30 Dec 2026 | M1-03 | lesson 1 of 3 | Asking "what would you want to happen?" before showing the answer found three gaps that all tests had missed. Tests show that a rule is followed, not that it is fair. Next time: three such situations per slice, before the code is finished. |
| 30 Dec 2026 | M1-03 | lesson 2 of 3 | Every kind of check found something else: playing and reading stories found R43 and R44, planted mistakes found 13 missing stories, the reviewer found a wrong green sign. None could replace another. Next time: keep all of them for a high-risk slice; a low-risk slice needs fewer. |
| 30 Dec 2026 | M1-03 | lesson 3 of 3 | Explaining the slice in five sentences and predicting findings did not work for Matthew: it felt like a test. Describing a situation did work. Next time: propose this change to `workflow.md` §2c at the slice 3 review (N-7). |
| 30 Dec 2026 | review of slices 1 to 3 | note | We counted this log and kept what found real problems (ADR-015). The number of surprises did not fall from slice to slice (8, 12, 12): it shows how hard we look, not how well we plan. |
| 30 Dec 2026 | review of slices 1 to 3 | preference | Matthew: testing in a terminal does not help; a screen or a prototype will. Reviewing is about how the system works and how it behaves in real life. Every decision stays provisional, because until there is a screen Matthew sees the behaviour only through what Claude tells. |

## Checks added ("twice = a check")

Since ADR-015: a check only when the mistake does harm; a sentence in a rule file is not a check. Seen twice and left alone: Git words in a Bash command (the guard stops them), Windows blocking part of a package (the first proof in every SPEC catches it), only part of a long output read (no program can catch it). **Still to do in slice 4:** the test guard started from the wrong folder gives a false alarm (24 and 30 Dec).

| Date | Mistake seen twice | Check added (ruff setting, test or rule line) |
|---|---|---|
| 22 Dec 2026 | Claude wrote a Bash command whose text the Git guard blocks (S4-2, S1-3; three times in slice 1) | **Added:** one line in `CLAUDE.md` (Git section): "Never put Git command text in a Bash command, not even inside `echo`: the Git guard blocks it. Write notes with the Write tool." (Matthew asked Claude to handle the waiting items, 22 Dec.) No program check is possible: the guard itself is the check, and this line prevents the wasted attempt |
| 24 Dec 2026 | The test guard did not see a changed expected answer (M1-01: in a table; M1-02: in `A, B = ...`) | **Added:** guard test "one of two constants on a line" in `.claude/hooks/test-test-guard.sh` |
| 26 Dec 2026 | The test guard had a hole for the third time (repeated lines) | **Added:** fifteen guard tests ("twice: …", the message, a missing program) in `.claude/hooks/test-test-guard.sh` |

## Planted mistakes of slice 3

29 Dec 2026, SPEC m1-03 §9 (P2, P3); all planted again on 30 Dec after the review, with R45. For every rule one mistake was planted in a copy of `state_machine.py`, one at a time. **All 50 were caught, each by a story of that same rule** in `backend/tests/unit/test_state_machine.py`; most of them by stories of other rules too. The real file had the same checksum before and after.

**What we learned:** five rules hang on a single story (R23, R28, R32, R37, R39): keep those rows. "Off by one moment" mistakes (R2, R9, R10, R11) are caught only because the stories look exactly at the limit and one second before it. Two extra looks in the walk (the start of a silence, the opening of the window) never change an answer; they stay, so that the list of moments is easy to check.

**Planted by Matthew himself:** one condition in `_scans_at_the_bay` was switched off with a `#`, so that a tap ("I'm here") keeps the bay like a scan. Two of 271 tests turned red: the stories of R18 and R34, the only two rules about a tap. After the undo all 271 were green again and the checksum was the same.

**20,000 fresh random stories (P4), once, by hand:** H1 to H4 held in every story. The run did find a weakness in our own story maker: a failing story with `silent` and `back` could not be made shorter, because the two lines must go together. It now also tries to leave out two lines at once.

| Rule | Planted mistake |
|---|---|
| R1 | an unknown car shows green |
| R2 | the window opens a moment later |
| R3 | a scan before the car does not count |
| R4 | her 10 minutes do not wait for her car |
| R5 | park now: the 10 minutes run from the start |
| R6 | a scan after the 10 minutes does not count |
| R7 | wrong bay: staff hear nothing |
| R8 | after she left, the bay is not kept |
| R9 | overstay starts a moment later |
| R10 | silent starts a moment later |
| R11 | 30 seconds is still a blink |
| R12 | the next driver's scan always counts |
| R13 | a power cut cancels her scan |
| R14 | the sensor wins from staff |
| R15 | a repeated car counts as arriving |
| R16 | staff hear about the stranger at the start |
| R17 | a scan without a car: staff hear nothing |
| R18 | a tap keeps the bay too |
| R19 | her 10 minutes run while staff close the bay |
| R20 | blue wins from a red staff sign |
| R21 | staff free stays green while silent |
| R22 | her check-in counts after check-out |
| R23 | Cici's scan wins at once |
| R24 | red turns amber over a car |
| R25 | a scan is worth nothing after an hour |
| R26 | missed is decided while silent |
| R27 | her 10 minutes run while a stranger blocks the bay |
| R28 | a staff check-in is like any other |
| R29 | the bay was emptied, but that is ignored |
| R30 | a cancelled booking goes on |
| R31 | a bay nobody ever heard from is green |
| R32 | Ani's second scan does not protect her |
| R33 | Ani's old scan still blocks Budi |
| R34 | her scan does not end staff free |
| R35 | park now over her own car: alert at once |
| R36 | every blink is a new car |
| R37 | a scan in an empty bay sticks to the next car |
| R38 | only the last moment is looked at |
| R39 | a late reading counts from its arrival |
| R40 | one number is written into the code |
| R41 | a late scan brings a missed booking back |
| R42 | a scan before the window counts |
| R43 | Cici's scan counts after Ani's check-out |
| R44 | a car after her booking is still hers |
| R45 | a restarted sensor is not news |
| E1 | every alert is sent at every look |
| E2 | a blink ends the alert |
| E3 | changed is said at every look |
| E4 | the first look says nothing changed |
| E5 | a new booking or overstay is not a change |

## Review comparison

The predictions stopped after slice 3 (ADR-015). From slice 4: what the reviewer found, what only the second reviewer found, and what the three situations showed.

| Date | Slice | My three predictions | Reviewer saw, I missed | I saw, reviewer missed |
|---|---|---|---|---|
| 22 Dec 2026 | M1-01 | "I don't know what to look for in syntax, resource use or latency. I judge by running the app." (Matthew) | A way around rule C6 (spelling); the test pattern that skips startup code; the "done" mark set too early; `/docs`, `/redoc`, `/openapi.json` are public; the checkout token stays on disk; Compose has no project name | The ask rules did not act in Accept edits mode; the `/healthz/` redirect (the reviewer mentioned it only as a side note after probing); the real Docker and port behaviour (the reviewer could not run Docker); the two action hashes (the reviewer could not check them) |
| 24 Dec 2026 | M1-02 | "I had no idea." (Matthew) | Deadlock instead of refusal; guard misses `A, B = ...`; C6 spellings; U3 misses `engine.begin()`; a changed default unnoticed; odd emails and plates; seed does not restore; `PGHOSTADDR`; old API container; open docs. Not re-reviewed: the fixes made after this round, including two lines of migration 001 | Nothing (the `?host=` hole in the local-only guard was found by Claude in step 3) |
| 30 Dec 2026 | M1-03 | None: skipped at Matthew's wish. He said what he wants in three situations instead | A green sign over a car under a staff `free`; five rules with a gap in their tests; a restarted sensor (R45); "park now" after a cancelled booking; the order of the bookings; a false "car" of a few seconds; speed; an alert without a booking field; two wrong lines in documents. Its round of doubt: the two clocks. **Second round, only the fixes:** a tap that took over another driver's car; five more gaps in the tests; `boot` can be late or lost. Not re-reviewed: the last fix (one condition: a tap does not count) | The three situations (forgot to scan, staff press the wrong bay, a stranger during lunch): the rules did what the SPEC said, but not what Matthew wants |

## Provisional decisions of slice 1

Everything here is provisional: Matthew keeps it until he has lived with it (this is a learning project, trial and error is the point). Each line says where the decision lives, when to look again, and what would show it was wrong.

| Decision | Where it lives | Checkpoint | Signal that it is wrong |
|---|---|---|---|
| A reason (`# why: …`) is required next to every suppression | `backend/tests/unit/test_code_rules.py`, SPEC §4 | kept 30 Dec (used once so far); after slice 6 | it fires often and the reasons are filler, or we keep working around it |
| The nine extra ruff rules are listed although several are on by default | `backend/pyproject.toml`, `[tool.ruff.lint]` | kept 30 Dec; after slice 6 | a rule blocks real work with no benefit |
| `domain/` may not import web, database or MQTT code or read the clock | `pyproject.toml` (banned-api, per-file-ignores) | slice 3 (first real `domain/` code) | the state machine needs something on the list |
| `httpx2` instead of `httpx` for the test client | `pyproject.toml`, dev group | end of M1 (ADR-013 E4) | `httpx` stops warning, or `httpx2` is abandoned |
| Every port on `127.0.0.1`; Postgres on 5433; no `depends_on` | `backend/docker-compose.yml` | M2 and M3 (phone and node need access) | a phone or node on the Wi-Fi cannot reach the API |
| `/healthz/` redirect left at FastAPI's default | `docs/edge-cases.md` EC-18 | M5 hosting decision | a monitor reports "down" while the API is fine |
| The workflow has no path filter | `.github/workflows/backend.yml`, `docs/test-plan.md` §5 | slice 10 (heavier CI) | CI minutes run out on docs-only pull requests |
| `persist-credentials: false` on checkout | `.github/workflows/backend.yml` | when a CI step needs to push | a step fails because it cannot push |
| Routes are plain `def`, not `async def` | `backend/app/obs/health.py` | slice 2 (S5-3) | the database driver needs `async` |
| The test guard weakens-check covers `assert`, `pytest.raises` and `def test_` lines only | `.claude/hooks/test-guard.sh` (ADR-013 C) | slice 2 (first new tests copy the table pattern) | a table value is changed and the guard stays silent (seen on 22 Dec) |
| Tests use a `client` fixture with `with` | `backend/tests/contract/test_healthz.py` | slice 2 (first startup code) | a test needs an app without startup code |

## Provisional decisions of slice 2

Q1 to Q17 with checkpoints and signals are in `docs/specs/m1-02-schema/SPEC.md` §12. These came up during the build and review:

| Decision | Where it lives | Checkpoint | Signal that it is wrong |
|---|---|---|---|
| `PSYCOPG_IMPL=python` on the laptop (PostgreSQL's library); Docker and CI use the bundled one | Windows user variable, `README.md` | M5 | tests differ between laptop and CI, or a PostgreSQL update or uninstall stops the start |
| `actor_user_id` has no foreign key | `models.py` (event, audit log) | first slice that writes the audit log | an entry names a user nobody can identify |
| `audit_log.before` and `after` may be empty; event `payload` defaults to `{}` | `models.py` | slice 4; first audit slice | code has to tell "empty" from "missing" |
| `CREATE EXTENSION btree_gist` without `IF NOT EXISTS` | migration 001 | M5 (Supabase) | the upgrade fails because the extension is already there |
| The local-only guard refuses every setting after `?`, and `PGHOSTADDR` and `PGSERVICE` | `backend/app/db/local.py` | M5 | a real local setup needs one of them |
| Alembic's check also compares database defaults | `migrations/env.py` | first migration 002 | false "models disagree" failures |
| The guard compares table lines in order | `.claude/hooks/test-guard.sh` | kept 30 Dec; after slice 6 | false alarms from reordered or rewrapped rows; two swapped values go unnoticed |
| The guard compares check lines and skips per test; its message says: put the old test back first, ask Matthew if it still has to change (26 Dec) | `.claude/hooks/test-guard.sh` | kept 30 Dec (no real case yet, no more repairs without one); after slice 6 | the label is needed in most pull requests; a weakened test reaches `main` |
