# Design

## Context

See `proposal.md` — Why. The technical situation that constrains the approach:

- `account_master` migration history now ends at `0002_initial` (squashed from `0001`-`0014`), so a new data migration appends cleanly as `0003`.
- Existing databases already ran the deleted `0004`/`0006` seeds months ago; their `django_migrations` rows still record `0001`/`0002` by name, so `migrate` will apply the new `0003` against them too. Whatever the new migration does must therefore be a no-op where the rows already exist, and must not repair-by-overwrite.
- `EscalationStage.duration_days` and the catalog entries are editable in Django admin (`account_master/admin.py:256`, `:167`), and the model docstring states durations are tunable. Any seed that force-overwrites is a regression against that documented behavior.
- `EscalationState.current_stage` and `Notice.stage` are `SET_NULL`; `StrategyAction.catalog_entry` is `PROTECT`. A naive reverse `delete()` would either erase the stage a recorded notice pointed at or raise `ProtectedError`.
- The `--profile demo` container runs `migrate` then `seed_demo --seed 42` under `set -e` (`deploy/entrypoint.sh`), and `seed_demo` → `upsert_exposure` → `sync_escalation_on_snapshot` → `start_escalation` raises when no stage exists. No entrypoint or compose change is needed once `migrate` seeds the template.
- Django's `TestCase` rolls back per test, so rows created by migrations at test-database setup survive the whole suite; `TransactionTestCase` would flush them. No project test currently subclasses it.

## Goals / Non-Goals

**Goals**

- A database becomes fully usable from `migrate` alone, in both compose postures, with no operator step.
- Existing databases are untouched: the new migration applies, finds its rows, and stops.
- Administrator edits survive any re-run, and history survives a rollback as far as the schema allows.
- The absence of reference data becomes a test failure rather than a demo-time crash.

**Non-Goals**

- No configurability of the template (per-institution thresholds, branch-specific ladders) — that is change 7.
- No runtime `seed_reference` command; the admin site is the repair path, and adding a command before a deployment needs one violates YAGNI.
- No re-litigation of the squash itself (schema equivalence, the `application-deployment` capability, or restoring migrations for historical normalization).
- No change to strategy catalog contents, approval flags, or ladder durations beyond restoring the values the deleted migrations defined.

## Decisions

### D1 — Data migration, not seeder, command, or fixture

The seeds return as `account_master/migrations/0003_seed_reference_data.py` containing two `RunPython` operations, in one file because no schema change separates them.

| Option | Why not |
|---|---|
| Extend `seed_demo` | Demo-only. Production would still boot with an empty ladder and catalog, which is the actual defect. |
| New `seed_reference` command called from `entrypoint.sh` | Requires editing deploy artifacts, only fixes paths that use the entrypoint, and leaves `migrate` insufficient — the invariant we want is "schema implies usable". |
| JSON fixture + `loaddata` | Fixtures reference model labels and primary keys, drift silently from the models, and are not idempotent by natural key. |
| Data migration | Runs wherever `migrate` runs (both postures, tests, fresh clones), is idempotent by construction, and is the mechanism that was lost. |

Rejected variant: importing the row definitions from a live module (`account_master/reference_data.py`) so both the migration and possible future tooling share one list. Migrations must be self-contained; a module edit would retroactively change what a historical migration did. The data is inlined, as it was in the deleted files.

### D2 — Idempotent by natural key, non-clobbering

Each row is matched on its natural key (`stage_no`; `strategy_type` + `code`) with `get_or_create(defaults=...)`. A missing row is created with the canonical values; an existing row is left exactly as found, including an administrator's edited label, duration, or approval flag.

Alternative rejected: `update_or_create` (what the deleted `0004` used). It would silently revert every tuned duration on the next environment that runs `migrate` into a database already holding the rows — which today means every existing deployment, the moment they pull this change.

Consequence to accept: the seed guarantees *completeness*, not *canonicalness*. A template deliberately reordered by an administrator stays reordered. That matches the model docstring ("durations are tunable in Django admin") and is the behavior the delta specs now state.

### D3 — Reversal removes only unreferenced rows

The reverse operation deletes seeded rows that nothing references, and leaves the rest. Concretely: stages with no `EscalationState` or `Notice` pointing at them, and catalog entries with no `StrategyAction` pointing at them.

Alternatives considered:

- **Plain delete (what the deleted migrations did).** Now unsafe twice over: `SET_NULL` would blank the stage on recorded notices (silently rewriting history), and `PROTECT` from `StrategyAction` would raise `ProtectedError` mid-rollback.
- **`migrations.RunPython.noop` reverse.** Perfectly safe, but leaves a downgrade that claims to have undone something it did not. The selective delete is a few lines and is honest about being best-effort.

