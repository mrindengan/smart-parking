# ADR-011 — Rename `membership` to `tenant_operator`

**Status:** ACCEPTED — 10 Dec 2026
**Date:** 10 Dec 2026
**Deciders:** Matthew (asked for the rename), Claude (proposed the new name)
**Amends:** ADR-005 Part 2 and ADR-008 Part 1 — the name only. Their design does not change.

## Context

ADR-005 and ADR-008 call the table that stores who is `owner` or `staff` of a building `membership`. Matthew: the name gives the impression of some kind of app membership. Drivers do not have a row in this table, so the name misleads.

## Decision

| Where | Old | New |
|---|---|---|
| Database table | `membership` | `tenant_operator` |
| API path | `DELETE /memberships/{user_id}` | `DELETE /operators/{user_id}` |
| Field in `GET /me` | `memberships` | `operator_roles` |
| API schema | `Membership` | `OperatorRole` |

Columns (`user_id`, `tenant_id`, `role`), the roles (`owner`, `staff`) and the rules stay as they are. When reading ADR-005 or ADR-008, read `membership` as `tenant_operator`.

## Rejected options

- **`staff`** — owners are in the table too, and `staff` is already one of the two roles.
- **`operator`** — matches "operator console", but is also a PostgreSQL keyword and a Python standard module, so it is easy to confuse in code.
