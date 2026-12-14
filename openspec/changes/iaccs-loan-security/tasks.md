# Tasks

## 1. Carry the source security flag

- [x] 1.1 Add the `LEFT JOIN loansecurity ls ON ls.LoanSecurityID = l.LoanSecurityType` to `_MASTER_SQL` and select the raw flag (and label if needed), and verify the row shape against the canned fixtures used by `tests_iaccs_sync.py` and that `patch_queries` filtering still works
- [x] 1.2 Map the flag in `mapper.build_loan_defaults` (`1` → `SECURED`, `2` → `UNSECURED`, null/other → `UNSECURED`) and verify with unit tests covering `1`, `2`, `None`, `0` and an unexpected value
- [x] 1.3 Add a `security_unknown` counter to the import summary, incremented from the record itself so the dry run and the write run report the same number, and surface it in the command's summary line; verify the counter is 0/6 on fixtures with and without unknown flags and that a dry run over a mixed fixture writes nothing

## 2. Make the field's authority visible

- [x] 2.1 Add `loan_security` to `LoanAccountAdmin.readonly_fields` alongside `source_status`, keeping it in `list_filter`, and verify the admin renders it read-only while still filterable
- [x] 2.2 Add a `help_text` to the officer-facing account form's `loan_security` field stating that the next iAccs import overwrites it, and verify the rendered form carries it
- [x] 2.3 Annotate `loan_security` on the account detail page with the same "recorded from the core banking source" treatment as `source_status`, and verify an imported account displays the annotation

## 3. Tests

- [x] 3.1 Add an end-to-end import test: a master row with a secured flag yields an account with `SECURED`, an unsecured flag yields `UNSECURED`, and a row with a null flag yields `UNSECURED` with `security_unknown: 1`
- [x] 3.2 Assert the source-overrides-officer behaviour explicitly: change an imported account's `loan_security` by hand, re-import, and assert the source value is restored and `accounts_updated` reflects an update, not a create
- [x] 3.3 Assert the Foreclosure gate: an imported secured account passes the security precondition in `strategy_service.record_decision` (given the ladder/litigation precondition is already satisfied) while an imported unsecured account is refused
- [x] 3.4 Assert the litigation bulk raise no longer skips a secured `In Litgtn` account for security, while an unsecured one is still skipped and reported

## 4. Documentation

- [x] 4.1 In `docs/TECHNICAL-MANUAL.md` §5.1, document that security is carried from `LoanSecurityType` via the `loansecurity` lookup, that it is the one imported field that drives a decision (unlike `source_status`), that the source wins over officer edits, and that unknown values import as unsecured and are counted
- [x] 4.2 Update the §8 command reference to note that the import reports loans with no usable source security flag, and record which surfaces expose the field as source-provided

## 5. Verification

- [x] 5.1 Run `import_from_iaccs --dry-run --cutoff <date>` against the iAccs source (or validate the classification against the dump if the source is unreachable) and confirm the preview reports the secured/unsecured split and the unknown count with zero writes — verified: live source reachable, dry run at `2026-12-10` reported 9,187 updates / 0 creates / 6 loans without a usable flag and wrote nothing; mapping the 9,187 dump rows through `mapper.loan_security_from_source` yields 434 SECURED / 8,753 UNSECURED (6 of them unknown-flag)
- [x] 5.2 Run the import on the development database and assert 434 accounts become `SECURED`, the 6 unknown loans are reported, and the 13 ROPA and 16 secured in-litigation accounts now satisfy the Foreclosure security precondition — verified at cutoff `2026-12-10`: 434 SECURED / 8,753 UNSECURED, 6 unknown reported, exposures still 9,187 (in-place update), ROPA 13/13 secured, In Litgtn 16/78 secured, 42 live secured accounts (392 CLOSED)
- [x] 5.3 Run `make audit` and require a green gate, and confirm the new tests are included in the suite count — verified: `Ran 544 tests` (535 before, 9 new), AUDIT PASSED
- [x] 5.4 Produce the list of loans where the recorded security flag disagrees with `LoanCOLLTYPE` (~125 rows) as a one-off data-quality note for the bank, and record where it was handed over — delivered: 126 loans (10 flagged secured with an `UNSECURED` collateral type, 116 flagged unsecured while naming a collateral type), **all CLOSED**, written to `/home/mamerto/Workspace/iaccs-loan-security-disagreements.csv` and handed over in this session

## Workflow follow-up

- Archive the change after the project's review requirements are satisfied.
- Verify the archived `iaccs-sync` requirement text against the delivered behaviour, and that the requirement still distinguishes this decision-driving field from inert provenance.

<!-- @sdd-state -->
```yaml
version: "2.3.0"
feature_id: "iaccs-loan-security"
phase: "VERIFY"
status: "COMPLETED"
last_update: "2026-12-14T00:00:00Z"
evidence_checksum: "60d5f09"
```
