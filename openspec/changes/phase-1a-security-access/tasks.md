# Tasks

## 1. Security test baseline

- [x] 1.1 Add `account_master/tests/tests_security_access.py` covering every route family: anonymous GET returns a redirect to login or 403/404 and never renders data. Verify the suite fails on the current code and names each unguarded route.
- [x] 1.2 Add the forged-header and CSRF cases: POST to the installment paid route with `HX-Request: true` and no session, and POST to the ECL provision route without a CSRF token. Verify both currently change data, so the tests fail loudly.

## 2. Authentication enforcement

- [x] 2.1 Add `LoginRequiredMiddleware` to `remedial/settings/base.py` and mark public routes (`@login_not_required` on allauth sign-in, logout, password reset, callbacks, and admin login) with a comment per entry. Verify `python manage.py check` passes and the 1.1 suite flips to green.
- [x] 2.2 Confirm static file serving and the admin login page stay reachable anonymously by adding a test for each. Verify both pass with the middleware enabled.
- [x] 2.3 Add `@login_required` and `@require_POST` to `generate_ecl_provision` and remove `@csrf_exempt`. Verify the 1.2 CSRF case returns 403 and an authenticated POST with a token still succeeds.
- [x] 2.4 Update `docs/TECHNICAL-MANUAL.md` with the authentication model (global default, opt-out allowlist) and verify the documented routes match `remedial/urls.py` and `base.py`.

## 3. Administrator-managed provisioning

- [x] 3.1 Override `is_open_for_signup` in `CustomAccountAdapter` to return `False`, remove the "Create an account" affordance from `account/login.html`, and override `account/signup_closed.html` on `base_auth.html` with an administrator-provisioning message. Verify a GET to the registration route creates no user, renders no registration form, and states that signup is closed.
- [x] 3.2 Remove the operational default from `User.role` and validate the chosen role in the provisioning path. Verify an account created without a role holds no role, that an unknown role is rejected by the provisioning form, and that an administrator can assign a role afterwards. Refusal of a role-less account on a data route is asserted by `role-required-read-access`, which owns that gate.
- [x] 3.3 Set roles explicitly in `seed_demo` and demo fixtures, and update `docs/DEMO-USER-MANUAL.md` with the provisioning path replacing self-registration. Verify the demo seed runs and the documented steps work against seeded data.

## 4. Remove manual payment assertion

- [x] 4.1 Delete the `mark_installment_paid` view, the `test_exempt_hx` decorator, and its route; remove the paid button and its HTMX wiring from templates. Verify `grep -rn "test_exempt_hx\|mark_installment_paid" .` returns no source hits and the 1.2 forged-header test passes.
- [x] 4.2 Remove `amount_paid`, `payment_date`, and `status` from `CompromiseInstallmentForm.fields` and render them read-only in the installment template. Verify a POST carrying those fields leaves stored values unchanged.
- [x] 4.3 Update `docs/DEMO-USER-MANUAL.md` to state that installment state comes from imported payment data, and verify no manual instruction references the removed action.

## 5. Small correctness fixes

- [x] 5.1 Remove the three duplicate `bulk_alert_action` route registrations so acknowledge/resolve/dismiss each have exactly one path. Verify `reverse()` resolves each bulk name and a POST reaches the handler.
- [x] 5.2 Normalize `Alert.EntityType.REMEDIAl_STRATEGY` to `REMEDIAL_STRATEGY` with a data migration for stored values. Verify the choice value equals `REMEDIAL_STRATEGY` and existing rows read back correctly.

## 6. Integration and delivery

- [x] 6.1 Run `make audit` and confirm the system check and full suite pass. Verify the output ends with the audit success line.
- [x] 6.2 Revalidate the register: mark `SEC-01`, `SEC-02`, `SEC-04`, `SEC-14`, `SEC-15`, `SEC-16`, `SEC-17`, `SEC-18` closed in `docs/discovery/security-findings.md` and update `last_revalidated`. Verify eight entries read `Status: CLOSED`.
- [x] 6.3 Verify the change touched only the files listed in `proposal.md` - Impact by inspecting `git status --porcelain`. Verify no unrelated path appears.

## Workflow follow-up

- Archive the change after review and a smoke test of login, provisioning, and read-only installment display.
- Open `phase-1b-operational-hardening` next; it closes the remaining Phase 1 entries (`SEC-05`, `SEC-06`, `SEC-11`, `SEC-19`, `SEC-20`, `SEC-23`, `SEC-24`).