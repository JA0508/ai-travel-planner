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
