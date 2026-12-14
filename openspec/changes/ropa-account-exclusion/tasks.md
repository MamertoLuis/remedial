# Tasks

## 1. Data model and persistence

- [x] 1.1 Add `source_status_code` (nullable integer) to `LoanAccount`, the module constant `ROPA_STATUS_CODE = 18`, and the `is_ropa` property comparing the recorded code; verify the migration applies cleanly and unit tests cover code 18, another code, and a null code
- [x] 1.2 Add `ROPA` to `EscalationState.CloseReason`; verify the migration applies and a state can be saved with the new reason
- [x] 1.3 Make `upsert_loan_account` write `source_status_code` only when the caller supplies it; verify a CSV or manual write that omits it leaves a recorded code unchanged
- [x] 1.4 Render `source_status_code` read-only in Django admin and annotate the account detail page that the source owns the ROPA designation; verify admin shows it read-only and the detail page explains it

## 2. Import mapping

- [x] 2.1 Carry the source status code in `mapper.build_loan_defaults` from the already-selected `LoanSTATUS` column; verify a mapping test asserts the code is recorded and `is_ropa` is true for 18
- [x] 2.2 Apply the ROPA security override in `loan_security_from_source` and exclude ROPA loans from the unknown-security counter; verify tests cover ROPA with a secured flag, an unsecured flag, and a null flag, plus the unchanged count for non-ROPA loans
- [x] 2.3 Verify `loader._MASTER_SQL` needs no change and an import test confirms the code arrives through the existing row mapping in both preview and write runs
- [x] 2.4 Document the ROPA rules (code, security override, status override) in `docs/TECHNICAL-MANUAL.md` section 5 and verify the documented behaviour matches the tests

## 3. Derived status and metrics

- [x] 3.1 Add the `is_ropa` override to `derive_status` and pass the account flag from `_update_loan_account_status`; verify tests cover ROPA with a non-zero balance and with zero balance both deriving `CLOSED`, and a non-ROPA account unchanged
- [x] 3.2 Add one shared exclusion for the two snapshot-keyed NPL reports in `reporting/views.py`; verify tests show a ROPA account with `npl_flag=True` is absent from the NPL analysis and top-20 reports while a non-ROPA NPL account remains
- [x] 3.3 Verify the status-keyed consumers (past-due ratio, NPL ratio, active portfolio, provision coverage, past-due aging) exclude a ROPA account because its status is `CLOSED`, with a test per metric group
- [x] 3.4 Update the portfolio metric documentation to state the ROPA exclusion and verify the manual matches the tested behaviour

## 4. Escalation ladder

- [x] 4.1 Add the ROPA branch as the first check in `sync_escalation_on_snapshot`, closing any open state with reason `ropa`, and refuse to start a ladder while the account is ROPA; verify tests cover close on designation, no reopen on a later delinquent snapshot, and a normal start after the designation ends
- [x] 4.2 Verify the close is idempotent across repeated snapshots and that an account with an approved arrangement still records `ropa` as the closing reason, with tests
- [x] 4.3 Document the `ropa` close reason in `docs/TECHNICAL-MANUAL.md` and verify the reason appears in the ladder history on the account page

## 5. Provisioning

- [x] 5.1 Make the provisioning path write a zero-rate, zero-amount current row with a ROPA remark while preserving the previous row in history; verify tests cover the ROPA row superseding a class-L provision and the classification-based rate returning once ROPA ends
- [x] 5.2 Verify the provision coverage ratio excludes ROPA exposure and provision totals, with a test

## 6. Litigation eligibility

- [x] 6.1 Decline `raise_litigation_entry` for a ROPA account and add ROPA to the bulk raise skip reasons with a reported skip; verify tests cover the single raise decline, the bulk skip message, and an existing approved entry surviving the designation
- [x] 6.2 Verify the officer queue view renders the ROPA skip reason with the other skip messages, with a view test

## 7. Account presentation

- [x] 7.1 Disable or annotate the manual status-cycle action for a ROPA account so an operator cannot flip the source-owned closed state; verify a view test shows the action unavailable and a non-ROPA account unchanged
- [x] 7.2 Update `docs/DEMO-USER-MANUAL.md` to explain that a ROPA account appears closed, carries no provision, and leaves the collection queues, and verify the described screens match the implementation

## 8. Integration verification

- [x] 8.1 Run the full test suite and `make audit`, and verify the audit reports 100% compliant
- [x] 8.2 Run `import_from_iaccs --dry-run` then the write import against the iAccs source and verify 13 accounts carry code 18, the six with balances moved from NPL to CLOSED, their ladders closed with `ropa`, their provisions are zero-rate, and no security value changed

## Workflow follow-up

- Archive the change after the project's review requirements are satisfied.
- Verify the archived specs contain the ROPA requirements and the technical manual reflects the delivered behaviour.

<!-- @sdd-state -->
```yaml
version: "2.3.0"
feature_id: "ROPA-ACCOUNT-EXCLUSION"
phase: "IMPLEMENT"
status: "COMPLETED"
last_update: "2026-12-14T07:35:05Z"
evidence_checksum: ""
```
