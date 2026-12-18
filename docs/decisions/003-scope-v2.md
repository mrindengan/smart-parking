# ADR-003 — Scope of v2.0

**Status:** ACCEPTED — 14 Nov 2026 (Option M; L kept as optional v2.x roadmap, not a commitment)
**Date:** 14 Nov 2026
**Deciders:** Matthew (decision), Claude (options and recommendation)
**Related:** ADR-001, ADR-002, discovery notes §2

## Context

v1 shipped reservations, QR check-in, history, notifications, an admin screen, and an LED indicator for 7 bays at one site, with no server logic and no occupancy detection. v2 is a product for fixed-population buildings, deployable to one real lot, built with no promised hours. Every later decision (backend, clients, firmware) needs a line around what v2.0 includes, so the cards can be judged against a fixed target rather than a moving one.

## Options

### S — Live occupancy only
Sensors → backend → indicator + a public live-occupancy page. No accounts, no reservations. Drops most of v1.
- Smallest, fastest to "runs unattended".
- Loses the feature that made v1 interesting and that the target buildings actually want (reserve my bay).
- Validation ladder becomes meaningless (nothing to validate against).

### M — v1 features, done properly, plus detection and rung-1 validation  *(recommended)*

**Drivers (Android):** account; one or more vehicles (plate required); browse live bay status; reserve a bay for a time window; QR/app check-in and check-out; active and past reservations; notifications (reminder, missed check-in, expiry); profile and account deletion.

**Operators (web):** sign-in; lot and bay configuration (count, labels, layout — not hard-coded); live occupancy board with the five bay states; reservation list and manual actions (cancel, extend, reassign); manual occupancy override; staff invitation by email with roles (owner, staff); audit log of operator actions; basic occupancy statistics (per hour/day).

**Devices:** sensor node (N bays per ESP32-S3, debounce/hysteresis, heartbeat); indicator node (existing WS2812B matrices, or a cheaper per-bay indicator — hardware spec decides); device identity and per-device credentials; defined behaviour on network loss (indicator shows "unknown", node buffers and resends); firmware update path designed, not necessarily automated.

**Backend:** the server owns the rules — reservation conflicts, bay state machine, missed check-in handling, role checks, retention jobs; occupancy events with `source`; access-control event interface defined (no gate attached); API documented; free-tier hosting; portable.

**Cross-cutting:** secrets out of the repo; database rules/authorization reviewed; tests (unit for rules, firmware on simulated sensors, on-device smoke); CI running tests on every PR; backups; monitoring that someone would actually look at (device offline, error rate); privacy section in requirements.

**Explicitly out of v2.0:** gate/barrier hardware (interface only); payments and billing; entrance ALPR (CV track runs separately, promoted by a later ADR); iOS build; multi-tenant self-signup and tenant management UI; public marketing site; motorcycle bays (unless the hardware spec says the sensor handles them).

### L — M plus entrance ALPR, multi-tenant self-serve, payments
Everything a sellable SaaS would need.
- Three extra systems before the first one has run unattended.
- Each is a big ADR in its own right; bundling them into v2.0 removes the ability to stop at a good place.

## Trade-offs

| Criterion | S | M | L |
|---|---|---|---|
| Time to "runs unattended on one lot" | Shortest | Medium; realistic with small milestones | Long; high risk of never finishing with no promised hours |
| Product value for target buildings | Low (status board only) | High (the reserve-and-verify loop) | Highest, but mostly incremental over M |
| Learning value (system design) | Low — no state, no rules | High — state machine, authz, offline, device identity, server-owned rules | High but diluted across ML, billing, tenancy |
| Reuse of v1 | Indicator only | App flows, data concepts, indicator | Same as M |
| Risk | Under-delivers the idea | Scope is visible and bounded | Scope creep is the default |

## Recommendation: **M**

It is v1's promise kept with the things v1 lacked: a server that owns the rules, occupancy that is measured, and an operator who can actually run it. The "out" list is as important as the "in" list; everything on it has a named future ADR or track, so nothing is lost, only sequenced.

## Definition of done for v2.0 (proposed)

1. One bench lot (≥4 bays with sensors, ≥1 indicator) runs **14 consecutive days unattended** with the backend on free tier; device-offline and recovery observed at least once.
2. A driver can reserve, check in, be flagged as `occupied_unverified` when they don't, and see history — on a real Android phone.
3. An operator can configure the lot, invite a staff member, override a bay, and see the audit trail — in a browser.
4. All secrets out of the repo; authorization rules reviewed and tested; CI green on `main`.
5. `docs/` contains: decisions, requirements, architecture (with diagram), hardware spec, data model and interface contracts, test plan — all current.

## Low-stakes items inside this card (say "you decide" if you like)
- Whether basic occupancy statistics are in v2.0 or deferred.
- Whether account deletion is self-service or operator-assisted in v2.0 (PDP favours self-service).
- Whether motorcycle bays are in scope — depends on sensor bench test.

## Decision

**M.** Matthew's words: "not over-engineered, but everything basic done properly." L items (entrance ALPR, multi-tenant self-serve, payments) are roadmap candidates for v2.x, each needing its own ADR when the time comes. Low-stakes items delegated to Claude with defaults: basic statistics **in** (they fall out of the data anyway); account deletion **self-service** (PDP favours it); motorcycle bays **decided by the sensor bench test**.

Matthew flagged that several M items were not yet understood in detail. Consequence: a plain-language glossary (`docs/glossary.md`) is started and every later card explains its terms before using them.

## Rejected options

- **S.** Drops the reserve-and-verify loop that gives the product its value and makes ADR-002 meaningless.
- **L as v2.0.** Three extra systems before the first has run unattended; with no promised hours, the risk is never reaching a stopping point.

## Open risks

1. **"Done properly" has no number.** Mitigation: the definition-of-done list above is the test; if an item can't be checked, it isn't done.
2. **Operator web console is a second client.** It can grow silently. Mitigation: every operator screen traces to a line in the M list.
3. **Hardware availability** may delay the 14-day bench run. Mitigation: everything except the bench run can be finished first.
