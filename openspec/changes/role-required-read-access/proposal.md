# Proposal

## Why

`phase-1a-security-access` makes authentication global and removes the default operational role, so an administrator who creates an account without naming a role produces an authenticated user whose `role` is empty. Nothing refuses that user: `/reports/*`, the account list, the portfolio summary, the borrower and compromise lists, and search are guarded by `@login_required` only. An account provisioned with no authority can read the entire book.

This is the gap `phase-1a-security-access` recorded as unresolved in its `design.md` - Open Questions: its `access-control` scenario "Role is explicit at provisioning" requires that a role-less account cannot read banking data, and that change deliberately does not add the gate. This change adds it, and nothing else.

## What Changes

- **A role is required to use the workspace.** An authenticated user whose `role` is empty is refused with 403 on every borrower, loan, exposure, delinquency, strategy, compromise, litigation, alert, collection, escalation, notice, and report route, and on every state-changing route on those surfaces.
- **Self-service survives.** Sign-in, sign-out, password change and reset, email management, the profile page, and static assets stay reachable, so a role-less account can still identify itself, read that it holds no role, change its password, and log out.
- **The gate is global, not per-view.** Enforcement lives in one middleware placed after `AuthenticationMiddleware`, so a route added later is closed by default rather than open by default - the same inversion `phase-1a-security-access` applied to authentication.
- **`core-data-edit-access` narrows by one clause.** Its requirement "Non-administrators view core-mirrored records read-only" currently says list and detail views render "for every authenticated user". A role-less account is an authenticated user, so the requirement is restated to cover every authenticated user holding an assigned role.
- **Not in scope:** which role may read which surface. Every account holding any recognized role keeps exactly the access it has today. Object-level scoping, org units, and officer-to-account assignment remain `object-level-authorization-and-maker-checker`.
- **BREAKING:** a role-less authenticated account loses all workspace access until an administrator assigns a role. The 403 page's "Back to Dashboard" link is conditional, because a role-less user who follows it lands on a second 403.

## Capabilities

### New Capabilities

- `role-required-access`: requires an assigned role before an authenticated account may read or change banking data, while leaving the self-service account surface reachable, and defines what a role-less account sees instead.

### Modified Capabilities

- `core-data-edit-access`: "Non-administrators view core-mirrored records read-only" narrows from "every authenticated user" to every authenticated user holding an assigned role.

## Impact

- **Code**: `remedial/settings/base.py` (`MIDDLEWARE`), a new middleware module, `account_master/templates/account_master/403.html` (conditional return link), `account_master/templates/users/profile.html` (the assigned role and the no-role notice), and tests.
- **Schema**: none. `User.role` already permits an empty value once `phase-1a-security-access` removes the default; no field, choice, or migration changes here.
- **Specs**: one new capability, one modified capability.
- **Docs**: `docs/TECHNICAL-MANUAL.md` (the authorization model: authentication, then role presence, then per-surface role checks), `docs/DEMO-USER-MANUAL.md` (a role-less account is a provisioning state, not a usable login).
- **Dependencies**: requires `phase-1a-security-access` to be applied - it is what makes an empty role reachable and what supplies the global authentication default this gate sits behind. Per `docs/discovery/refactoring-roadmap.md`, `phase-1a-security-access` must be archived first.
- **Security**: closes the residual access gap left by `SEC-16` (self-registration granting an operational role) now that the role default is gone; leaves `SEC-08` (role-only authorization with no object scoping) to `object-level-authorization-and-maker-checker`.
- **Risk**: a deployment that creates users without a role locks those users out until an administrator assigns one. The 403 page must say so, or the first report is "the application is broken".
