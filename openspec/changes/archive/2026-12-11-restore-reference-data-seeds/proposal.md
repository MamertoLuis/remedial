# Proposal

## Why

The migration squash in `74c8ad3` ("commit migrations") regenerated `0001_initial` + `0002_initial` from the models and deleted the intervening files. The schema survived intact; four `RunPython` data migrations did not. As a result a freshly migrated database holds **zero escalation stages and zero strategy-action catalog entries**, so the remedial flow cannot start: `start_escalation` raises `EscalationError("Cannot start escalation: no escalation stages are seeded.")` from the ordinary snapshot path, the strategy action catalog renders empty, and the rescind templates (`CP-RESCIND`, `RS-RESCIND`) cannot be resolved. Existing databases are unaffected because their `django_migrations` rows still name the seeds that already ran, which is exactly why the regression is invisible until a fresh install is attempted. The `--profile demo` posture, whose entrypoint runs `migrate` then `seed_demo --seed 42` under `set -e`, now aborts on its first delinquent snapshot, and the test suite is red on two tests that import the deleted migration modules.

## What Changes

- Restore the two behavioral reference-data seeds as a new, self-contained data migration on top of the squashed history: the three escalation ladder stages (First Demand, Warning, Legal Intent; 30 days each; last terminal) and the six strategy action catalogs (36 templates, approval gating per the remedial framework).
- Seed idempotently and non-destructively: rows are matched on their natural keys (`stage_no`; `strategy_type` + `code`), missing rows are created, and an existing row's administrator-tuned values are preserved rather than overwritten. Re-running the migration (or a later environment that already holds the rows) changes nothing.
- Make the reverse operation safe: it removes only seeded rows that nothing references, because `StrategyAction` holds `PROTECT` references to catalog entries and removing a stage in use would silently change recorded notice history.
- Repair the stale tests that import deleted migration modules, and add the assertions that would have caught this: reference data present on a freshly migrated database, seeded values preserved on re-run, and administrator tuning not clobbered.
- Record the squash rule that this change exists to repair: a migration squash must preserve or re-home every `RunPython` operation, and reference data ships with the schema, not with the demo seeder.
- **Not restored, deliberately:** `users/0003_assign_system_administrator_role` (the no-default-role design in `role-required-access` and the admin escape hatch documented in `docs/TECHNICAL-MANUAL.md` supersede it), and `account_master/0012_normalize_alert_entity_type` (the model choices are already canonical, so the migration is a no-op on a fresh database; only its stale test needs replacing).
- **BREAKING**: none. Existing databases already hold the rows; `migrate` applies a new no-op-for-them migration.

## Capabilities

### New Capabilities

- (none — the affected behavior already belongs to two existing capabilities.)

### Modified Capabilities

- `notice-escalation-ladder`: the fixed ladder template must exist on a freshly migrated database, so the first delinquency can open a position without an operator seeding step.
- `strategy-actions`: each strategy type's action catalog, including the rescind templates, must exist on a freshly migrated database, so an active strategy exposes its actions immediately.

## Impact

- **Code**: one new data migration in `account_master/migrations/` (self-contained, inline data); two test modules repaired (`tests_escalation_ladder.py`, `tests_models_basic.py`) plus new reference-data assertions; `docs/TECHNICAL-MANUAL.md` gains the reference-data and squash-policy notes.
- **Dependencies**: none added or removed.
- **Systems**: an empty database becomes usable after `migrate` alone, in both compose postures. The `--profile demo` boot in `containerized-production-deploy` stops aborting without any change to `deploy/entrypoint.sh` or `compose.demo.yaml`, because the seeds now run under `migrate`.
- **Repo policy**: migrations after the squash accumulate normally; the squash rule is written down so a future regeneration does not delete these seeds again.
- **Data**: no rewrite of existing rows; no destructive operation; the reverse migration cannot delete rows that history or PROTECT references depend on.
