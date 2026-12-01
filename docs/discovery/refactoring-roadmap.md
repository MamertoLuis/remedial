# Refactoring Roadmap

Covers the Phase 1-5 decomposition required by `docs/instructions.md` Part 15. This is an **input** to each change, not an approval: every change below still gets its own proposal, delta specs, design, and tasks.

## Blocking rule

No change in this roadmap may start until every change listed in its **Depends on** field has been archived. Within a change, implement one approved slice at a time. Instructions Part 15: *"Implement one approved change at a time"* and *"Before starting a new phase, report completed work, outstanding defects, test results, and migration status."*

## Ordering

```
  [1] phase-1-security-hardening
        |
        +--> [2] data-integrity-constraints-and-snapshots
        |         |
        |         v
        |    [3] payment-transaction-foundation
        |         |
        |         +--> [6] reporting-kpi-standardization
        |         |
        +--> [4] object-level-authorization-and-maker-checker
                  |
                  +--> [5] business-logic-service-extraction
                            |
                            v
                       [7] institution-configuration-and-connector-abstraction
```

[4] may run in parallel with [2]+[3] once [1] is archived. [5] needs [3] (payment service to extract around) and [4] (scoping hooks in services). [6] needs [3] because recovery and collection-efficiency metrics require payment transactions. [7] is last because it touches every layer that [1]-[6] reshape.

---

## 1. `phase-1-security-hardening`

**Phase:** 1 · **Closes:** SEC-01, SEC-02, SEC-04, SEC-05, SEC-06, SEC-11, SEC-14, SEC-15, SEC-16, SEC-17, SEC-18, SEC-19, SEC-20, SEC-23, SEC-24 · **Depends on:** —

> SEC-03 was closed out-of-band on 2026-12-02: the credential was removed from source in `ef8f1ad` and the app password was revoked by the owner. This change no longer carries it.

**Problem statement.** Anonymous visitors can read the full loan portfolio, NPL reports, and compromise data (SEC-01, SEC-02); anyone can self-register as an Account Officer (SEC-16); a header-forgotten endpoint fabricates paid installments (SEC-04); and deleting one borrower erases the entire recovery history (SEC-06).

**Business justification.** Instructions Part 13 forbids production deployment before Phase 1 security passes. Every other change would be built on an access control model that does not yet exist.

**Scope.** Authentication on all data routes; signup closure; removal of `mark_installment_paid` and the `HX-Request` bypass; removal of the installment financial form fields; removal of debug routes and toolbar from production; `PROTECT` on historical relations; `Asia/Manila`; CSRF and auth on the ECL endpoint; duplicate-route and typo fixes; dependency pruning; lint gate; governance-doc correction; dev-command gating. Not in scope: object-level authorization (change 4), payment modelling (change 3), referential redesign beyond `on_delete`.

**Affected applications and files.**

- `remedial/urls.py`, `remedial/settings/base.py`, `remedial/settings/production.py`, `remedial/settings/development.py`
- `account_master/urls.py`, `account_master/views/*.py`, `account_master/models.py`, `account_master/decorators.py`, `account_master/management/commands/*`
- `compromise_agreement/views.py`, `compromise_agreement/forms.py`, `compromise_agreement/urls.py`, `compromise_agreement/models.py`
- `reporting/views.py`, `users/` (signup policy), `Makefile`, `pyproject.toml`, `.gitignore`, `AGENTS.md`, `docs/DEMO-USER-MANUAL.md`, `docs/TECHNICAL-MANUAL.md`

**Proposed technical solution.** Introduce a `LoginRequiredMiddleware` or a uniform decorator applied per view with an explicit allowlist for `/accounts/*`; disable allauth signup and replace with admin invitation or allauth's admin-managed flow. Delete `test_exempt_hx` and the route. Make `amount_paid`, `payment_date`, `status` non-editable and derived. Move debug routes behind `if settings.DEBUG`. Set `TIME_ZONE = "Asia/Manila"`. Change `on_delete` to `PROTECT` for the 19 CASCADE relations listed in `data-model-assessment.md` §2, keeping child-of-aggregate cascades where the parent is not historical (for example `AlertLog`). Add `ruff` to `make audit`. The leaked app password was removed and revoked on 2026-12-02 (SEC-03, closed out-of-band).