The reversal is therefore documented as best-effort: it removes what can be removed without touching recorded history, and leaves rows that are in use.

### D4 — Deliberately not restored

| Lost migration | Decision | Why |
|---|---|---|
| `users/0003_assign_system_administrator_role` | Not restored | `role-required-access` removed the default role on purpose and `docs/TECHNICAL-MANUAL.md:336` documents the intended first-run path (`createsuperuser` → `/admin/` escape hatch → assign a role). Restoring it would re-grant authority the design just withdrew. |
| `account_master/0012_normalize_alert_entity_type` | Not restored | The typo exists only in rows written by pre-`1a` code, and any database that could hold such rows has already executed `0012`. On a fresh database it is a guaranteed no-op. |

`0012`'s test, however, is not merely stale — it is the only place the canonical enum is asserted from the outside. It is replaced by a choices-level assertion (the legacy typo is not an accepted `Alert.EntityType` value), which is a guard that still means something on a fresh database.

### D5 — Tests are behavioral, and they own the regression

- `tests_escalation_ladder.py`: keep `test_data_migration_seeds_fixed_ladder` as-is (it starts passing again); rewrite `test_data_migration_seeding_is_idempotent` to import the new module path and to assert both idempotency and *preservation of a tuned duration*.
- `tests_models_basic.py`: replace the import of the deleted `0012` with a choices assertion; keep the stored-value round-trip test beside it.
- New assertions that a freshly migrated test database holds 3 stages and 6 catalogs / 36 entries, and that `CP-RESCIND`/`RS-RESCIND` resolve by code — phrased as behavior (`an officer can open a position`, `an active strategy can offer its actions`) plus the counts, so a partial seed fails loudly.

The suite-wide dependency worth writing down: these tests read rows that only migrations create. A future `TransactionTestCase` (or `serialized_rollback`) would flush them and make the suite order-dependent, so the class docstring states the constraint instead of leaving it to be rediscovered.

### D6 — The squash rule becomes visible where it is read

`account_master/migrations/0003_seed_reference_data.py` opens with a comment stating that this data was lost to a hand-rolled squash and that a squash must preserve or re-home `RunPython` operations. The same rule lands in `docs/TECHNICAL-MANUAL.md`'s migration section, because the next squash will be executed by someone reading the manual, not the git history.

Rationale for putting it in the manual rather than a lint rule: no automated check can tell that a squash dropped a data operation — `makemigrations --check` only compares model state to migration state. The enforceable guard is the test asserting reference rows exist (D5).

### D7 — Interaction with the containerized deploy change

The demo posture starts working again with no artifact edit, because the seed arrives through `migrate`. `containerized-production-deploy` remains unarchived and its `application-deployment` capability unsynced; that is tracked separately and this change does not depend on it (it only needs `migrate` to run, which every posture already does).

## Risks / Trade-offs

- **[Existing deployments get a no-op migration whose name says "seed".]** → The migration docstring and D2 state the intent explicitly; `get_or_create` guarantees the no-op. A reviewer looking for a diff will find it in the reverse and in the docstring.
- **[A partially seeded or hand-edited database is only filled, never corrected.]** → Accepted: correcting would overwrite administrator intent. The admin site is the repair path for a wrong value; the migration only guarantees nothing is missing.
- **[Best-effort reverse can leave rows behind after a downgrade.]** → Documented in the migration and in the design. Leaving rows is harmless; deleting referenced rows would rewrite history, which is the greater harm.
- **[Tests depend on migration-created rows, so a future `TransactionTestCase` breaks them.]** → Constraint documented in the test docstring; the failure mode is loud (empty catalog assertions), not silent.
- **[The 36-entry catalog is duplicated from prose in the deleted migration.]** → Values are copied exactly from `74c8ad3^` so this change restores behavior rather than reopening the catalog design. Any future catalog edit is a new migration.
- **[Adding `0003` while `containerized-production-deploy` is unarchived may race a parallel branch.]** → Rebase before apply and renumber if another migration claims `0003` first; the seed is order-independent of any schema work.

## Migration Plan

1. Add `0003_seed_reference_data.py` (forward: stages then catalogs; reverse: selective delete).
2. `migrate` on an empty SQLite file: template and catalog present; a manual `start_escalation` against a delinquent account succeeds.
3. `migrate` on a copy of the current development database (which already holds the rows) and on a post-squash database: no row changes, `django_migrations` gains one row.
4. Demo posture: `docker compose -f compose.yaml -f compose.demo.yaml up` on a fresh volume reaches `seed_demo` completion and serves a seeded site.
5. Rollback: reverse the migration (selective delete) — recorded history keeps its stages and templates; no other schema change to undo.

## Open Questions

None that affect the specs, approach, or task breakdown. Whether reference data should eventually be per-institution configuration belongs to change 7 and is out of scope here.
