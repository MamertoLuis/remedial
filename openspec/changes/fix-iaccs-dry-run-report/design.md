# Design

See `proposal.md` — Why. Constraints established by inspection:

- `import_loans` (`loader.py:336-394`) is the only place the create/update decision is
  made, and it currently makes it twice, differently: the dry-run branch counts
  borrowers and accounts by existence but hardcodes exposures as created
  (`loader.py:365-367`), while the write branch probes all three
  (`loader.py:381-383`) before calling `_run_loan`.
- The write branch's probes sit **outside** the `try` (`loader.py:381-384`), and the dry
  branch has no `try` at all — so `render_loan_id()` on a null `REF_NO`/`client_id`, or a
  probe against a database that is gone, aborts the whole command. Only `_run_loan` is
  guarded.
- The probes are plain `exists()` calls (`loader.py:397-411`) and the write branch already
  depends on their answers; adding the exposure probe to the dry run adds exactly the
  query the write run already issues, so parity costs one probe per loan, not a new order
  of cost.
- `--dry-run` is threaded `command → sync_from_iaccs → import_loans` as a keyword on every
  hop (`import_from_iaccs.py:62`, `loader.py:447`), so there is no third call site to keep
  in sync.
- The spec already requires row-level failure collection for the importer
  (`openspec/specs/iaccs-sync/spec.md`, "Read-only source access with no partial writes on
  failure"); the dry run simply does not honour it. No new requirement is needed for the
  isolation half — the delta only pins the reporting contract.

## Goals / Non-Goals

**Goals**

- One classification function decides create-vs-update for both modes, so the two reports
  cannot drift again.
- A dry run over a given snapshot and database produces exactly the counters the write
  run over the same snapshot and database would produce.
- A single unmappable or unprobeable row degrades to a reported error in both modes, and
  the exit code signals it.

**Non-Goals**

- No batch/prefetch rework of the existence probes (the N+1 pattern is unchanged; batching
  is a separate performance change with its own acceptance criteria).
- No simulation of the write path inside a dry run: the cascade, constraint violations and
  ECL failures stay invisible to a dry run. The spec does not promise them, and faking
  them would require row-shaped transactions.
- No change to what the write path writes, to `render_loan_id` identity rules, or to the
  command's arguments.
- No relabelling of the `borrowers_*` counters from per-loan to per-distinct-borrower
  (deliberate, pinned by `tests_iaccs_sync.py:344`); this change keeps the counting unit
  and fixes only the create/update classification.

## Decisions

### D1 — One `_plan_record` step classifies a row, both modes consume it

A small helper takes a record and the cutoff and returns the loan id plus the three
`existed` flags, performing the probes in one place. `import_loans` calls it in a loop for
the dry run and, for the write run, calls it inside the same per-row `try` that guards
`_run_loan`, then increments the same counters. This removes the duplicated counting
branch instead of patching it: the bug exists precisely because there are two copies.

Alternatives rejected:

| Option | Why not |
|---|---|
| One-line patch: add `exposures_updated if _exposure_exists(loan_id, cutoff) else ...` to the dry branch | Fixes the counter and leaves two copies of the classification to drift apart again; the next probe added to the write path would desync the dry run silently. |
| Wrap the dry run in `transaction.atomic()` and roll back | Writes nonetheless (deadlocks, sequence/lock side-effects, and a rollback is not a preview), and misleads the reader into thinking the mode is safe by rollback rather than by not writing. |
| Run the write path against a shadow copy of the database | Correct but heavy: copies 9k accounts per dry run; no in-repo support; and the counters would still need to be produced by a probe pass. |

### D2 — Counters are computed by existence, never from the service return flag

`_run_loan` returns `created` flags per model, but `upsert_loan_account`'s
`update_or_create` is the only thing that could report them reliably, and
`upsert_exposure` reports `created` from a path that also writes
`DelinquencyStatus` — the comment at `loader.py:378-380` records that the service flags
are not trustworthy for this counter. The probe-based classification stays the single
source of truth for both modes; the parity test exists to catch the day a probe and its
service disagree.

### D3 — Errors are collected per row in both modes, and both exit non-zero

The dry-run branch gains the same `try`/`except Exception` shape as the write branch and
appends `f"{loan_key}: {exc}"` to `summary["errors"]`. The existing command tail
(`import_from_iaccs.py:66-74`) already prints the errors and raises `CommandError`, which
`manage.py` turns into exit code 1 — so the "collect and report, exit non-zero" contract
needs no change in the command. Where the dry run has no loan id yet (the row failed
rendering), the message uses the raw master key instead of a rendered id.

### D4 — Help text separates "source is read-only" from "this command writes"

`help` currently reads `… (read-only)`, which an operator can read as "writes nothing".
It becomes explicit about the two databases: source read-only always, Remedial database
written unless `--dry-run`. The module docstring already draws the distinction and is left
as is apart from the dry-run sentence it gains.

## Risks / Trade-offs

- **[Parity is asserted on the same DB state; a dry run followed by a write run is not a
  single transaction.]** → Two operators can interleave a dry run and a write run and get
  different counts. Accepted: the counters describe the database as read, and the parity
  test pins the same-state case this change is about.
- **[The dry run now issues one more probe per loan (exposure existence).]** → ~9k extra
  `exists()` round-trips on a full-book preview; measurable but bounded, and identical to
  what the write run already does.
- **[Parity drifts if a service upsert changes its matching key.]** → The parity test
  imports twice on a real database and compares counters; a key change breaks the test
  rather than the report.
- **[A dry run still cannot predict constraint/cascade failures (D5 non-goal).]** → The
  help text and the manual say what the preview promises: counts and mappable rows, not
  a guarantee the write will succeed.

## Migration Plan

1. Land the loader refactor and the command help text in one commit; no migration, no
   deployment step.
2. Operators require no action: the next `--dry-run` reports the same shape as before for
   a fresh database (all "created") and correct "updated" counts on re-runs.
3. Rollback: revert the commit. Nothing persisted depends on it: the dry run writes
   nothing either way.

## Open Questions

None. Batching the existence probes and reporting distinct borrowers are recorded
non-goals; each needs its own change because both alter observable counting/perf
behaviour beyond this contract fix.

<!-- @sdd-state -->
```yaml
version: "2.3.0"
feature_id: "fix-iaccs-dry-run-report"
phase: "DESIGN"
status: "IN_PROGRESS"
last_update: "2026-12-14T00:00:00Z"
evidence_checksum: "pending"
```
