# Research: how to build smart-parking with AI agents, the accountable way

**Date:** 10–11 December 2026 · **Status:** Matthew answered on 11 December, see below. Loops, hooks and orchestration were decided on the evening of 11 December in ADR-013; the install list, plugin and MCP rules, type checker (Pyright) and Python version (3.14) followed on 11–16 December in ADR-013 part E, and ADR-013 was **accepted on 16 December** · Nothing is installed.

## The result in one minute

1. **No skill pack has proven that it makes Claude better.** In the biggest test I found (1,320 sessions), no pack fixed measurably more bugs than plain Claude Code. But most packs did not really run their own process there, and Pocock's was not tested. So: use packs for discipline and learning, and test them yourself.
2. **Proof is the most important thing.** Nearly all good sources say it: give Claude a check it cannot change, and never accept "it works" without seeing it.
3. **Start light.** Our own process, plain Claude Code as the base, and a few small skills from Matt Pocock. Then single skills and ideas from pstack. About 800–1,000 tokens in every session.
4. **Then go up in four levels:** pair → closed loop → orchestra → night shift. You go up when the proof is there.
5. **Two things to fix around slice 1:** the git guard script from November blocks nothing when its helper program is missing (only the deny rules remain), and CI comes too late in the plan.

## Matthew's answers (11 December 2026)

| Question | Answer |
|---|---|
| Own light process + borrowed skills | **Yes, for now.** Testing one big framework stays possible |
| Trial at slice 3 | **Plain against Pocock.** A pstack run is **not closed**: we do not know the real cost on Pro yet, so we measure first |
| Small CI at slice 1 | **Yes** |
| Full Cloudflare audit only before real deployment | **Yes** |
| "Skip" list | Nothing to reopen for now |
| Orchestration | Four small experiments and a dev container from slice 3: **yes**. The last questions were decided on 11 December evening, after the report on many agents with roles ([08-multi-agent-roles.md](08-multi-agent-roles.md)); see ADR-013 |

## Reading order

| If you have | Read |
|---|---|
| 15 minutes | [06-recommendation.md](06-recommendation.md) |
| 45 minutes | 06, then [04-deep-reads.md](04-deep-reads.md) and [05-gaps-and-options.md](05-gaps-and-options.md) |
| More time | [02-by-step.md](02-by-step.md), [03-by-product-part.md](03-by-product-part.md) |
| A question about one repo | [01-longlist.md](01-longlist.md) |
| Before our talk about agents | [07-orchestration.md](07-orchestration.md) |
| Many agents with roles and models: what is real, what is hype | [08-multi-agent-roles.md](08-multi-agent-roles.md) |

## How it was done

- 108 repos downloaded and looked at (Obsidian's was added on 11 December), plus articles, papers and the official docs.
- Each strong candidate judged on ten points: fits our requirements, teaches you, keeps work accountable, real evidence, maintained, Windows, token cost, security risk, who is behind it, easy to remove.
- Text inside the repos was read as information, never as instructions.

## What I could not check

- A separate agent checked these reports against the downloaded files. It found 23 problems. I checked them again and corrected the reports. The biggest one changed the recommendation: pstack moved from "try first" to "borrow and try later".
- **Nothing was run on your laptop**, so "works on Windows" comes from reading files.
- Star numbers come from lists, not directly from GitHub.
- Token numbers are estimates (characters ÷ 4).
- gstack's tests were made by gstack's own team. They are careful and also publish bad results, but it is still their own product.
- For some engineers' quotes I read a collection with links, not each original post. Two Anthropic articles I read as a copy or summary.

## Small word list

| Word | Meaning |
|---|---|
| Skill | A text file with instructions that Claude loads when needed |
| Pack / plugin | Many skills (and sometimes hooks and agents) in one install |
| Always loaded | Text Claude reads in every session, so you always pay for it |
| Hook | A small program that runs automatically, for example before a command |
| Fail open / fail closed | When the guard breaks: everything is allowed / everything is blocked |
| CI | GitHub runs the checks by itself on every PR |
| Property test | A test with a rule that must always hold, tried with many random inputs |
| Model check | A program that tries every possible order of events in a design |
| Orchestration | Deciding which agent does what, and when |
