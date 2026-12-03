# Proposal

## Why

This change is the second half of `docs/instructions.md` Phase 1. `phase-1a-security-access` closes the doors; this one removes the things behind them that should not be there and protects the history that stays. Debug routes and the debug toolbar are wired into production settings, deleting one borrower cascades away that borrower's entire recovery history, banking dates are derived from UTC instead of Philippine time, and the repository ships unused broker/API dependencies plus sample-data commands that any deployment can run.

These defects need migrations and settings surgery, which is why they are separate from the access change and reviewable on their own.

## What Changes

- **Debug surfaces are DEBUG-only.** The debug toolbar, `/__debug__/`, and `/debug-meta/` are unreachable outside development. Production settings derive their middleware chain and app registry from base and filter the development entries out, rather than re-declaring a copy that silently loses the authentication and role gates.
- **Historical data is protected.** Foreign keys from loan, exposure, delinquency, strategy, compromise, litigation, activity, escalation, and notice records to their parents switch from `CASCADE` to `PROTECT`; borrower deletion becomes archival.
- **Banking dates use Asia/Manila.** The timezone moves from UTC so date-bearing operations agree with Philippine banking dates.
- **Hygiene.** Unused broker, DRF, and extension dependencies are removed; a linter joins `make audit`; development-only management commands move out of discovery; `AGENTS.md` is aligned with the OpenSpec workflow actually in use.
- **Derived compromise metrics stay static.** `total_recovered` on the dashboard and installment-derived compromise completion are computed from `CompromiseInstallment.amount_paid` and `status`, and `phase-1a-security-access` removed the only production writer of both fields. Nothing in this change adds one, so until `payment-transaction-foundation` derives them from recorded payments, these figures reflect imported data only and do not move as installments fall due.
- **BREAKING:** deleting a borrower or strategy that has history now fails instead of cascading; a role may need re-seeding in demo databases (see `phase-1a`).

## Capabilities

### New Capabilities

- `historical-data-retention`: prevents deletion of borrowers, loan accounts, and remedial records that carry history; deletion of a parent with dependants is refused and legitimate removal is archival rather than destructive.
- `production-hardening`: guarantees that development-only surfaces and commands are absent from a production deployment, that no credentials are committed, that declared dependencies are used, and that a static check guards the delivery gate.
- `banking-date`: defines the business date used for recording, cut-off, and reporting as the Asia/Manila calendar date regardless of server timezone.

### Modified Capabilities

None. `phase-1a-security-access` already carries the only requirement change in Phase 1 (`ui-workspace`).

## Impact

- **Code**: `remedial/urls.py` (debug plane guarded), `remedial/settings/{base,production}.py` (`Asia/Manila`, derived production chain), `account_master/models.py` (`PROTECT`, `archived_at`, managers, `localdate`), `account_master/urls.py` (debug-meta route deleted), `account_master/views/` (`borrower`, `litigation`, `remedial_strategy`, `dashboard`, `debug` deleted, `__init__` made explicit), `account_master/services/` (`escalation_service`, `alert_service`, `strategy_service`, `demo_seed`, `__init__`), `account_master/management/` (`commands/` reduced to the deployable set, new non-discovered `dev/` package), `compromise_agreement/management/dev/` (moved loader), `reporting/views.py`, the two borrower-archival templates, `Makefile`, `pyproject.toml`, `uv.lock`, `AGENTS.md`.
- **Lint remediation**: unused imports and unused bindings removed across `account_master/` (`services.py`, `tables.py`), `compromise_agreement/` (`forms.py`, `models.py`, `tables.py`, `views.py`), `reporting/` (`admin.py`, `models.py`, `templatetags/reporting_filters.py`), and `users/` (`forms.py`, `views.py`) — the findings the new gate surfaced, fixed rather than suppressed.
- **Tests**: new `account_master/tests/{tests_security_retention,tests_banking_date,tests_production_hardening}.py`; fixture and lint updates across `account_master/tests/`, `compromise_agreement/tests/`, `reporting/tests/`, `users/tests/helpers.py`.
- **Schema**: `on_delete` migration for 17 relations plus an additive nullable `archived_at` migration; one data-free pair per app. No table additions or drops.
- **Specs**: three new capabilities.
- **Docs**: `docs/TECHNICAL-MANUAL.md` (retention matrix and archival rule, business-date rule, production posture), `docs/DISCOVERY` register (`last_revalidated`, seven entries closed).
- **Deployment**: production settings change; no downtime expected. Requires a fresh `.env` with the required secret.
- **Security**: closes `SEC-05`, `SEC-06`, `SEC-11`, `SEC-19`, `SEC-20`, `SEC-23`, `SEC-24`.
- **Risk**: `PROTECT` changes existing delete flows and their fixtures — the main source of churn. Archival changes list contents. The timezone change flips date-sensitive test assertions.
**Risk**: `PROTECT` changes existing delete flows and their fixtures — the main source of churn. Archival changes list contents. The timezone change flips date-sensitive test assertions.