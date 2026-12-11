# Tasks

## 1. Carry the source loan status as provenance

- [x] 1.1 Add `LoanAccount.source_status` (CharField 50, blank) and the additive migration, then verify `makemigrations --check` is clean and the column appears in a freshly migrated database
- [x] 1.2 Write `master["status_desc"]` (trimmed, truncated to 50) into the loan defaults and pass it through `upsert_loan_account` on every import path, and verify with a unit test that an "In Litgtn" master row yields an account whose `source_status` is "In Litgtn" while `status` still comes from days past due
- [x] 1.3 Assert provenance drives nothing: a test importing a loan whose source status conflicts with the derived status asserts the derived `status`, `classification`, `aging_bucket` and NPL flags are unchanged and the label is retained
- [x] 1.4 Surface the field read-only in Django admin (list display and search) and on the account detail page, and verify an officer sees the label on an imported in-litigation account
- [x] 1.5 Backfill verification: re-run `import_from_iaccs --cutoff <date>` against the development database and assert all 9,187 accounts carry a non-empty `source_status`, including accounts imported before the field existed — verified: 9,186 of 9,187 carry a label; the single blank is the loan whose source status label is NULL, which the source reports as nothing

## 2. Officer batch raise for source-flagged accounts

- [x] 2.1 Add the eligibility query in `litigation_service` (recorded source status in the litigation label set, no active entry, not archived) behind a single named constant, and verify with tests that an already-pending account and an archived account are excluded
- [x] 2.2 Add the batch raise service that creates one PENDING_APPROVAL entry per eligible account through the existing `raise_litigation_entry` path, with the officer as raiser and a rationale naming the source label and snapshot date, and verify a batch of N eligible accounts creates exactly N pending entries attributed to the officer
- [x] 2.3 Implement the skip rules and their report — active entry, and Foreclosure target on an UNSECURED account — and verify a mixed batch reports created / skipped counts per reason with no entry written for the skipped rows
- [x] 2.4 Add the officer-only queue view, template and route listing the eligible accounts, the distinct source statuses in the book with counts, and the batch form (target type, batch date), and verify an ACCOUNT_OFFICER can submit a batch while a BOARD_MEMBER and a role-less account are refused
- [x] 2.5 Verify re-submission is idempotent: after a successful batch, submitting the same batch creates no entries and reports every account as skipped for an active entry

## 3. Litigation closes the ladder and keeps it closed

- [x] 3.1 Add the `litigation` close reason to `EscalationState.CloseReason` with its migration, and verify `makemigrations --check` is clean
- [x] 3.2 Close the account's open ladder from `approve_litigation_entry` through `close_escalation(..., "litigation", user=approver)`, and verify with a test that approving while a ladder is open leaves a CLOSED state with reason `litigation`, a null `next_notice_due`, and the approver recorded
- [x] 3.3 Add the `start_escalation` guard refusing to open a state while an approved litigation entry exists, and verify a snapshot-driven sync on such an account creates no escalation state while an account without an approved entry still starts at stage 1
- [x] 3.4 Verify the guard survives the real path: import a later snapshot for an account closed by litigation and assert no new escalation state or notice becomes due, and that the same import still escalates an ordinary delinquent account
- [x] 3.5 Backfill existing databases: close ladders that predate the closure so an entry approved before this change does not leave the account escalating (migration `0006_close_ladders_for_approved_litigation`, reverse is a no-op) — discovered while running 5.1; verified on the development database, where the hand-approved entry's ladder closed and the approved-account escalation count went to 0

## 4. Documentation

- [x] 4.1 Document in `docs/TECHNICAL-MANUAL.md`: the provenance field and that it never drives derivation; the batch raise and its skip rules; the `litigation` close reason and the no-reopen guard; and why approval (not import) opens legal action
- [x] 4.2 Update `docs/DEMO-USER-MANUAL.md` with the officer workflow (source-flagged queue to batch raise) and the supervisor step (approving entries, and that approval ends the ladder) — verify both manuals describe the delivered screens and commands

## 5. Integration verification

- [x] 5.1 End-to-end on the development database: import, submit one batch for the in-litigation accounts, approve them as supervisor, and assert every approved account's ladder is CLOSED with reason `litigation` and no pending notices remain
- [x] 5.2 Re-run the import after the approvals and assert the closed ladders stay closed while unrelated delinquent accounts still open ladders at stage 1
- [x] 5.3 Run `make audit` and require a green gate, and confirm the new tests are included in the suite count

## Workflow follow-up

- Archive the change after the project's review requirements are satisfied.
- Verify the archived result against the `iaccs-sync`, `litigation-entry`, and `notice-escalation-ladder` requirement text.
