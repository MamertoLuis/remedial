# Tasks

## 1. One create/update classification path

- [x] 1.1 Add a private `_plan_record(record, cutoff)` to `services/iaccs/loader.py` that renders the loan id and returns the three `existed` flags (borrower, account, exposure), and verify `uv run ruff check .` is clean and the existing iAccs suite still passes
- [x] 1.2 Make `import_loans` consume `_plan_record` in the dry-run branch, deleting the duplicated counting block, and verify a dry run over an existing exposure reports it as updated instead of created
- [x] 1.3 Wrap the dry-run row loop in the same `try/except Exception` the write branch uses, collecting `f"{key}: {exc}"` into `summary["errors"]`, and verify a row that fails mapping is reported while the remaining rows are still counted

## 2. Command contract text

- [x] 2.1 Rewrite the `import_from_iaccs` help and docstring so the read-only guarantee names the iAccs source and the Remedial database write is explicit unless `--dry-run` is given, and verify `manage.py import_from_iaccs --help` reads unambiguously

## 3. Regression tests

- [x] 3.1 Add a parity test that runs `--dry-run` and the real import over identical fixtures against the same test database, asserting every counter equals and that the dry run leaves zero rows
- [x] 3.2 Add a re-run parity test where the borrower, account and exposure already exist, asserting the dry run reports all three as updates and the dry-run counters equal the subsequent real-run counters
- [x] 3.3 Add a row-isolation test that forces one record's mapping to fail during a dry run, asserting the error names the row, the other rows are still counted, and no rows are written
- [x] 3.4 Add a command-level test calling `call_command("import_from_iaccs", ..., "--dry-run")` with a failing row, asserting `CommandError` is raised (non-zero exit) and no writes occur

## 4. Documentation

- [x] 4.1 In `docs/TECHNICAL-MANUAL.md` §5.1, document that the dry run classifies creates and updates exactly as the import would, that row-level failures are collected in both modes, and that the preview does not predict cascade or constraint failures
- [x] 4.2 Update the §8 command reference row for `import_from_iaccs` so its contract states source read-only and target writes unless `--dry-run`

## 5. Verification

- [x] 5.1 Run `make audit` and require a green gate, confirming the new tests are included in the suite count — verified: `Ran 535 tests`, AUDIT PASSED
- [x] 5.2 Confirm the durable spec text in `openspec/specs/iaccs-sync/spec.md` matches the delivered dry-run scenarios after sync — synced into `openspec/specs/iaccs-sync/spec.md`; `openspec validate --specs` passes for that capability with no delta headers left

## Workflow follow-up

- Archive the change after the project's review requirements are satisfied.
- Verify the archived `iaccs-sync` requirement text still describes the delivered dry-run and row-isolation behaviour.

<!-- @sdd-state -->
```yaml
version: "2.3.0"
feature_id: "fix-iaccs-dry-run-report"
phase: "VERIFY"
status: "COMPLETED"
last_update: "2026-12-14T00:00:00Z"
evidence_checksum: "29bac15"
```
