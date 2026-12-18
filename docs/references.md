# References — what we are measuring the design against

Checked 14 Nov 2026. Each entry says what it informs in this project. Re-verify before relying on specifics; vendor pages change.

## A. How production IoT systems are designed

**AWS Well-Architected Framework — IoT Lens** (vendor-neutral in its principles, even though AWS publishes it)
https://docs.aws.amazon.com/wellarchitected/latest/iot-lens/design-principles.html
General design principles: (1) decouple ingestion from processing; (2) design for offline behaviour; (3) lean data at the edge, enrich in the cloud; (4) handle personalization (site-specific config such as Wi-Fi credentials); (5) devices send regular status checks; (6) gateways for edge computing / segmentation; (7) security at all layers (defense in depth; zero-trust per NIST SP 800-207 in the security pillar). Also: implement OTA; test on physical assets; design for operations at scale.
*Informs:* the alignment check in `private/discovery-notes-2026-11-14.md §11`; the architecture doc's structure; the test plan's HIL section.

**NIST SP 800-207 Zero Trust Architecture** — referenced by the IoT Lens security pillar. *Informs:* ADR-005's "server knows the identity, server decides" and per-device credentials.

**MQTT best practices (EMQX / HiveMQ docs)** — topic design, QoS, retained messages, per-client ACL. *Informs:* ADR-008 Part 3.

## B. What to prepare before building with AI assistance

**Anthropic — Best practices for Claude Code** (official docs, current)
https://code.claude.com/docs/en/best-practices
Key points used: give Claude a way to *verify* its work (tests, build, script) so sessions can run unattended; explore → plan → implement → commit, with plan mode for multi-file or unfamiliar work; CLAUDE.md must be short — include commands Claude can't guess, style rules that differ from defaults, test instructions, repo etiquette, project-specific architectural decisions, gotchas; exclude anything derivable from code; domain knowledge goes in *skills* loaded on demand; hooks for things that must happen every time; subagents for investigation and for *adversarial review* of a diff in a fresh context; "let Claude interview you, then write SPEC.md, then start a fresh session to implement it".
*Informs:* CLAUDE.md content and length; the per-feature spec workflow; the skills/plugins shortlist; the "verification criteria in every task" rule.

**Anthropic engineering blog — Claude Code: Best practices for agentic coding** (the original article)
https://www.anthropic.com/engineering/claude-code-best-practices
*Informs:* same as above; historical context.

**Spec-Driven Development (SDD)** — the 2026 default workflow for AI coding: a versioned specification is the source of truth; agents generate and verify code against it; artefacts are PRD → design/tech plan → tasks (+ ADRs), with human review at each boundary. Tools: GitHub Spec Kit, AWS Kiro, OpenSpec; a DeepLearning.AI short course exists. Critics warn it can become "waterfall with an AI typing" if specs are not kept small and iterative.
https://thebcms.com/blog/spec-driven-development ; https://tessl.io/patterns/agentic-development-workflow/spec-driven-development/ ; https://www.designnews.com/embedded-systems/a-practical-guide-to-spec-driven-development-with-ai (embedded-systems angle)
*Informs:* the deliverable order for tomorrow; one small spec per vertical slice rather than one giant document; ADRs as constraints agents must check before proposing alternatives.

**Architecture Decision Records** — Michael Nygard, 2011 (the format used in `decisions/`). *Informs:* `decisions/` structure; "superseded, never edited".

**C4 model** (Simon Brown) — four zoom levels for architecture diagrams: System Context → Containers → Components → Code. *Informs:* the architecture doc: we draw levels 1 and 2 (context, containers), level 3 only for the backend service.

**EARS requirements notation** (Easy Approach to Requirements Syntax) — "When <trigger>, the <system> shall <response>" patterns that are unambiguous enough for an agent to test against. *Informs:* how acceptance criteria are written in the requirements doc.

**Survey — repo conventions for agentic coding (15 Nov 2026)** — `docs/process/survey-agentic-repo-conventions-2026-11-15.md`. Read the Claude Code memory and large-codebase docs, andrej-karpathy-skills, everything-claude-code, awesome-claude-code, openai/agents.md, obra/superpowers, alexex1993/mcu-skills, the ETH Zurich context-file study and its commentary, Boris Cherny's team tips, and the free courses.
*Informs:* CLAUDE.md length (≤80 lines, hand-written, no architecture essay), root + nested CLAUDE.md per sub-project, hooks and `permissions.deny` for enforcement, skills for domain knowledge, which community files to borrow as reading material rather than install, and Matthew's own learning list.

## C. Still to verify (noted, not yet researched)
- ~~Indonesian PDP Law (UU 27/2022) retention~~ — checked 15 Nov 2026: no fixed periods; controller defines and publishes a retention policy, deletes on expiry or request, 3×24 h breach notice; implementing regulation GR 33/2026 enacted 16 Jul 2026, in force 16 Jan 2027 (sources: ssek.com, abnrlaw.com records-retention overview, conventuslaw.com). Re-read GR 33/2026 before a real deployment.
- pioarduino platform health and current Arduino-ESP32 version coverage.
- Free-tier limits of the chosen Postgres provider and container host on the day of setup.
