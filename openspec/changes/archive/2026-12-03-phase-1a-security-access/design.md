# Design

## Context

See `proposal.md` - Why. Constraints:

- Django 6.0.2 provides `LoginRequiredMiddleware` and `login_not_required`, so blanket authentication does not need a per-view decorator sweep.
- `docs/discovery/security-findings.md` pins each defect to `path:line` at snapshot `0c324a1`.
- 447 tests exist; `make audit` is the gate (`Makefile:33`). The application must stay runnable (instructions 15.16).
- `phase-1b-operational-hardening` handles retention, debug surfaces, dependencies, and the timezone; this design must not depend on those.

## Goals / Non-Goals

**Goals:**

- Close `SEC-01`, `SEC-02`, `SEC-04`, `SEC-14`, `SEC-15`, `SEC-16`, `SEC-17`, `SEC-18` with tests that fail before and pass after.
- Make the default posture secure-by-construction: a newly added view is authenticated unless it opts out.
- Preserve every route, form, and export this change does not retire.

**Non-Goals:**

- Retention and `PROTECT` (`SEC-06`), debug-surface removal (`SEC-05`), timezone (`SEC-11`), dependency pruning (`SEC-19`), lint gate (`SEC-20`), dev commands (`SEC-24`) — all in `phase-1b`.
- Object-level authorization (`SEC-08`), audit event log (`SEC-12`), maker-checker (`SEC-13`) — later changes.
- Payment modelling (`SEC-10`, `SEC-21`).

## Decisions

### D1: Enforce authentication globally, opt out explicitly

Enable `LoginRequiredMiddleware` in `base.py` and mark the genuinely public routes with `@login_not_required`: allauth sign-in, logout, password reset, and callbacks; the admin login view; static assets.

*Why:* the four unauthenticated clusters exist precisely because enforcement was per-view. A global default inverts the failure mode — a forgotten decorator now leaves a route closed instead of open.

*Alternative rejected:* audit every view and add `@login_required` — the same class of bug returns with the next view and cannot be enforced in review.

### D2: Close signup in the adapter and give the closed page a real template

Override `is_open_for_signup` in `CustomAccountAdapter` (`account_master/adapter.py`) to return `False`, remove signup affordances from templates, and override `account/signup_closed.html` so the route renders inside `base_auth.html` with an administrator-provisioning message. Keep `allauth.urls` mounted so login, logout, and password reset keep working.

*Why:* the adapter is allauth's supported switch and leaves the URLconf intact. `CloseableSignupMixin.closed()` (`allauth/account/mixins.py:123`) returns a **200** rendering `account/signup_closed.html`; the project overrides every other account template but not that one, so without an override the retired flow becomes the only account page falling back to `allauth/layouts/base.html` — a bare, unstyled shell. The spec therefore asserts behavior (no account created, no registration form, an explanatory message) rather than a status code, because the status code is a UX choice and the behavior is the security property.

*Alternatives considered:* (a) raise `ImmediateHttpResponse(redirect("account_login"))` from `is_open_for_signup` — permitted by the adapter docstring and caught by `CloseableSignupMixin.dispatch`, but it returns a 302 that explains nothing; (b) shadow the route with a 404 view registered before `include("allauth.urls")` — Django matches urlpatterns in order, so this needs no URLconf reimplementation, but a 404 reports a deliberate policy decision as a missing resource. Both satisfy a status-code assertion while telling the user less than the closed page does.

### D3: Role assignment becomes explicit at provisioning

Remove the operational default from `User.role` so a newly created account holds no role until an administrator assigns one, and have the provisioning path validate that the chosen role is a recognized value.

*Why:* the current default means account creation is itself a privilege grant. Removing the default makes provisioning a deliberate act and makes the `access-control` scenario testable.

*Trade-off:* `seed_demo` and demo fixtures must set roles explicitly; they are updated in the same group.

### D4: Delete the manual-paid path completely

Remove the `mark_installment_paid` view, the `test_exempt_hx` decorator, and the route; remove `amount_paid`, `payment_date`, and `status` from `CompromiseInstallmentForm.fields`; render them read-only in the template. The stored status stays at the model default until `payment-transaction-foundation` derives it.

*Why delete rather than guard:* instructions 5.4 says remove the functionality. A guarded endpoint remains a future bypass.

### D5: ECL provisioning joins the authenticated surface

Add `@login_required` and `@require_POST` to `generate_ecl_provision` and drop `@csrf_exempt`.

*Why:* it is a state-changing write that currently requires no session and no token. There is no legitimate anonymous caller; the endpoint is reached from the account detail page.

### D6: Duplicate routes collapse; typo normalized by data migration

Delete the three shadowed `bulk_alert_action` registrations, keeping one path per action. Change `Alert.EntityType.REMEDIAl_STRATEGY` to `REMEDIAL_STRATEGY` with a data migration updating stored `entity_type` values.

*Why a data migration:* the value is user-visible in alert filters; stored rows with the old value would stop matching after the choice change.

### D7: Role-presence enforcement is a separate capability

The read refusal for a role-less account is not implemented here. D3 removes the operational default, so an account can hold an empty role, but nothing in this change gates the read surfaces: `/reports/*` and the account list carry `@login_required` only, and object-level authorization is a Non-Goal deferred to `object-level-authorization-and-maker-checker`.

*Why split:* a role-presence gate is a new global middleware with its own allowlist and its own forbidden-page contract, and folding it into this change would double the review surface of an otherwise mechanical security pass. It is specified as the added capability `role-required-access` in `role-required-read-access`, which `docs/discovery/refactoring-roadmap.md` orders as `[1a.1]` — after this change and before `[1b]`.

*Consequence for this change's specs:* the `access-control` requirement "Administrator-managed account provisioning" asserts provisioning mechanics only — no self-service account, and no default operational role applied at creation. It no longer claims that a role-less account is refused on a data route; `role-required-access` owns that assertion.

## Risks / Trade-offs

- **Global login middleware locks out admin login or static assets** → explicit allowlist for both, plus a test asserting each stays reachable anonymously.
- **Signup closure breaks demo onboarding** → the demo manual documents four seeded users and never instructs self-registration, so the only affordance lost is the "Create an account" link on the login page; `seed_demo` already assigns roles explicitly in `seed_users()`.
- **Removing the paid button breaks a demo script** → the demo manual is updated in the same group; the installments page keeps rendering, just read-only.
- **`ui-workspace` preserved-URL requirement narrows** → the exception requires the retired route to be named in this proposal, which it is.
- **Typo migration touches live rows** → reversible mapping; no data is deleted.

## Migration Plan

1. `AlterField` for the `Alert.EntityType` choices, then the data migration normalizing stored values. Both reversible.
2. Role-default change: no column change, so no data migration; existing rows keep their stored role. Demo fixtures set roles explicitly.
3. Code and settings deploy together; no downtime. Rollback: revert the middleware/adapter changes and reverse the two migrations in order.

## Open Questions

None blocking. The former open question — role-less read access — is resolved by D7: the assertion moved to `role-required-access` in `role-required-read-access`, and `docs/discovery/refactoring-roadmap.md` records the split as `[1a.1]`.

Whether archived and role-less accounts should appear in admin lists belongs to the retention and authorization changes respectively.