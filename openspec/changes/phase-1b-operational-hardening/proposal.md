# Proposal

## Why

This change is the second half of `docs/instructions.md` Phase 1. `phase-1a-security-access` closes the doors; this one removes the things behind them that should not be there and protects the history that stays. Debug routes and the debug toolbar are wired into production settings, deleting one borrower cascades away that borrower's entire recovery history, banking dates are derived from UTC instead of Philippine time, and the repository ships unused broker/API dependencies plus sample-data commands that any deployment can run.

These defects need migrations and settings surgery, which is why they are separate from the access change and reviewable on their own.

## What Changes

- **Debug surfaces are DEBUG-only.** The debug toolbar, `/__debug__/`, and `/debug-meta/` are unreachable outside development, and production settings no longer include development tools.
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

- **Code**: `remedial/urls.py`, `remedial/settings/{base,production}.py`, `account_master/models.py`, `account_master/urls.py`, `account_master/views/{borrower,debug}.py`, `account_master/management/`, `Makefile`, `pyproject.toml`, `AGENTS.md`.
- **Schema**: one migration changing `on_delete` for 17 relations (enumerated in `design.md` D1); one additive migration for `archived_at` on `Borrower` and `LoanAccount`; no data movement.
- **Specs**: three new capabilities.
- **Docs**: `docs/TECHNICAL-MANUAL.md` (retention matrix, business-date rule, production posture), `docs/DISCOVERY` register (`last_revalidated`).
- **Deployment**: production settings change; no downtime expected. Requires a fresh `.env` with the required secret.
- **Security**: closes `SEC-05`, `SEC-06`, `SEC-11`, `SEC-19`, `SEC-20`, `SEC-23`, `SEC-24`.
- **Risk**: `PROTECT` changes existing delete flows and their fixtures — the main source of churn. Archival changes list contents. The timezone change flips date-sensitive test assertions.