**Data migration implications.** One migration changing `on_delete` only (no data movement). The `Alert.EntityType` value fix needs a data migration if rows contain the typo. `TIME_ZONE` change does not rewrite stored UTC timestamps; report cut-offs shift by design. No destructive migration; rollback is a reverse migration, safe because `on_delete` is not data.

**Security implications.** This is the security change. Positive: closes 4 CRITICAL and 6 HIGH entries. Residual risk: object-level scoping still absent (SEC-08), so any authenticated user with a role still sees all accounts — mitigations are role minimization and signup closure, and change 4 follows immediately.

**Testing requirements.** Per Part 14: anonymous access to every route returns 302/403; board member cannot mutate; forged `HX-Request` POST returns 404; `ProtectedError` on borrower/strategy delete; `IntegrityError` not applicable here; signup route returns 404/redirect; production settings expose no `__debug__` or `debug-meta`; `reverse()` for each formerly duplicated alert route; timezone test at 17:00 PHT.

**Acceptance criteria.** `make audit` green; zero CRITICAL entries revalidate as closed; `grep -rn "csrf_exempt" --include=*.py .` returns only intentional, authenticated, documented cases; deleting a borrower with history fails; `/reports/` requires login.

**Dependencies.** None. Must archive before any other change starts.

**Risks and rollback.** Risk: `PROTECT` breaks existing delete flows and tests. Mitigation: replace hard delete with archival in the same change and update `delete_borrower` to a no-op/archive action. Rollback: revert the migration and the view decorators together; no data loss is possible because the change removes destructive paths.

---

## 2. `data-integrity-constraints-and-snapshots`

**Phase:** 2 · **Closes:** SEC-07, SEC-09 · **Depends on:** 1

**Problem statement.** No database-level constraint exists for balances, DPD, dates, or classification (SEC-09), and the snapshot uniqueness rules prevent valid `EVENT` and `MONTH_END` rows on the same date (SEC-07), making historical accuracy unenforceable.

**Business justification.** Part 6.3 and 6.2 are prerequisites for trustworthy reporting and for payment reconciliation: change 3 cannot match payments against snapshots whose uniqueness is undefined.

**Scope.** Check constraints on all monetary/DPD/date fields; widen `Exposure` and `DelinquencyStatus` uniqueness to include `snapshot_type`; add `CORRECTED` snapshot type if the instructions' four categories are to be represented; backfill/normalize existing rows violating the new rules. Not in scope: payment model, authorization, KPI formulas.

**Affected applications and files.** `account_master/models.py`, `account_master/migrations/` (new), `account_master/services/main.py` (validation messages), `account_master/services/csv_import.py`, `account_master/services/iaccs/*`, `account_master/tests/tests_models_financial.py`, `account_master/tests/tests_services_core_financial.py`.

**Proposed technical solution.** `CheckConstraint(Q(principal_outstanding__gte=0))` and equivalents; `CheckConstraint(Q(days_past_due__gte=0))`; `CheckConstraint(Q(maturity_date__gte=F("booking_date")))`; replace the two `UniqueConstraint`s with `["account", "as_of_date", "snapshot_type"]`. Reuse the existing `UniqueConstraint`/`Index` style in `Meta` (`account_master/models.py:725`-`:736`) so the migration is mechanical.

**Data migration implications.** Additive constraints require a pre-flight audit for existing violations; run the audit as a management command in the change and record counts before migrating. Widening uniqueness is non-destructive. Rollback: reverse migration drops constraints; no data is rewritten except normalized typo values, which are reversible.

**Security implications.** Positive integrity effect: negative balances and inverted dates become unstorable, closing a tampering vector for any authenticated writer. No new access surface.

**Testing requirements.** `IntegrityError` for negative balance, negative DPD, inverted dates, empty classification; `EVENT` + `MONTH_END` coexist; existing import contract tests still pass; a test asserting the pre-flight audit command reports zero violations on a clean database.

**Acceptance criteria.** All constraints present in `\d` output for Postgres; deliberate violations rejected; the `csv-import` contract tests remain green; no snapshot test regresses.

