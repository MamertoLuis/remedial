# Design

## Context

See `proposal.md` - Why. Constraints shaping the approach:

- The Phase 0 baseline (`docs/discovery/`) fixes the evidence: 16 register entries, with exact `path:line` citations at snapshot `0c324a1`.
- Django 6.0.2 provides `LoginRequiredMiddleware` and `login_not_required`, so blanket authentication does not require a per-view decorator sweep.
- 447 tests already exist; `make audit` is the delivery gate (`Makefile:33`).
- Instructions Part 15.16: the application must stay runnable after the stage.
- Working functionality must be preserved unless defective (Part 1.2). Only the behaviours the register names are changed.

## Goals / Non-Goals

**Goals:**

- Close `SEC-01`, `SEC-02`, `SEC-04`, `SEC-05`, `SEC-06`, `SEC-11`, `SEC-14`, `SEC-15`, `SEC-16`, `SEC-17`, `SEC-18`, `SEC-19`, `SEC-20`, `SEC-23`, `SEC-24` with tests that fail before and pass after.
- Make the default posture secure-by-construction: a newly added view is authenticated unless it opts out.
- Keep every route, form, and export that the change does not retire.

**Non-Goals:**

- Object-level or org-unit authorization (`SEC-08`), the audit event log (`SEC-12`), and maker-checker (`SEC-13`) — they need schema and policy work and are the next change.
- Payment modelling and reconciliation (`SEC-10`, `SEC-21`).
- KPI standardization (`SEC-25`).
- Template-level output encoding review (a coverage gap in `README.md`, not a finding).

## Decisions

### D1: Enforce authentication globally, opt out explicitly

Enable `django.contrib.auth.middleware.LoginRequiredMiddleware` in `base.py` and mark the genuinely public routes with `@login_not_required`: the allauth sign-in, password-reset, and callback routes, the admin login, and static assets.

*Why over a decorator sweep:* the register's four unauthenticated clusters exist precisely because enforcement was per-view. A global default inverts the failure mode — a forgotten decorator now leaves a route closed instead of open.

*Alternative considered:* audit every view and add `@login_required` (rejected: the same class of bug returns with the next view, and it cannot be enforced in review).

### D2: Close signup in the adapter, not by deleting the route

Override `is_open_for_signup` in `CustomAccountAdapter` (`account_master/adapter.py:5`) to return `False`, and remove signup affordances from templates. Keep `allauth.urls` mounted so login, logout, and password reset continue to work.

*Why over removing the URL:* allauth's URLconf is a single include; removing one route means reimplementing the include. The adapter is allauth's supported switch and is covered by the access-control scenarios.

*Alternative considered:* a custom adapter that allowed signup only for staff (rejected for now: admin-provisioned creation via the Django admin already exists and is simpler to test).

### D3: `PROTECT` on historical relations, `CASCADE` only where the child is operational

Change `on_delete` to `PROTECT` on 16 relations; retain `CASCADE` on three operational ones with a recorded justification.

| Retained `CASCADE` | Reason |
|---|---|
| `AlertRuleRecipient.alert_rule` | Through table for a rule; no historical value |
| `AlertRuleRecipient.user` | Routing preference, not evidence |
| `AlertLog.alert` | Alert lifecycle log; the alert itself is operational, and history of recovery data is unaffected |

Everything on the recovery plane — borrower, loan, exposure, delinquency, strategy, assessment, action, approval, litigation, collection activity, escalation state, notice, compromise, installment, provision — becomes `PROTECT`.

*Why `PROTECT` over a soft-delete flag on every model:* `PROTECT` is enforced by the database and cannot be bypassed by a view, admin action, or shell session; soft delete would need a custom manager on 20 models and would still permit a raw `delete()`.

*Alternative considered:* `RESTRICT` (rejected: `PROTECT` gives the clearer error message and matches the existing `StrategyApproval.approver` precedent at `account_master/models.py:550`).

### D4: Borrower removal becomes archival

Add `archived_at` (nullable) to `Borrower` and `LoanAccount`, a default manager excluding archived rows, and turn `delete_borrower` into an archive action. Keep the route name so the preserved-URL requirement holds, and change the effect and label.

*Why not delete the view:* the operation is legitimate; only the destruction is wrong. Archival preserves the URL name and the `ui-workspace` contract while satisfying the retention spec.

