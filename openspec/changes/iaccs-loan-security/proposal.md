# Proposal

## Why

The iAccs importer never reads the source's loan-security flag, so every imported
account lands on the model default `UNSECURED` (`main.py:58`). In the live book that is
wrong for **434 of 9,187 loans** — 42 of them still live, including **all 13 ROPA
accounts** and **16 of the 78 in-litigation accounts**. Security is not decorative: it is
the gate on the one strategy those accounts exist for.

```
  loan_security == "SECURED"  --required by-->  strategy_service.py:97      (Foreclosure)
                                              litigation_service.py:246   (bulk-raise target)
                                              forms.py:142, 268           (option hidden)
```

So Foreclosure is structurally unreachable for the whole book, the source-flagged
litigation queue reports every account as "skipped for security", the account-list
security filter returns nothing, and `reporting/views.py:198,279` reports the portfolio as
entirely unsecured. The archived import design called this field "immaterial to the
behavior contract" (`archive/2026-11-26-import-from-iaccs/design.md:86`) and deferred it;
that assumption is falsified by the two gate checks above.

The source carries the answer cleanly: `loan.LoanSecurityType` → `loansecurity`
(`1 Secured`, `2 Unsecured`), a two-row lookup that maps 1:1 onto
`LoanAccount.LOAN_SECURITY_CHOICES`.

## What Changes

- The importer carries the source security flag: `_MASTER_SQL` joins `loansecurity` and
  the mapper writes `SECURED` / `UNSECURED` onto the loan account, replacing the silent
  model default.
- A loan whose source flag is NULL or outside the two known values is imported as
  `UNSECURED` **and counted** in the import summary, so the gap is visible instead of
  hidden in a default.
- **The source wins on every import.** An officer edit to `loan_security` survives until
  the next iAccs run and is then reverted. To keep that honest, the field is read-only in
  Django admin, annotated on the account detail page as source-provided, and carries a
  help text on the officer form saying the import overwrites it.
- This is the first *decision-driving* import: unlike `source_status` (inert provenance),
  the imported value gates Foreclosure. The `iaccs-sync` capability states that
  distinction rather than implying every imported field is inert.
- **BREAKING**: none for the data model — no migration, no schema change. Behaviour
  changes only for the 434 accounts whose recorded security the source contradicts; 42 of
  those are live and gain Foreclosure eligibility (subject to the existing ladder /
  litigation / rescind preconditions and manager approval).

## Capabilities

### New Capabilities

- (none — the behaviour belongs to an existing capability.)

### Modified Capabilities

- `iaccs-sync`: the importer records the loan's security flag from the source, refreshes
  it on every import, reports unknown values, and that recorded value gates Foreclosure —
  the one imported field that drives a decision.

## Impact

- **Code**: `account_master/services/iaccs/loader.py` (`_MASTER_SQL` join, summary
  counter), `account_master/services/iaccs/mapper.py` (`build_loan_defaults`), the import
  command's summary line, `account_master/admin.py` (read-only), `account_master/forms.py`
  (help text), `account_master/templates/account_master/account_detail.html`
  (annotation).
- **Tests**: `account_master/tests/tests_iaccs_sync.py` (mapping, secured flip, unknown
  fallback + counter, re-import overwrite, officer edit reverted) plus the Foreclosure
  gate and bulk-raise security skip exercised on imported accounts.
- **Dependencies**: none added.
- **Systems**: the next import corrects 434 accounts (392 CLOSED, 17 NPL, 19 PERFORMING,
  6 PAST_DUE); the 13 ROPA and 16 secured in-litigation accounts become eligible for a
  Foreclosure recommendation for the first time. No backfill script is needed — the normal
  import is the backfill.
- **Data**: no destructive operation, no migration. Six loans with no source flag become
  explicitly `UNSECURED` and are reported.
- **Decisions recorded**: the stored flag is authoritative (not a product or
  collateral-amount heuristic); the 126 loans where `LoanCOLLTYPE` and the flag disagree
  take the flag at runtime and are raised with the bank as source-data cleanup; collateral
  rows are a separate change.

<!-- @sdd-state -->
```yaml
version: "2.3.0"
feature_id: "iaccs-loan-security"
phase: "VERIFY"
status: "COMPLETED"
last_update: "2026-12-14T00:00:00Z"
evidence_checksum: "60d5f09"
```