**Dependencies.** Change 1 (PROTECT and the timezone fix) must be archived first so constraint work is not tangled with auth work.

**Risks and rollback.** Risk: production data already violates constraints, blocking the migration. Mitigation: the pre-flight audit gates the migration; violations are reported for manual correction rather than silently coerced. Rollback: reverse migration, no data loss.

---

## 3. `payment-transaction-foundation`

**Phase:** 2 · **Closes:** SEC-10, SEC-21 · **Depends on:** 1, 2

**Problem statement.** The system has no `PaymentTransaction` and no persisted import batch (SEC-10), so Part 5's monitoring model — scheduled, imported, applied, remaining — cannot exist. The CSV exposure importer also requires a live iAccs database (SEC-21), which breaks the standard edition.

**Business justification.** This is the core of the product per Part 2: RLMS monitors recovery of money that the CBS records. Without imported payments, installment status is a human assertion.

**Scope.** `PaymentTransaction` with external reference and source identity; `ImportBatch` with the Part 4.3 fields; `FieldMapping` for configurable columns; `ReconciliationException`; `PaymentMatchingService`; derived installment statuses; Excel support; decoupling DPD computation from live iAccs; a `CsvConnector` that produces the same internal structures as the iAccs loader. Not in scope: direct CBS other than read-only iAccs (already present), maker-checker for adjustments (change 4).

**Affected applications and files.** `account_master/models.py`, new `account_master/services/{payment_matching,import_batch,field_mapping,connectors/}.py`, `account_master/services/csv_import.py`, `account_master/services/iaccs/{loader,mapper,dpd}.py`, `account_master/management/commands/import_*.py`, `compromise_agreement/models.py` (installment status vocabulary), `compromise_agreement/views.py`, specs `csv-import` and `iaccs-sync` (delta).

**Proposed technical solution.** Payment rows carry `external_ref`, `source_system`, `reversal_ref`, unique on `(source_system, external_ref)`. Installment state becomes a function: sum applied payments vs `amount_due`, with statuses `UPCOMING/DUE/PARTIALLY_PAID/PAID/OVERDUE/REVERSED/CANCELLED`. `PaymentMatchingService` applies documented allocation rules only; anything unmatched raises a `ReconciliationException`. `ImportBatch` records counts and per-row errors transactionally. Connector protocol: `fetch_*` returning the same dict structures the loader already builds (`services/iaccs/loader.py:268`), so replacements are additive.

**Data migration implications.** New tables only; existing `amount_paid`/`payment_date` data must be migrated into either a `PaymentTransaction` with `source_system="LEGACY_MANUAL"` and an explicit exception, or nulled with an audit note. This is a destructive data decision and requires explicit approval under Part 15.18 before applying. Rollback: drop new tables; keep the legacy columns until the change is accepted.

**Security implications.** Removes the last path by which a human can assert a payment (with SEC-04/15 already closed in change 1). Payment writes become service-only and idempotent. Duplicate-import protection reduces double counting.

**Testing requirements.** Per Part 14 Integration and Financial Integrity: duplicate import inserts one row; reversal updates monitoring; partial/multiple/excess/unmatched payments classified correctly; failed import leaves no partial rows; historical import does not overwrite current status; a test asserts no view or form can write `PaymentTransaction` directly.

**Acceptance criteria.** A CSV payment file imports, produces one `ImportBatch`, and drives an installment to `PARTIALLY_PAID` then `PAID` with no manual action; re-import is a no-op; an unmatched payment creates exactly one exception; `grep -rn "amount_paid =" --include=*.py` shows no user-facing write.

**Dependencies.** Changes 1 and 2 archived.

**Risks and rollback.** Risk: legacy manual `amount_paid` data has no CBS reference and cannot be converted truthfully. Mitigation: migrate as `LEGACY_MANUAL` with an exception record, flagged for reconciliation, rather than inventing external refs. Risk: schedule of installments regenerates on `save()`; move generation into `CompromiseAgreementService` inside this change or defer to 5 with the derivation layer tolerant of both. Rollback: feature-flag the new service and keep the old read path until acceptance.

---

## 4. `object-level-authorization-and-maker-checker`

