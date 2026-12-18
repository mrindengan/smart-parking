# ADR-005 — Authentication, authorization and device identity

**Status:** ACCEPTED — 14 Nov 2026 (People: A, Supabase Auth. Roles: as proposed. Devices: A for v2.0, mTLS as upgrade path. Matthew's condition: explain each part again when we build it; everything must be industry-standard practice.)
**Date:** 14 Nov 2026
**Deciders:** Matthew (decision), Claude (options and recommendation)
**Related:** ADR-003 (roles, audit log, staff invites), ADR-004 (own FastAPI service; non-negotiable: never hand-roll login)

## Terms used in this card (also in glossary.md)

- **Authentication (authn)** — proving *who* you are (password, Google login, device secret).
- **Authorization (authz)** — deciding what you *may do* once known. Separate step, separate code.
- **Identity provider (IdP)** — a service whose only job is logins: passwords, email verification, resets, social login. It hands your app a signed token saying "this is user 123".
- **JWT (JSON Web Token)** — a signed, time-limited note the IdP issues after login. The app presents it on every request; the backend checks the signature and reads the user id. Standardised, so any backend can verify tokens from any IdP.
- **RBAC (role-based access control)** — permissions attached to roles (`driver`, `staff`, `owner`), roles attached to people. Simplest model that scales to "one building, a few staff".
- **MFA** — a second factor (code from a phone) at login.
- **mTLS (mutual TLS)** — both sides present certificates; the strong way for a device to prove identity. Heavier to provision than a username/password.
- **ACL (access control list, MQTT)** — broker rules saying which client may publish/subscribe to which topics.

## Context

v1: Firebase Auth email/password; the phone app read `users/{uid}/isAdmin` and showed admin screens if true; rules never reviewed; the ESP32 connected with no credentials and TLS verification disabled. v2 has three kinds of identity: **drivers** (Android), **operators/staff** (web, roles per building), and **devices** (ESP32 nodes). ADR-004 made us responsible for security and forbade hand-rolled login. Verified facts, Nov 2026:
- Hosted IdP free tiers: Auth0 25,000 MAU (no MFA on free); Clerk Hobby 50,000 monthly retained users (no MFA on free); Supabase Auth 50,000 MAU, open source and self-hostable, no prebuilt UI; WorkOS 1,000,000 MAU free.
- EMQX Serverless supports built-in username/password authentication and per-client ACL rules, but **external authentication/authorization and the one-click whitelist switch are not available on Serverless**; whitelist behaviour is achieved by adding a deny-all rule, then per-device allow rules. mTLS per device is documented for Dedicated deployments.

## Part 1 — People: how drivers and operators log in

### Options
**A. Hosted identity provider, our backend verifies JWTs** *(recommended)*
The IdP handles passwords, hashing, email verification, resets and (later) MFA and social login. FastAPI verifies the JWT on each request and looks up the user's roles in *our* Postgres. Candidates: **Supabase Auth** (same vendor as the likely managed Postgres; Flutter SDK; open source → portability), Auth0, Clerk.

**B. Library-based login inside FastAPI**
Own `users` table, Argon2 password hashing, JWT issuing, email verification through a mail provider. Everything is ours.

**C. Self-hosted open-source IdP (Keycloak, Zitadel, Ory)**
Enterprise-grade; one more service to run and upgrade.

### Trade-offs
| Criterion | A. Hosted IdP | B. Library in FastAPI | C. Self-hosted IdP |
|---|---|---|---|
| Security risk | Low — specialists run it | Medium — password handling, reset flows, token rotation are where DIY projects get breached | Low if operated well; medium otherwise |
| Portability | JWT is standard; Supabase Auth is open source and exports users; Auth0/Clerk export is possible but hash export needs a request | Full | Full |
| Cost | Rp 0 at our scale (all free tiers far exceed one building) | Rp 0 + a mail provider | Rp 0 software, but a VM to host it |
| Complexity | Low: SDK on the client, a token check on the server | Medium–high: email flows, resets, rate limiting, lockouts | High: another system to run |
| Learning value | Medium: OAuth/JWT concepts, the *right* boundary | High but in a direction the brief says to avoid (hand-rolled security) | Low for a 20-bay lot |
| Over-engineering risk | Low | Medium | **High** |

### Recommendation: **A, with Supabase Auth**
- Login is the most attacked surface and the least differentiating; outsource it.
- Supabase Auth: 50k MAU free, Flutter and JS SDKs, standard JWTs, open source (GoTrue) so the portability NFR holds, and if Supabase hosts our Postgres it is one vendor, one dashboard.
- Our FastAPI stays the single place for *authorization*; the IdP only answers "who".
- MFA for operators is deferred: not on any free tier, not needed for v2.0, revisit before a real deployment.

## Part 2 — Roles: how permissions are enforced

Decision proposed (not a multi-option card; this is standard practice):
- Tables: `tenant` (building), `user` (mirrors IdP user id), `membership(user, tenant, role)` with roles `owner | staff`; a `driver` is a user with vehicles and no membership; `platform_admin` is a flag on Matthew's user only.
- **Roles live in our database, not in the token.** A removed staff member loses access on the next request, not when their token expires.
- Every FastAPI endpoint declares the role it needs; one dependency function checks it. No endpoint is reachable without passing through it.
- **Invite flow:** owner enters email → backend creates an invite record with a one-time token → invitee signs up/logs in via the IdP → presents token → membership created. Owners cannot grant `platform_admin`.
- **Audit log table:** operator actions (override, cancel, reassign, invite, config change) written by the backend, not by the client.
- v1's `isAdmin` flag is retired; nothing in any client decides what a user may do.

## Part 3 — Devices: how an ESP32 proves who it is

### Options
**A. Per-device username/password on the broker, TLS on, deny-all + per-device ACL** *(recommended for v2.0)*
Backend provisions a device: generates `device_id` and a random secret, stores the secret hashed, shows it once; operator configures the node (serial/USB or captive portal). Node connects over `mqtts://` (8883) **with server certificate verification enabled**, authenticates with its credential, and may only publish/subscribe under `lots/{lot_id}/devices/{device_id}/#`. Backend service has its own credential with a wider ACL.

**B. mTLS — a certificate per device**
Strongest identity; no password to leak. Requires certificate issuance and renewal tooling and a broker tier that supports it (EMQX Dedicated or self-hosted Mosquitto/EMQX).

**C. Shared credential for all devices**
What hobby projects do. One leak compromises every node and makes per-device revocation impossible. Rejected.

### Trade-offs
| Criterion | A. Per-device password | B. mTLS | C. Shared secret |
|---|---|---|---|
| Security | Good: per-device revocation, topic isolation, encrypted transport | Best | Poor |
| Works on EMQX Serverless (free) | Yes | No (Dedicated/self-hosted) | Yes |
| Provisioning effort | Low: one secret per device | Medium–high: CA, cert per device, renewal | None |
| Firmware complexity | Low (ESP32 TLS + user/pass) | Medium (client cert storage) | Low |
| Upgrade path | → B later with no data-model change (identity = `device_id` either way) | — | — |

### Recommendation: **A for v2.0, B as the documented upgrade path**
A fixes v1's two real failures (no identity, TLS verification off) with the free broker. B becomes worth it when the broker moves to a paid/self-hosted tier for a real deployment.

## Secrets handling (cross-cutting, decided here)
- No secret in the repo: `.env` is git-ignored; `.env.example` with placeholder names is committed; hosting platform's secret store holds real values.
- Device secrets and invite tokens stored hashed.
- The v1 Firebase config in the public repo stays in history; it is not a secret in the password sense, but the Firebase project should be deleted or its rules locked when v2 retires it (Git plan).

## Consequences
- Flutter app and web console use the Supabase Auth SDK for login; both send the JWT to our API.
- FastAPI: one `require_role()` dependency; one `memberships` lookup per request (cached briefly).
- Interface contract gains: device provisioning endpoint; MQTT topic scheme `lots/{lot_id}/devices/{device_id}/{occupancy|heartbeat|status}`.
- Test plan gains: "staff removed → next request 403", "device A cannot publish to device B's topic", "token with wrong signature → 401".
- Firmware: certificate bundle for server verification baked in; credentials written at provisioning, never in source.

## Decision

- **People:** hosted IdP (Supabase Auth); FastAPI verifies JWTs and owns authorization.
- **Roles:** RBAC in our Postgres (`membership`), server-side check on every endpoint, email invite flow, backend-written audit log, `isAdmin` retired.
- **Devices:** per-device credential on EMQX Serverless, TLS with server verification on, deny-all + per-device ACL; mTLS documented as the upgrade when the broker moves off the free tier.
- **Secrets:** none in the repo; `.env.example` only; platform secret store; device secrets and invite tokens hashed.

"Industry standard" check, for the record: OAuth2/OIDC-style IdP issuing JWTs verified by a resource server; RBAC with server-side enforcement; per-device credentials with topic-scoped ACLs and TLS; mTLS as the hardened tier. Each is the textbook pattern for its layer, not a project-specific invention.

## Rejected options

- **People B (library-based login):** violates ADR-004's non-negotiable; password and reset flows are where small projects get breached.
- **People C (self-hosted IdP):** another system to operate for a 20-bay lot.
- **Devices B now (mTLS):** not supported on the free broker tier; provisioning tooling is premature. Kept as the upgrade path.
- **Devices C (shared secret):** no per-device revocation; one leak compromises the fleet.

## Open risks

1. **Supabase Auth has no prebuilt UI** — login screens are built by us in Flutter and the web console. Mitigation: use the official SDKs' flows exactly; no custom password handling.
2. **IdP lock-in** — mitigated by standard JWTs and Supabase Auth being open source; user export verified once before a real deployment.
3. **No MFA for operators in v2.0** — acceptable for a bench lot; required before a real building. Noted in requirements as a pre-deployment item.
4. **Device secret handling at install time** — a secret shown once and typed into a device is a human process. Mitigation: provisioning via USB serial or captive portal, documented in the hardware spec; rotation endpoint exists from day one.
5. **Broker ACL is configured by hand on Serverless** — no API on the free tier to add per-device rules automatically. Mitigation: documented runbook; small fleet; move to a tier/self-hosted broker with API-driven ACL before scaling.

## Sources
- Auth0 / Clerk / Supabase Auth / WorkOS free tiers (Sept–Nov 2026): https://supertokens.com/blog/clerk-pricing-the-complete-guide ; https://agentdeals.dev/auth-comparison-2026 ; https://zuplo.com/learning-center/api-authentication-pricing ; https://clerk.com/articles/clerk-vs-auth0-which-authentication-platform-fits-your-team-3
- EMQX Cloud authorization (Serverless limits, deny-all whitelist): https://docs.emqx.com/en/cloud/latest/best_practices/acl_v5.md ; https://docs.emqx.com/en/cloud/latest/deployments/default_authz.md
- EMQX mTLS per device (Dedicated): https://docs.emqx.com/en/cloud/latest/deployments/mtls_best_practices.md
