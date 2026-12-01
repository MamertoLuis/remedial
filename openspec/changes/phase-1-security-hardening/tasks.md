# Tasks

## 1. Security test baseline

- [ ] 1.1 Add `account_master/tests/tests_security_access.py` covering every route family: anonymous GET returns a redirect to login or 403/404 and never renders data. Verify the suite fails on the current code and names each unguarded route in its failure output.
- [ ] 1.2 Add the forged-header and CSRF cases: POST to the installment paid route with `HX-Request: true` and no session, and POST to the ECL provision route without a CSRF token. Verify both currently change data, so the tests fail loudly.
- [ ] 1.3 Add `account_master/tests/tests_security_retention.py` asserting `ProtectedError` for deleting a borrower with accounts, a loan account with exposures, and a strategy with a compromise. Verify it fails today (cascade succeeds).

## 2. Authentication enforcement

- [ ] 2.1 Add `LoginRequiredMiddleware` to `remedial/settings/base.py` and mark the public routes (`@login_not_required` on allauth sign-in, password reset, callbacks, admin login) with a comment block explaining each. Verify `python manage.py check` passes and the group 1.1 suite flips to green.
- [ ] 2.2 Confirm static file serving and the admin login page remain reachable anonymously by adding a test for each. Verify both tests pass with the middleware enabled.
- [ ] 2.3 Add `@login_required` and `@require_POST` to `generate_ecl_provision`, remove `@csrf_exempt`, and confirm the forged-request test from 1.2 now returns a redirect or 403. Verify the endpoint still succeeds for an authenticated admin POST with a token.
- [ ] 2.4 Update `docs/TECHNICAL-MANUAL.md` with the authentication model (global default, opt-out allowlist) and verify the documented routes match `remedial/urls.py` and `remedial/settings/base.py`.

## 3. Administrator-managed provisioning

- [ ] 3.1 Override `is_open_for_signup` in `CustomAccountAdapter` to return `False` and remove signup affordances from templates. Verify a GET to the registration route creates no user and returns not-found or a redirect.
- [ ] 3.2 Make role assignment explicit at provisioning: remove the `ACCOUNT_OFFICER` default from `User.role` (or guard it) so a newly created user holds no operational role until an administrator assigns one. Verify a role-less user is refused on a data route and an administrator can assign the role afterwards.
- [ ] 3.3 Update `docs/DEMO-USER-MANUAL.md` with the administrator provisioning path replacing self-registration, and verify the documented steps work against the seeded demo data.

## 4. Remove manual payment assertion

- [ ] 4.1 Delete the `mark_installment_paid` view, the `test_exempt_hx` decorator, and its route; remove the paid button and its HTMX wiring from templates. Verify `grep -rn "test_exempt_hx\|mark_installment_paid" .` returns no source hits and the 1.2 forged-header test passes.
- [ ] 4.2 Remove `amount_paid`, `payment_date`, and `status` from `CompromiseInstallmentForm.fields` and render them read-only in the installment template. Verify a POST carrying those fields leaves the stored values unchanged.
- [ ] 4.3 Update `docs/DEMO-USER-MANUAL.md` to remove the paid workflow and state that installment state comes from imported payment data, and verify no manual instruction references the removed action.

## 5. Historical retention

- [ ] 5.1 Change `on_delete` to `PROTECT` on the 16 recovery-plane relations listed in `design.md` D3 and add a migration; record the three retained `CASCADE` relations with a comment in the model. Verify `python manage.py makemigrations --check` is clean and the 1.3 retention tests pass.
- [ ] 5.2 Add nullable `archived_at` to `Borrower` and `LoanAccount`, a default manager excluding archived rows, and turn `delete_borrower` into an archive action keeping the route name. Verify archiving hides the borrower from active lists while its history and attribution remain readable.
- [ ] 5.3 Update fixtures and tests that relied on cascading deletes so they archive instead. Verify `make test` passes with no `ProtectedError` leaking into unrelated tests.
- [ ] 5.4 Document archival and the refusal rule in `docs/TECHNICAL-MANUAL.md`, and verify the documented retention matrix matches the model `on_delete` values.

## 6. Production hardening

- [ ] 6.1 Gate the `__debug__` include in `remedial/urls.py` behind `settings.DEBUG`, delete the `debug-meta` route and view, and exclude `debug_toolbar` from production `INSTALLED_APPS` and `MIDDLEWARE`. Verify a production-settings test resolves neither route and production middleware contains no debug entry.
- [ ] 6.2 Remove `celery`, `djangorestframework`, and `django-extensions` from `pyproject.toml`, run `uv sync`, and confirm no import breaks. Verify `make audit` passes and `uv tree` no longer contains the broker stack.
- [ ] 6.3 Add `ruff` with the `F` and `E9` rule sets, a `lint` target, and wire it into `make audit` ahead of tests. Verify a deliberately introduced undefined name fails `make audit`.
- [ ] 6.4 Move `load_dummy_*`, `test_snapshot`, `find_duplicates`, and the sample CSVs out of `management/commands/` into a non-discovered `management/dev/` package. Verify `python manage.py help` no longer lists them and `seed_demo` still works.
- [ ] 6.5 Align `AGENTS.md` with the OpenSpec workflow actually in use: replace `.specs/` paths with `openspec/`, drop the nonexistent `make sync`, and point skills at `.pi/skills/`. Verify no instruction references a path that does not exist.

## 7. Banking date

- [ ] 7.1 Set `TIME_ZONE = "Asia/Manila"` in `base.py` and update the date-sensitive tests with an explicit Philippine-date expectation. Verify a frozen-time test at 17:00 PHT stores the Philippine date and `make test` passes.
- [ ] 7.2 Document the business-date rule and its effect on cut-offs in `docs/TECHNICAL-MANUAL.md`, and verify the document names `Asia/Manila` consistently.

## 8. Small correctness fixes

- [ ] 8.1 Remove the three duplicate `bulk_alert_action` route registrations so each of acknowledge/resolve/dismiss has exactly one path. Verify `reverse()` resolves each bulk name and a POST reaches the handler.
- [ ] 8.2 Normalize `Alert.EntityType.REMEDIAl_STRATEGY` to `REMEDIAL_STRATEGY` with a data migration for stored values. Verify the choice value equals `REMEDIAL_STRATEGY` and existing rows read back correctly.

## 9. Integration and delivery

- [ ] 9.1 Run `make audit` and confirm the system check, lint, and full suite pass. Verify the output ends with the audit success line.
- [ ] 9.2 Revalidate the register: update each closed `SEC-nn` entry and `last_revalidated` in `docs/discovery/security-findings.md`, and confirm no in-scope entry remains open. Verify `grep -c "Status: CLOSED"` accounts for all 16.
- [ ] 9.3 Verify the change touched only the files listed in `proposal.md` - Impact by inspecting `git status --porcelain`. Verify no unrelated path appears.

## Workflow follow-up

- Archive the change after review and after the manual smoke test of login, provisioning, and installment display.
- Open `data-integrity-constraints-and-snapshots` next; it is the only unblocked successor in `docs/discovery/refactoring-roadmap.md`.