**Phase:** 3 (satisfies Phase 1 item 5) · **Closes:** SEC-08, SEC-12, SEC-13 · **Depends on:** 1

**Problem statement.** Authorization checks only `user.role`; no view, service, or queryset scopes data to the signed-in officer (SEC-08). `account_officer_id` is free text, no org unit exists, audit authorship is erased on user delete (SEC-12), and maker-checker covers only strategy actions (SEC-13).

**Business justification.** Part 7.2-7.4 and Part 11: without org units and account scoping there is no defensible multi-bank or multi-branch posture, and "view authorized accounts" is unimplementable.

**Scope.** `OrganizationUnit` (branch/unit) and `Institution` placeholder; `LoanAccount.account_officer` FK; a scoping policy layer; a generic `ApprovalRequest` with `requested_by`/`decided_by` and a self-approval prohibition; immutable `AuditEvent`; retrofit of existing strategy approval onto the generic model. Not in scope: full multi-tenant hosting (Part 11 defers it), payment matching (change 3).

**Affected applications and files.** `users/models.py` (org unit membership), new `account_master/models.py` entities, `account_master/decorators.py` → policy module, every `account_master/views/*.py` queryset, `account_master/services/*.py` entry points, `reporting/views.py`, `compromise_agreement/views.py`, `account_master/services/strategy_service.py`, `account_master/services/litigation_service.py`, migrations.

**Proposed technical solution.** A `scope_queryset(user, qs)` helper used by every list/detail path and enforced again in services; role decorators remain as coarse gates, with object checks as the fine gate. `ApprovalRequest` with `entity_type`/`entity_id` or typed FKs; a `can_decide(actor, request)` rule that rejects `requested_by == decided_by`. `AuditEvent` append-only, written through a service, retaining actor id even after user deletion (no `SET_NULL`, or a denormalized actor id/label).

**Data migration implications.** Backfill `LoanAccount.account_officer` from `account_officer_id` where a matching `User` exists, leaving a data-quality report for the rest; create a default `OrganizationUnit` and assign existing users; migrate `StrategyApproval` rows into `ApprovalRequest` if the generic model replaces it. Destructive if the old column is dropped — requires approval; safer to keep it read-only for one change.

**Security implications.** Largest security gain after change 1: closes horizontal privilege escalation. Risk of accidentally over-restricting managers/board; mitigation is explicit role policies and a test matrix per role.

**Testing requirements.** Part 14 Security: officer cannot access an unassigned account via URL; board member cannot mutate; self-approval rejected; manager sees unit accounts; audit event survives user deletion; policy unit tests for each role × entity combination.

**Acceptance criteria.** A two-officer fixture proves isolation on list, detail, search, report, and API paths; `ApprovalRequest` is the only approval mechanism; `AuditEvent` rows exist for every write path in change 1 and 3.

**Dependencies.** Change 1 archived. Change 3 is not a hard prerequisite but is recommended first so payment writes are already service-mediated when the scoping layer is added.

**Risks and rollback.** Risk: broad view refactor breaks existing tests and templates. Mitigation: land the policy module plus one entity at a time with a feature flag per entity. Rollback: disable the flag, keep the schema additive.

---

## 5. `business-logic-service-extraction`

**Phase:** 3 · **Closes:** SEC-22 · **Depends on:** 3, 4

**Problem statement.** Business logic is spread across `CompromiseAgreement.save()` (schedule generation), six view functions (all reports, deferred to change 6), direct view queries, and a 286-line dead duplicate module shadowed by the real service package (SEC-22). The escalation review found no evaluation step, so strategy effectiveness cannot be measured.

**Business justification.** Part 12.2. Every later capability (adjustments, approvals, institution config) needs a callable service boundary rather than a `save()` side effect.

**Scope.** `CompromiseAgreementService` (create, approve, generate schedule, derive installment state); move `save()` side effects out; `StrategyService` evaluation/closure step; delete `account_master/services.py`; normalise the `account_master` ↔ `compromise_agreement` circular import. Not in scope: KPI formulas (change 6), schema for payments (already done).

**Affected applications and files.** `compromise_agreement/models.py`, `compromise_agreement/views.py`, `compromise_agreement/forms.py`, new `compromise_agreement/services.py` or `account_master/services/compromise_service.py`, `account_master/services/strategy_service.py`, `account_master/services.py` (delete), `account_master/views/remedial_strategy.py`, tests.

