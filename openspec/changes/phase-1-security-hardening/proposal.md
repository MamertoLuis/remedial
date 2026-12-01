# Proposal

## Why

`docs/instructions.md` makes Phase 1 a hard gate: no production deployment before security tests pass. The Phase 0 baseline (`docs/discovery/security-findings.md`) shows that gate is currently failed. An anonymous visitor can read the loan portfolio, the NPL report, the top-20 bad loans, and compromise agreements; anyone can self-register as an `ACCOUNT_OFFICER`; a POST carrying an `HX-Request` header marks any installment paid without a session or CSRF token; and deleting one borrower erases that borrower's entire recovery history. Sixteen register entries sit in this change's scope, four of them CRITICAL.

## What Changes

- **Authentication is required for every banking-data route.** Reports, account list, portfolio summary, collection list, and compromise list/detail no longer render for anonymous visitors.
- **Self-service signup is closed.** Users are provisioned by an administrator; no role is granted by registering.
- **Manual payment assertion is removed.** The `mark_installment_paid` route and the `HX-Request` authentication/CSRF bypass are deleted, and installment `amount_paid`, `payment_date`, and `status` stop being user-editable. Installment status becomes derived from source data only.
- **Debug surfaces are DEBUG-only.** The debug toolbar, `/__debug__/`, and `/debug-meta/` are unreachable outside development, and production settings no longer include development tools.
- **Historical data is protected.** Foreign keys from loan, exposure, delinquency, strategy, compromise, litigation, activity, escalation, and notice records to their parents switch from `CASCADE` to `PROTECT`; borrower deletion becomes archival.
- **Banking dates use Asia/Manila.** The timezone moves from UTC so date-bearing operations agree with Philippine banking dates.
- **The ECL provision endpoint requires authentication and CSRF.**
- **Small correctness fixes.** Duplicate alert API routes collapse to one each, and the `Alert.EntityType` value typo is normalized.
- **Hygiene.** Unused broker, DRF, and extension dependencies are removed; a linter joins `make audit`; development-only management commands are gated; `AGENTS.md` is aligned with the OpenSpec workflow actually in use.
- **BREAKING:** the `mark_installment_paid` URL no longer exists; `/accounts/signup/` is removed; deleting a borrower or strategy that has history now fails instead of cascading; unauthenticated requests to the affected routes now redirect to login.

## Capabilities

### New Capabilities

- `access-control`: authenticates every banking-data request, requires administrator-managed account provisioning, and enforces authorization server-side so no route, URL, or header bypasses a check.
- `historical-data-retention`: prevents deletion of borrowers, loan accounts, and remedial records that carry history; deletion of a parent with dependants is refused and legitimate removal is archival rather than destructive.
- `installment-integrity`: makes installment paid state a function of recorded source data only — no user, view, or form may assert or edit a payment.
- `production-hardening`: guarantees that development-only surfaces (debug toolbar, debug routes, console tooling, sample/dummy commands) and committed secrets are absent from a production deployment.
- `banking-date`: defines the business date used for recording, cut-off, and reporting as the Asia/Manila calendar date regardless of server timezone.

### Modified Capabilities

- `ui-workspace`: two requirements change. "Restyle preserves functional behavior" gains an explicit exception for endpoints retired by a capability change, and "Destructive actions confirm first" drops marking an installment paid from its enumerated list because that action no longer exists.

## Impact

- **Code**: `remedial/urls.py`, `remedial/settings/{base,development,production}.py`, `account_master/{urls.py,models.py,decorators.py,views/*}`, `reporting/views.py`, `compromise_agreement/{views.py,forms.py,urls.py,models.py}`, `account_master/services/*` where status is written, `Makefile`, `pyproject.toml`, `.gitignore`, `AGENTS.md`.
- **Schema**: one migration changing `on_delete` for 19 relations; one data migration normalizing `Alert.EntityType`; no column additions or drops.
- **Specs**: five new capabilities, one modified capability (`ui-workspace`).
- **Docs**: `docs/DEMO-USER-MANUAL.md` (removed paid button, signup flow), `docs/TECHNICAL-MANUAL.md` (auth model, retention, timezone), `docs/discovery/security-findings.md` (close the cited entries, update `last_revalidated`).
- **Deployment**: requires the leaked app password to be revoked (already done) and a fresh `.env`; no downtime expected.
- **Security**: closes `SEC-01`, `SEC-02`, `SEC-04`, `SEC-05`, `SEC-06`, `SEC-11`, `SEC-14`, `SEC-15`, `SEC-16`, `SEC-17`, `SEC-18`, `SEC-19`, `SEC-20`, `SEC-23`, `SEC-24`. Defers `SEC-08` (object-level authorization) and `SEC-12`/`SEC-13` (audit and maker-checker) to their own changes, so authentication is complete but account-level scoping is not.
- **Risk**: `PROTECT` changes existing delete flows and their tests; closing signup removes a self-service path that demo users may rely on. Both are addressed in `design.md`.