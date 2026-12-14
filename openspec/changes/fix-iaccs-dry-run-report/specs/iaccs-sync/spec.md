# Spec Delta

## MODIFIED Requirements

### Requirement: Import command contract

The system SHALL expose a management command `import_from_iaccs` that accepts a required cutoff date and an optional branch filter, and a `--dry-run` flag that reports what would be created or updated without writing rows. In both modes a row that cannot be imported SHALL be collected and reported, not abort the run.

#### Scenario: Dry run writes nothing

- **WHEN** the importer runs with `--dry-run`
- **THEN** it reports the borrowers, accounts, and exposures it would create or update and writes no rows

#### Scenario: Dry run reports the same creates and updates as the import

- **WHEN** a borrower, loan account, or exposure for the snapshot already exists in the database
- **THEN** the dry run reports that row as an update, and a dry run over the same snapshot and database reports exactly the counts the write run produces, including after a previous successful import

#### Scenario: A row that cannot be imported is reported, not fatal

- **WHEN** one source row cannot be mapped or probed — for example a loan whose reference or client key is null
- **THEN** that row is reported as an error naming the row, the other rows are still counted, and the command exits non-zero because rows failed

#### Scenario: Branch filter limits the import

- **WHEN** the importer runs with a branch filter
- **THEN** only loans of that branch are imported

<!-- @sdd-state -->
```yaml
version: "2.3.0"
feature_id: "fix-iaccs-dry-run-report"
phase: "SPEC"
status: "IN_PROGRESS"
last_update: "2026-12-14T00:00:00Z"
evidence_checksum: "pending"
```