**Proposed technical solution.** Thin model; service functions wrapped in `transaction.atomic()`; schedule generation idempotent and explicit (`generate_schedule(agreement)`), never in `save()`. Move the compromise models' import of `account_master.models` behind a service or keep the FK but remove service-level reverse imports by using `django.apps.apps.get_model` lazily. Delete the dead module after confirming no import resolves to it.

**Data migration implications.** None if the fields are unchanged. If `CompromiseInstallment` gains derived fields in change 3, this change only relocates the writers. Rollback: revert views to direct model calls; schedule generation stays service-only, which is backward compatible.

**Security implications.** Positive: all writes gain a single chokepoint where change 4's policy and audit hooks apply. No new exposure.

**Testing requirements.** Service unit tests for schedule generation (idempotent, respects paid installments, transactional on failure); regression tests proving the CBVs behave identically; a test that `save()` alone does not create installments.

**Acceptance criteria.** `grep -rn "def save" compromise_agreement/models.py` shows no schedule logic; `account_master/services.py` deleted; `make audit` green; compromise create/update flows produce identical installment schedules to the pre-change fixtures.

**Dependencies.** Changes 3 and 4 archived.

**Risks and rollback.** Risk: the `save()` side effect is relied on by admin, forms, and shell, so removing it can silently stop schedule creation. Mitigation: add an explicit generate step to every write path and a test per path. Rollback: restore the `save()` call temporarily behind the service.

---

## 6. `reporting-kpi-standardization`

**Phase:** 4 · **Closes:** SEC-25 · **Depends on:** 3

**Problem statement.** Seven of the thirteen Part 10 indicators are missing, report formulas live inline in views with no as-of date, and the dashboard and portfolio report compute the same KPI twice (SEC-25).

**Business justification.** Part 10: management decisions and board oversight depend on one documented definition per indicator. Part 14 requires reporting tests that do not double-count snapshots.

**Scope.** A `reporting` service/module with one documented formula per indicator; as-of date parameter on every report; monetary units clarified; add collection efficiency, recovery rate, compromise performance, strategy effectiveness, provision coverage, write-offs and recoveries; unify dashboard and report sources; a KPI definition document. Not in scope: PFRS 9 impairment (Part 9 defers it), new charts beyond existing templates.

**Affected applications and files.** `reporting/views.py`, new `reporting/services.py`, `account_master/services/dashboard_service.py`, `reporting/templates/`, `docs/TECHNICAL-MANUAL.md`, `docs/DESIGN.md`, specs `portfolio-metrics` (delta).

**Proposed technical solution.** Pure functions `kpi_total_portfolio(as_of)`, `kpi_past_due_ratio(as_of)`, etc., each returning a documented tuple of amount/count as appropriate; views become thin. Reports accept `?as_of=YYYY-MM-DD` and default to the latest valid snapshot per account. Historical reports filter by `snapshot_type` and `as_of_date` rather than "latest". Recovery metrics join `PaymentTransaction` from change 3.

**Data migration implications.** None. Reporting reads existing tables.

**Security implications.** Depends on change 4 scoping for officer-level reports; report routes already authenticated in change 1. No new exposure.

**Testing requirements.** Part 14 Reporting: formula unit tests with hand-computed fixtures; past-due and NPL amounts verified; historical as-of report uses the correct date; officer performance does not double-count snapshots; dashboard equals report for every shared KPI.

**Acceptance criteria.** Each of the thirteen Part 10 indicators has a documented formula and a test; the dashboard and the report agree on total portfolio, past-due, and NPL for a fixed fixture; no report computes a KPI inline in a view.

**Dependencies.** Change 3 archived (payment data needed for recovery and collection-efficiency indicators).

**Risks and rollback.** Risk: changing KPI definitions changes reported numbers and may alarm management. Mitigation: publish before/after values per indicator as part of the change evidence. Rollback: keep the old view implementation behind a query parameter for one release.

---

## 7. `institution-configuration-and-connector-abstraction`

**Phase:** 5 · **Depends on:** 4, 5

