# Public beta preparation — 2026-10-05

Status: preparation branch only, **not approved for public release**.

## Delivered

- Next.js 15.5.27, React/React DOM 19.0.8 and Playwright 1.63.0.
- Explicit PostCSS 8.5.28 / nanoid 3.3.19 overrides resolve vulnerable transitive
  dependencies still selected by Next 15. Reassess overrides on future upgrades.
- Production startup rejects wildcard/non-HTTPS origins and insecure trip cookies
  before calling providers. `/health` is a minimal local liveness endpoint;
  `/readiness` remains the provider/persistence diagnostic endpoint.
- Controlled same-origin Docker Compose/Caddy recipe, required edge credentials,
  server-only secret files, persistent SQLite/import storage and offline backup
  tooling. See [deployment runbook](controlled-preview-deployment.md).
- Updated browser assertions to follow the existing changing primary-action label
  and the selected day panel. Failure-injection tests exclude their deliberately
  injected response only; unexpected API failures remain failures.

## Verification

- `npm audit` and `npm audit --omit=dev`: zero known vulnerabilities.
- `npm run typecheck`: passed.
- `npm run test:workspace`: 180 passed; `npm run test:browser-smoke`: 82 passed.
- `npm run test:e2e:intent`: initial run found stale selectors/day selection;
  final `npx playwright test --config=playwright.intent.config.ts`: 17 passed
  against the same successful production build.
- `npm run test:e2e:trip-compiler`: production build passed, 51/54 tests passed.
  The injected 409/503 test incorrectly failed its own network gate; after the
  scoped fix its targeted rerun passed (1/1). The full suite is **not green**:
  two version-history restore tests still require the missing version-history
  entry point on `/trip-compiler`. They were not removed or skipped.
- `AMAP_API_KEY= OPENAI_API_KEY= .venv/bin/pytest -q`: 477 passed, 3 skipped.
  This includes production guards and liveness; fixtures use no real API keys.
- `python3 -m unittest discover -s infra -p 'test_backup.py'`: 2 passed.
- Compose `config --quiet` passed with disposable placeholder configuration.
- Gitleaks scanned all 114 previously unpushed commits and infra: no leaks found.
- `git diff --check`: passed.

## Remaining release gates

1. Implement product invitation acceptance, account sessions/revocation and
   account-to-trip ownership, with two-account cross-access denial tests for trips,
   revisions, imports and planning runs. Existing bearer capabilities are not an
   account system; edge Basic Auth is not a substitute.
2. Wire supported revision history into the compiler route surface and pass both
   outstanding restore E2E tests, then rerun the complete release suites.
3. Build and run containers on a Docker-enabled host. Docker daemon was unavailable
   locally, so image build, Caddy runtime and TLS behavior remain unverified.
4. Supply an actual domain/host and privately provision credentials. Verify DNS,
   HTTPS redirect, anonymous denial at both page/API, closed backend ports,
   production provider behavior, monitoring and a restore drill.
5. Configure scheduled encrypted off-host backups and retention. The provided
   script is a manual consistent snapshot foundation, not an operated backup service.

No public deployment, DNS change, invitation or credential provisioning occurred.
CI has not been established green for this preparation branch.

## Follow-up audit — 2026-10-06

During the place-option deduplication batch, `npm audit --omit=dev` reported
one high-severity `source-map-js` advisory, GHSA-68fv-2mgg-jv7q (indexed
source-map section offsets can cause event-loop denial of service). No dependency
files changed in that batch. The earlier zero-vulnerability result is historical,
not the current release status. Track a scoped dependency fix and rerun audit and
frontend verification before release; runtime exploitability has not been assessed.

## Dependency remediation — 2026-10-07

Updated only the transitive `source-map-js` lock entry from 1.2.1 to 1.2.2
using `npm update source-map-js --ignore-scripts`. No application contracts,
provider semantics, confirmation requirements or revision behavior changed.
The [upstream release](https://github.com/7rulnik/source-map-js/releases/tag/v1.2.2)
fixes the indexed-source-map denial of service and a restrictive-CSP crash.

Verification (no real provider keys):

- Before update: `npm audit --omit=dev` failed with one high advisory.
- After update: `npm audit --omit=dev` passed with zero vulnerabilities;
  `npm ls source-map-js` confirmed 1.2.2 through Next.js/PostCSS.
- Full `npm audit` (including development dependencies) and `git diff --check`
  also passed with no findings.
- `npm run typecheck`, `npm run test:workspace` and
  `npm run test:browser-smoke` passed. The smoke suite passed 82 tests and
  is a render/static check, not a real-browser test.
- `npm run test:e2e:intent` passed the production build and all 17 fixture-backed
  Chromium tests, including final-place confirmation revealing the first preview.
- `AMAP_API_KEY= OPENAI_API_KEY= .venv/bin/pytest -q` in `backend`:
  482 passed, 3 skipped; two existing FastAPI lifecycle deprecation warnings.

This resolves the recorded dependency advisory, not the remaining release gates
above. Live-provider behavior, deployed containers and complete release E2E
coverage were not verified in this batch; no deployment or push was performed.

## Read-only compiler history — 2026-10-07

The saved compiler route now exposes a collapsed version-record reader. It reuses
the existing authenticated revision-list/detail GET endpoints and route-outline
selector. A selected snapshot is explicitly read-only and historical, not a claim
of fresh provider data. List/detail failures offer retry without changing the
route. Closing the reader or changing its trip/current revision unmounts readers
and aborts pending requests. No restore/mutation API or new durable state is added.

Scope remains deliberately partial: the old homepage owns the restore UI and its
confirmation state. The compiler reader does not offer restoration; the two
previously outstanding restore E2E tests remain an open release gate. A follow-up
must integrate a shared restore flow rather than duplicate the mutation engine.

Verification:

- RED: new `Read-only history` browser test failed at the absent version-record
  button; the new component smoke test failed before implementation.
- GREEN: `npm run typecheck`; `npm run test:workspace` (182 passed);
  `npm run test:browser-smoke` (83 passed).
- `AMAP_API_KEY= OPENAI_API_KEY= NEXT_TELEMETRY_DISABLED=1 npm run test:e2e:trip-compiler -- --grep 'Read-only history'`:
  production build and 2 fixture-backed Chromium tests passed (mobile read-only
  snapshot/no writes; desktop list failure/retry). Mobile screenshot inspected.
- Backend `AMAP_API_KEY= OPENAI_API_KEY= .venv/bin/pytest -q`: 482 passed,
  3 skipped, 2 existing lifecycle deprecation warnings.
- `npm audit --omit=dev`: zero vulnerabilities. `git diff --check`: passed.

No full release-suite, real-provider or deployed-environment verification is
claimed. No push or deployment occurred.
