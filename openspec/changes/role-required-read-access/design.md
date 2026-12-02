# Design

## Context

See `proposal.md` - Why. Constraints:

- `phase-1a-security-access` installs `LoginRequiredMiddleware` and removes the default from `User.role`, so an authenticated account with `role = ""` becomes reachable. This change sits behind that gate and does not re-implement authentication.
- Django 6.0.2. `User.role` is a `CharField` with choices; after `phase-1a` it has no default, and Django does not validate choices on `save()`, so the empty string is the observable "no role" state.
- `account_master/decorators.py` already provides `system_admin_required`, `officer_required`, and `manager_required`, and `account_master/views/delinquency.py` gates by role inline. Those stay; they answer "which role", not "any role".
- `account_master/templates/account_master/403.html` exists and extends `base.html`, so it renders inside the workspace shell with a hard-coded "Back to Dashboard" link.
- 447 tests; `make audit` is the gate.

## Goals / Non-Goals

**Goals:**

- One enforcement point that a newly added route inherits without being touched.
- A role-less account can still identify itself, change its password, and end its session.
- The refusal explains itself and does not link to a page that refuses again.

**Non-Goals:**

- Which role may read which surface, object-level scoping, org units, officer-to-account assignment — `object-level-authorization-and-maker-checker`.
- Changing the role choice list, adding a "pending" role value, or adding an approval flow for role assignment.
- Hiding navigation items per role; the sidebar keeps rendering per `ui-workspace`.

## Decisions

### D1: A middleware, not a decorator sweep

Add `RoleRequiredMiddleware` after `AuthenticationMiddleware`, refusing any authenticated request whose `user.role` is empty. No view is decorated.

*Why:* the same inversion `phase-1a` applied to authentication. A per-view decorator leaves a forgotten route open; a global default leaves it closed. A middleware also cannot be bypassed by a template or a new URLconf include.

*Alternative rejected:* adding `@role_required` to every banking view — reintroduces the bug class this whole phase exists to remove, and cannot be enforced in review.

### D2: The trigger is an empty role string, nothing else

The middleware refuses when `request.user.is_authenticated and not request.user.role`. It does not consult `is_superuser`, `is_staff`, or the choice list.

*Why:* `is_superuser` is a break-glass authority that belongs to the admin site, not the workspace. Exempting it would create a privileged path outside the role model that no spec describes and that `self-service-profile` already contradicts (it requires role and `is_staff` to agree). Treating any non-empty string as a role — including a legacy value not in the choice list — keeps the middleware from becoming a second, divergent source of role validation.

*Consequence:* a fresh `createsuperuser` account is refused in the workspace until an administrator assigns it a role. The admin site stays reachable (D3), so the escape hatch is one page away, and `seed_demo` already assigns roles explicitly.

### D3: Exemption is an explicit, commented allowlist

The middleware allows requests whose resolved view belongs to `allauth`, `django.contrib.admin`, or Django's static-file serving, plus the URL names for the profile page, sign-out, and password change/reset — one comment per entry, mirroring `phase-1a`'s authentication allowlist.

*Why an allowlist rather than "banking routes only":* a deny-list fails open on every route added later. The exemption set is small, stable, and each entry maps to a requirement scenario.

*Why module prefixes for allauth and admin rather than enumerating their URL names:* those are third-party URLconfs whose name list changes on upgrade; the package is the stable boundary. The project-owned exemptions are enumerated by name so a reviewer sees exactly what a role-less account can reach.

*Alternative rejected:* reusing `login_not_required` from `phase-1a` — that marker answers "may an anonymous visitor reach this", which is a different question, and conflating them would let a future public page silently grant workspace access to role-less accounts.

### D4: The forbidden page states the missing requirement and drops the dead link

`403.html` renders "Back to Dashboard" only when the current account holds a role; otherwise it links to the profile page and states that an assigned role is required. The view passes `required_roles="an assigned role"` for this case.

*Why:* the current page hard-codes a dashboard link, and the dashboard is itself a workspace route, so a role-less account would be refused twice with no way forward. The profile page is the only page it can load, and it is where the account learns what is wrong.

### D5: Middleware order is authentication, then role

`LoginRequiredMiddleware` (from `phase-1a`) precedes `RoleRequiredMiddleware`, both after `AuthenticationMiddleware`.

*Why:* anonymous requests are redirected to sign-in rather than shown a forbidden page, which preserves `phase-1a`'s behavior and its tests. The reverse order would also work — the role check passes anonymous requests through — but the explicit order documents the intent and keeps the redirect as the first answer for an unauthenticated client.

*Cost:* none measurable. `phase-1a`'s middleware already evaluates `request.user.is_authenticated`, so the user row is loaded once and `role` is an attribute read, not a query.

## Risks / Trade-offs

- **Test churn** → many of the 447 tests create users without a role, and every workspace request in them now returns 403. Mitigation: a single test helper that creates a user with an explicit role, adopted in the same group; a 403 in an unrelated test is treated as a missing role in its fixture, never as a reason to exempt a route.
- **Lockout of existing accounts** → a database with role-less users loses their access on deploy. Mitigation: the migration plan audits `User.objects.filter(role="")` before deploy and assigns roles; the 403 page tells the affected user what happened.
- **Allowlist drift** → a future public page that forgets the allowlist becomes unreachable for role-less accounts only, which is the safe direction; a future banking page that is wrongly allowlisted is the unsafe direction. Mitigation: the allowlist is enumerated by name with a comment per entry and a test that each name resolves.
- **Role values outside the choice list** → a legacy or hand-edited value grants access because it is non-empty. Accepted: this change tests presence, not validity; validating role values belongs to the provisioning path in `phase-1a` and to `object-level-authorization-and-maker-checker`.
- **Superuser papercut** → a fresh `createsuperuser` account cannot read the workspace until a role is assigned. Accepted and documented in `docs/TECHNICAL-MANUAL.md`; the admin site remains reachable.

## Migration Plan

1. Before deploy, run `User.objects.filter(role="").values_list("username", flat=True)` against the target database and assign a role to every account that needs workspace access. Accounts left role-less keep only the self-service surface.
2. Deploy the middleware, the settings entry, and the `403.html` change together. No migration, no data change.
3. Rollback: remove the middleware from `MIDDLEWARE` and revert the template. No state to unwind; role values assigned in step 1 stay valid.

## Open Questions

None blocking. Whether the admin user list should filter by "no role assigned" is a provisioning convenience that belongs with the role-assignment path, not here.
