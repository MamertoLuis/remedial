# Tasks

## 1. Denial baseline

- [ ] 1.1 Add `account_master/tests/tests_role_required_access.py` with one case per route family - management reports, account list, portfolio summary, borrower list and detail, compromise list and detail, search, alert list, litigation queue, approval queue - asserting that an authenticated account with an empty role receives 403 and no record data. Verify the suite fails today and names each unguarded route.
- [ ] 1.2 Add the self-service cases to the same module: the profile page returns 200 and states that no role is assigned, sign-out succeeds, and a static asset returns 200. Verify the profile case fails today, and record that the sign-out and static cases already pass so they guard against the middleware overreaching.

## 2. Role gate

- [ ] 2.1 Add `RoleRequiredMiddleware` in `account_master/middleware.py` refusing an authenticated request whose `role` is empty, with an explicit allowlist for the profile page, sign-out, password change and reset, the `allauth` and `django.contrib.admin` packages, and static assets - one comment per entry. Register it in `remedial/settings/base.py` after `AuthenticationMiddleware` and after `LoginRequiredMiddleware`. Verify `python manage.py check` passes and the 1.1 suite flips to green.
- [ ] 2.2 Add tests asserting every allowlisted URL name resolves and stays reachable for a role-less account, and that a role-holding account keeps its access: an ACCOUNT_OFFICER reads a management report, a BOARD_MEMBER opens a strategy list and detail page. Verify both pass with no route exempted beyond the allowlist.
- [ ] 2.3 Document the authorization model in `docs/TECHNICAL-MANUAL.md` - authentication, then role presence, then per-surface role checks - including that a `createsuperuser` account must hold a role to use the workspace while the admin site stays reachable. Verify the documented middleware order matches `MIDDLEWARE` and the documented exemptions match the middleware's allowlist constant.

## 3. Self-service surface

- [ ] 3.1 Add the account role to the profile page's Account Info section and an explicit "no role assigned" notice when the role is empty. Verify the 1.2 profile case passes and the page renders for a role-less account.
- [ ] 3.2 Update `docs/DEMO-USER-MANUAL.md` to state that a role-less account is a provisioning state rather than a usable login, and that an administrator assigns the role. Verify no documented step asks a role-less user to open a workspace page.

## 4. Forbidden page

- [ ] 4.1 Make the return link in `account_master/templates/account_master/403.html` conditional: dashboard when the account holds a role, profile otherwise, and pass `required_roles="an assigned role"` for the role-less refusal. Verify a role-less refusal links to the profile page and never to the dashboard, and a role-holding refusal renders as before.

## 5. Fixture adaptation

- [ ] 5.1 Add a test helper that creates a user with an explicit role, and adopt it in every test that creates a user without one. Verify `make test` passes with no 403 caused by a role-less fixture, and that no route was added to the allowlist to make a test pass.

## 6. Integration and delivery

- [ ] 6.1 Run `make audit` and confirm the system check and the full suite pass. Verify the output ends with the audit success line.
- [ ] 6.2 Confirm the change needs no migration: `python manage.py makemigrations --check` is clean, because `User.role` already accepts an empty value once `phase-1a-security-access` removes the default. Verify the command reports no changes.
- [ ] 6.3 Verify the change touched only the files listed in `proposal.md` - Impact by inspecting `git status --porcelain`. Verify no unrelated path appears.

## Workflow follow-up

- Apply only after `phase-1a-security-access` is archived: that change makes an empty role reachable and installs the authentication middleware this gate sits behind.
- Before deploying, run `User.objects.filter(role="").values_list("username", flat=True)` against the target database and assign a role to every account that needs workspace access.
- Archive the change after review and a smoke test of a role-less sign-in (profile only), an administrator assigning a role, and that account then reading a report.
- Done: `phase-1a-security-access` `design.md` D7 records this change as the resolution of the role-less read-access gap, and `docs/discovery/refactoring-roadmap.md` orders this change as `[1a.1]` between `[1a]` and `[1b]`.
