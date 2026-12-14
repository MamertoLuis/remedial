# Proposal

## Why

The `--dry-run` flag of `import_from_iaccs` is the only way an operator can inspect a
refresh before it touches the book, and it currently lies in two ways. It reports every
exposure as **new** (`loader.py:367` increments `exposures_created` unconditionally) while
the real run reports those same rows as **updated** (`loader.py:383,392`), so a routine
re-import of the same cutoff looks like a mass insert. And it has no per-row error
isolation (`loader.py:357-368`), so one malformed source row — a null `REF_NO`, a `NULL`
client id, a database probe that raises — aborts the entire dry run with a traceback,
while the real run survives the same row and reports it. Verified on the same input:

```
dry-run   exposures_created: 1, exposures_updated: 0, errors: []
real run  exposures_created: 0, exposures_updated: 1, errors: []
```

A preview an operator cannot trust is worse than no preview: it hides the destructive
part of the run (updates) and turns a data-quality probe into a crash.

## What Changes

- The dry run classifies exposures by pre-run existence exactly as the write path does,
  so `--dry-run` counters are identical to the counters the same import would produce —
  for the same snapshot, on the same database, with no writes either way.
- The dry run isolates per-row failures like the write path: a row that cannot be mapped
  or probed is collected into the error list and reported, and the remaining loans are
  still counted. Dry-run errors do not abort the command, matching the "row-level
  failures are collected" requirement the write path already satisfies.
- The command's help text stops claiming a blanket "read-only": it states that the iAccs
  **source** is read-only and that the Remedial database is written unless `--dry-run`
  is given.
- The shared created/updated classification logic of both modes is one code path, so a
  future edit cannot make the two reports drift again.
- **BREAKING**: none. No schema change, no behaviour change for the write path, no change
  to what a dry run writes (still nothing).

## Capabilities

### New Capabilities

- (none — the behaviour belongs to an existing capability.)

### Modified Capabilities

- `iaccs-sync`: the `--dry-run` report must classify creates and updates exactly as the
  write path would, and must collect row-level failures instead of aborting.

## Impact

- **Code**: `account_master/services/iaccs/loader.py` (`import_loans`: one shared
  per-record planning step used by both modes), and the help/docstring text of
  `account_master/management/commands/import_from_iaccs.py`.
- **Tests**: `account_master/tests/tests_iaccs_sync.py` — a parity test asserting
  dry-run counters equal real-run counters for the same fixtures and database, and a
  row-isolation test for the dry run.
- **Dependencies**: none added.
- **Systems**: operators get a preview that matches the run; no migration, no data
  rewrite. Dry-run query count is unchanged apart from the exposure existence probe the
  write path already performs.
- **Data**: none written by the dry run (unchanged); the write path is untouched.

<!-- @sdd-state -->
```yaml
version: "2.3.0"
feature_id: "fix-iaccs-dry-run-report"
phase: "PROPOSE"
status: "IN_PROGRESS"
last_update: "2026-12-14T00:00:00Z"
evidence_checksum: "pending"
```