**Problem statement.** Institution identity is absent: no configurable institution name, branch set, classification thresholds, or import mappings (Part 11). Connector selection is fixed to iAccs environment keys (`services/iaccs/connection.py:78`), so a second CBS requires code changes.

**Business justification.** Part 13 Phase 5 and Part 16: separate bank deployments on a common codebase, with no hard-coded bank names, branches, classifications, or CBS assumptions.

**Scope.** `Institution` and `Branch` configuration (or a settings group if the change stays lighter); configurable classification thresholds; per-institution import mappings using `FieldMapping` from change 3; a connector registry (`CSVConnector`, `IAccsConnector`, future `RestConnector`) selected by configuration; deployment automation; edition/licensing hooks only if commercially required. Not in scope: shared multi-tenant hosting (Part 11 defers it).

**Affected applications and files.** `remedial/settings/*`, new `account_master/services/connectors/`, `account_master/services/classification.py`, `account_master/services/iaccs/connection.py`, `account_master/models.py` (Institution/Branch), `compose.yaml`, `deploy/`, `docs/TECHNICAL-MANUAL.md`, `docs/DEMO-USER-MANUAL.md`.

**Proposed technical solution.** Configuration over code: a `Connector` protocol already implied by the loader's `fetch_*` functions; a registry keyed by `INSTITUTION_CONNECTOR`; classification thresholds read from configuration with the current constants as defaults. Institution identity from settings/model rather than templates.

**Data migration implications.** Backfill a single default institution and branch for existing deployments; map existing `IACCS` provenance rows to the iAccs connector id. Reversible (nullable FK, default row).

**Security implications.** Per-institution configuration must not become a cross-institution read path; each deployment keeps its own database (Part 11), so the risk is misconfiguration rather than leakage. Connector credentials stay in environment, never in the model or code.

**Testing requirements.** Two fixture institutions with different thresholds produce different classifications from identical DPD; connector registry selects by configuration; CSV-only deployment imports with no iAccs variables; a test asserts no bank name or branch is hard-coded in templates or code.

**Acceptance criteria.** A fresh deployment configures institution identity without code edits; the CSV connector path fully replaces the iAccs dependency for standard edition; `grep -rn "iAccs" --include=*.py` finds no unconditional dependency outside `services/connectors/iaccs*`.

**Dependencies.** Changes 4 and 5 archived.

**Risks and rollback.** Risk: configuration surface explodes and becomes unmaintainable. Mitigation: only the settings actually needed by Part 11 and Phase 5, with defaults that reproduce today's behavior. Rollback: keep defaults so absent configuration behaves as before.

---

## Cross-change obligations

| Obligation | Source |
|---|---|
| Every change carries a delta spec if behavior changes; `skip_specs: true` only for pure refactors or docs | OpenSpec schema |
| Every change updates `docs/DEMO-USER-MANUAL.md` and `docs/TECHNICAL-MANUAL.md` in the same or an immediately following commit | AGENTS.md §6 |
| Every change cites the `SEC-nn` entries it closes and updates `last_revalidated` in `security-findings.md` | This roadmap |
| Destructive migrations require explicit approval before applying | Instructions 15.18 |
| `make audit` green before a change is marked complete | Instructions Part 14, AGENTS.md §7 |

## SEC coverage check

Every register entry is assigned exactly one closing change:

| Change | SEC ids |
|---|---|
| `phase-1-security-hardening` | 01, 02, 04, 05, 06, 11, 14, 15, 16, 17, 18, 19, 20, 23, 24 |
| `data-integrity-constraints-and-snapshots` | 07, 09 |
| `payment-transaction-foundation` | 10, 21 |
| `object-level-authorization-and-maker-checker` | 08, 12, 13 |
| `business-logic-service-extraction` | 22 |
| `reporting-kpi-standardization` | 25 |
| `institution-configuration-and-connector-abstraction` | — (no open register entry) |
| *closed out-of-band* | 03 (removed in `ef8f1ad`, password revoked 2026-12-02) |

---

Snapshot: `ada4a046d3f06047b6b37935977ee0c1ea4fabe6` (application source identical to `0c324a17d70784ccf31af1a546fd604751d5d76b`).
