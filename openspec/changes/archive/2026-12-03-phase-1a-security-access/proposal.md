# Proposal

## Why

`docs/instructions.md` Phase 1 is a hard gate before any production deployment, and the Phase 0 baseline shows it currently fails on access and payment integrity. An anonymous visitor can read the loan portfolio, the NPL report, the top-20 bad loans, and compromise agreements; anyone can self-register as an `ACCOUNT_OFFICER`; a POST carrying an `HX-Request` header marks any installment paid without a session or CSRF token; and an ECL provisioning endpoint accepts anonymous, CSRF-exempt writes.

This change is the first half of Phase 1. It is deliberately scoped to the access plane and the payment-assertion path — the defects that need no schema redesign — so it can be reviewed and deployed on its own. Data retention, production hardening, and the banking-date correction follow in `phase-1b-operational-hardening`.

## What Changes

- **Authentication is required for every banking-data route.** Reports, account list, portfolio summary, collection list, and compromise list/detail no longer render for anonymous visitors.
- **Self-service signup is closed.** Users are provisioned by an administrator, and a new account holds no operational role until one is assigned.
- **Manual payment assertion is removed.** The `mark_installment_paid` route and the `HX-Request` authentication/CSRF bypass are deleted; installment `amount_paid`, `payment_date`, and `status` stop being user-editable.
- **The ECL provision endpoint requires authentication and CSRF.**
- **Small correctness fixes.** Duplicate alert API routes collapse to one each, and the `Alert.EntityType` value typo is normalized.
- **BREAKING:** the `mark_installment_paid` URL no longer exists; `/accounts/signup/` is removed; unauthenticated requests to the affected routes now redirect to login.

## Capabilities

### New Capabilities

- `access-control`: authenticates every banking-data request, requires administrator-managed account provisioning, and enforces authorization server-side so no route, URL, or header bypasses a check.
- `installment-integrity`: makes installment paid state a function of recorded source data only — no user, view, or form may assert or edit a payment.

### Modified Capabilities

- `ui-workspace`: two requirements change. "Restyle preserves functional behavior" gains an explicit exception for endpoints retired by a capability change, and "Destructive actions confirm first" drops marking an installment paid from its enumerated list because that action no longer exists.

## Impact

- **Code**: `remedial/settings/base.py`, `remedial/urls.py`, `account_master/adapter.py`, `account_master/{urls.py,context_processors.py,views/*}`, `account_master/models.py` (`Alert.EntityType`), `reporting/views.py`, `users/models.py` (`User.role` default), `compromise_agreement/{views.py,forms.py,urls.py}`, and the affected templates (account, alert list, compromise).
- **Schema**: two `AlterField`s - the `Alert.EntityType` choice and the `User.role` default - plus one data migration normalizing stored `entity_type` values; no table additions or drops.
- **Tests**: new `account_master/tests/tests_security_access.py` and `compromise_agreement/tests/tests_installment_integrity.py`, plus fixture updates in the suites that relied on the removed role default, the previously unauthenticated routes, or the editable installment fields.
- **Specs**: two new capabilities, one modified capability (`ui-workspace`).
- **Docs**: `docs/DEMO-USER-MANUAL.md` (provisioning instead of signup, derived installment state), `docs/TECHNICAL-MANUAL.md` (authentication model), `docs/DESIGN.md` (route inventory without the retired paid route), and `docs/discovery/security-findings.md` (eight entries revalidated closed).
- **Security**: closes `SEC-01`, `SEC-02`, `SEC-04`, `SEC-14`, `SEC-15`, `SEC-16`, `SEC-17`, `SEC-18`. Leaves `SEC-05` (debug in production), `SEC-06` (cascade), `SEC-11` (timezone), and the hygiene entries to `phase-1b`.
- **Risk**: closing signup removes the "Create an account" link from the login page. The demo manual never instructs self-registration — it documents four seeded users — so the documented path is unaffected. **Residual:** a role-less account is not refused on read routes — `/reports/*` and the account list are guarded by `@login_required` only. This change therefore asserts provisioning mechanics only: no self-service account, and no default operational role applied at creation. Refusing a role-less account on a data route is the separate capability `role-required-access` in `role-required-read-access`, which the roadmap now orders as `[1a.1]` before `[1b]`. See `design.md` - D7.