### D5: Delete the manual-paid path completely

Remove the `mark_installment_paid` view, the `test_exempt_hx` decorator, and the route. Remove `amount_paid`, `payment_date`, and `status` from `CompromiseInstallmentForm.fields`, and render them read-only in the template. Set the stored `status` only from the model default.

*Why complete removal rather than guarding it:* instructions 5.4 says remove the functionality, not restrict it. A guarded endpoint remains a future bypass.

### D6: Debug surfaces keyed to `DEBUG`, not to environment name

Wrap the `__debug__` include in `remedial/urls.py` with `if settings.DEBUG`. Remove the `debug-meta` route and its view. In `production.py`, exclude `debug_toolbar` from `INSTALLED_APPS` and from `MIDDLEWARE` explicitly rather than relying on `base.py` defaults.

*Why explicit exclusion in production:* production inherits `base.INSTALLED_APPS`; relying on "nobody adds it" is how the current state arose.

### D7: Timezone changed without rewriting stored timestamps

Set `TIME_ZONE = "Asia/Manila"` in `base.py`. `USE_TZ = True` already stores UTC instants, so existing rows keep their instants; only date derivation changes.

*Why not migrate data:* instants are correct; the bug was deriving calendar dates from UTC. Rewriting timestamps would corrupt them.

*Trade-off:* any code that compared a naive stored date to a UTC-derived date must be re-tested. The three tests that assert specific dates are updated deliberately, with the reason recorded in the test.

### D8: Lint gate scoped to correctness, not style

Add `ruff` with `F` (pyflakes) and `E9` (syntax/runtime errors) enabled, run in `make audit` before tests. Do not enable style rules in this change.

*Why narrow:* the goal is to catch undefined names and unused imports — the class of defect that produced the shadowed module and duplicate routes — without a 500-line reformat that obscures review.

### D9: Development commands move out of the discovered path

Move `load_dummy_*`, `test_snapshot`, `find_duplicates`, and the sample CSVs out of `management/commands/` into a non-discovered `management/dev/` package, imported only by an explicit `seed_demo` path.

*Why move rather than raise:* a command that exists and raises is still in `manage.py help` and still one settings edit from running. Moving it removes it from discovery entirely.

### D10: Duplicate routes collapse; typo normalized by data migration

Delete the three shadowed `bulk_alert_action` registrations and keep one route per action. Change `Alert.EntityType.REMEDIAl_STRATEGY` to `REMEDIAL_STRATEGY` with a data migration updating any stored `entity_type` value.

*Why a data migration:* the value is user-visible in alert filters and any stored row with the old value would stop matching.

## Risks / Trade-offs

- **`PROTECT` breaks existing delete flows and fixtures** → update fixtures to archive; the gating tests assert `ProtectedError`; the suite is the detector. This is the main source of churn.
- **Global login middleware locks out admin or static** → explicit allowlist for `admin/login`, allauth routes, and static; a test asserts each stays reachable.
- **Signup closure breaks demo onboarding** → documented admin provisioning path in `DEMO-USER-MANUAL.md`; `seed_demo` creates users directly, so demo seeding still works.
- **Timezone change flips date-sensitive tests** → update each failing assertion with a comment stating the Philippine-date expectation; do not "fix" by reverting the timezone.
- **Removing dependencies breaks an import** → `uv sync` and `make audit` must both pass; the removed three have zero import sites, verified in `architecture-inventory.md` §7.
- **Archival changes list contents** → default managers exclude archived rows, so list views change; templates and tests are updated together, and an "include archived" filter is out of scope for this change.
- **`ui-workspace` delta narrows a preserved-URL guarantee** → the exception requires the retired route to be named in this proposal, which it is.

## Migration Plan

1. Code and settings changes land with the migration that modifies `on_delete` (no data movement).
2. Additive `archived_at` columns ship nullable, so the migration is safe on live data.
3. The `Alert.EntityType` data migration is reversible by mapping back.
4. Timezone change deploys with the code; no data migration.
5. Rollback: reverse the migrations in order (`archived_at` drop, `on_delete` restore, typo revert), revert the middleware and adapter changes together. No data loss is possible because the change removes destructive paths — a revert is required to regain them.

## Open Questions

None blocking. Whether archived borrowers should be excluded from reports is deferred to the reporting change and does not alter this task breakdown.