# Saved roadbook transfer evidence

The saved roadbook now displays the existing backend `transfer_checks` snapshot for
its selected day. User boundary/cutoff, historical driving duration, provider and
observation timestamp stay distinct. No departure time is inferred and no live
traffic guarantee is made. Older snapshots without checks remain compatible.

Reference research (principles only; no copied code or dependencies):
- https://github.com/public-transport/hafas-client — ISC; transport evidence client.
- https://github.com/openstreetmap/openstreetmap-website — GPL-2.0; geographic context.

Validation: Next production build passed; workspace tests 197/197;
TransferEvidencePanel smoke tests 3/3; TypeScript and git diff --check passed.
Browser visual acceptance and live provider verification remain outstanding.

## Readability refinement (2026-11-27)

- Separate arrival/departure time from the departure arrival-by cutoff; arrival
  records no longer incorrectly warn that a departure cutoff is missing.
- Display timezone-qualified observation timestamps in Beijing time; missing or
  invalid timezone information remains explicitly unverified.
- Clarify that historical driving evidence excludes check-in, security queues and
  public transport schedules. No API or saved-state contract changes.
- Targeted panel tests: 4/4 passed; `npm run typecheck` passed; production build
  passed. An initial test invocation from the repository root could not resolve
  frontend-local tsx; rerunning from frontend passed without dependency changes.
- CQ-B real generate/modify/confirm/refresh acceptance remains incomplete; this
  display refinement does not close that acceptance gate.
- Fresh production dependency audit completed: 1 moderate Next.js vulnerability
  group (installed version <=15.5.28; audit recommends 15.5.29). No dependency
  changes in this slice. Security upgrade remains separate follow-up work.

## User-facing information hierarchy review — 2026-12-04

First slice: keep arrival, departure, arrival-by deadline and uncertainty warnings
visible; put the secondary availability-window list behind a native details/summary
control, with count and keyboard-visible focus. No constraints or saved state removed.
Reference: https://github.com/actualbudget/actual/blob/master/PRODUCT.md — progressive
exposure of advanced detail; principle only, no copied code or dependencies.
Regression first failed, then workspace 201/201 and typecheck passed; diff check passed.
Browser visual/accessibility acceptance remains outstanding.

Next review slices, in priority order:
1. CQ-B real provider generation/save/edit/reload, still not passed.
2. Failure recovery: actionable error, retained input, safe retry.
3. Roadbook: primary next action and explicit evidence/unknown distinction.
4. Dependency security: known Next.js advisory upgrade and regression.
No new modules are justified until the core flow is accepted.

## Endpoint input recovery — 2026-12-05

Found silent rejection of whitespace-only endpoint input. Added actionable alert
feedback and strict 00:00–23:59 client clock validation. Server authority, identity
confirmation, idempotent retry and saved contracts are unchanged. Added three
regressions (blank names, invalid clocks, valid boundary clocks), first failing;
workspace 204 passed, typecheck and diff check passed. Browser interaction has not
been reverified; CQ-B real-provider acceptance remains open. No dependencies added.

## Runtime security slice — 2026-12-05

Upgraded pinned Next.js 15.5.28 to 15.5.29 and refreshed lockfile only.
Upstream advisory: https://github.com/advisories/GHSA-f3mh-rxg3-f5g2
Install audit: 0 known vulnerabilities. Workspace: 204 passed; typecheck and
production build passed. Four fixture-provider Playwright flows passed: relative
boundaries, Draft-to-Planning Run, and lost-save refresh recovery with/without
session storage. No API/state migration. This does not close real-provider CQ-B.
