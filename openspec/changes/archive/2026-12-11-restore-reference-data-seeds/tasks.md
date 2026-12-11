# Tasks

## 1. Restore the escalation ladder seed

- [x] 1.1 Add `account_master/migrations/0003_seed_reference_data.py` with a forward function that creates the three-stage template (`stage_no` 1 First Demand, 2 Warning, 3 Legal Intent; each `duration_days` 30, the last `is_terminal=True`) using the historical models through `apps.get_model` — verify the file imports, `migrate` on an empty SQLite file leaves exactly 3 `EscalationStage` rows with those labels, durations, and the terminal flag on stage 3, and a `start_escalation` call against a delinquent account returns a PENDING state at stage 1 instead of raising `EscalationError`
- [x] 1.2 Match each stage on `stage_no` with `get_or_create(defaults=...)` so an existing row is left untouched, and verify with a test that pre-creates stage 2 with `duration_days=45`, re-runs the seed function, and asserts the tuned duration survives while a missing stage is added (design D2)

## 2. Restore the strategy action catalogs

- [x] 2.1 Add the six catalog definitions (36 entries, `strategy_type` + `code` + `name` + `requires_approval` + `ordering`) to the same migration, copying the values from `git show 74c8ad3^:account_master/migrations/0006_seed_strategy_action_catalogs.py` exactly, and verify on an empty database that 36 `StrategyActionCatalogEntry` rows exist across the six types with the copied approval flags
- [x] 2.2 Match entries on `(strategy_type, code)` with `get_or_create` so administrator edits survive, and verify with a test that edits an entry's `name` and approval flag, re-runs the seed function, and asserts both edits survive while a deliberately deleted entry is recreated (design D2)
- [x] 2.3 Verify the rescind lookups used by the officer-declared-failure flow resolve on a fresh database (`CP-RESCIND`, `RS-RESCIND`) by exercising the service path that reads them, and assert the result rather than the query

## 3. Make the reverse safe

- [x] 3.1 Implement the reverse operation as a selective delete: remove seeded stages with no referencing `EscalationState` or `Notice` and seeded catalog entries with no referencing `StrategyAction`, leaving referenced rows in place — verify with a test that runs the seed forward, records a notice at stage 2 and an action on `IC-CALL`, reverses, and asserts both referenced rows remain while unpinned staged rows are removed (design D3)
- [x] 3.2 Assert the reverse does not raise `ProtectedError` or blank a recorded notice's stage — verify the same test also asserts `Notice.stage` is still the reversed-into stage and `StrategyAction.catalog_entry` is unchanged

## 4. Repair the tests that pointed at deleted migrations

- [x] 4.1 In `account_master/tests/tests_escalation_ladder.py`, repoint `test_data_migration_seeding_is_idempotent` to the new module and make it assert both idempotency (count stays 3) and preservation of a tuned duration — verify the module's test class passes with `uv run python manage.py test account_master.tests.tests_escalation_ladder`
- [x] 4.2 In `account_master/tests/tests_models_basic.py`, replace the import of the deleted `0012` with a choices assertion that the legacy typo is not an accepted `Alert.EntityType` value, keeping the stored-value round-trip test beside it — verify `uv run python manage.py test account_master.tests.tests_models_basic` passes and no test imports a migration module that does not exist (`grep -rn "migrations\.0" --include=*.py account_master/tests` names only existing modules)
- [x] 4.3 Add a freshly-migrated-database test asserting 3 ladder stages and 36 catalog entries exist without any seeding call in the test, and state in the class docstring that the rows come from migrations so a future `TransactionTestCase` must re-seed instead of assuming them (design D5) — verify the test fails when the migration is removed locally and passes with it, and that the suite is green under `uv run python manage.py test account_master.tests.tests_reference_data`

## 5. Document the reference-data contract and the squash rule

- [x] 5.1 Add a `docs/TECHNICAL-MANUAL.md` subsection under the migration material stating that reference data (ladder template, action catalogs) ships through `migrate`, that a freshly migrated database is usable without an operator step, and that re-running the seed fills gaps without overwriting administrator edits — verify the section names both tables, the natural keys, and the best-effort reverse
- [x] 5.2 Record the squash rule in the same manual section and in the migration's module docstring: a hand-rolled squash must preserve or re-home every `RunPython` operation, because `makemigrations --check` cannot detect a dropped data operation — verify both locations state the rule and name the regression tests as the enforcement (design D6)

## 6. Integration verification

- [x] 6.1 Verify the fresh-install invariant end to end: delete a scratch SQLite file, run `migrate` against it, and assert 3 stages and 36 catalog entries with no other command — verify by querying the scratch database and by confirming `start_escalation` succeeds on a delinquent account there
- [x] 6.2 Verify the existing-database invariant: run `migrate` against a copy of the current development database (which already holds the rows) and assert no stage or catalog field changed and `django_migrations` gained exactly one row — verify with before/after row dumps compared field by field
- [x] 6.3 Verify the demo posture on a fresh volume: `docker compose -f compose.yaml -f compose.demo.yaml up -d` reaches the end of `seed_demo` without an `EscalationError`, the container stays running, and the seeded site shows an account on the escalation ladder — verify from the container logs and a page load through the demo edge
- [x] 6.4 Run `make audit` and require a green gate with no new skips — verify the command output reports checks, lint, and the full suite passing, including the repaired escalation, strategy-framework, and model tests
- [x] 6.5 Rebase onto the current `main` before delivery and confirm no other change claimed `0003` in `account_master/migrations/` — verify `ls account_master/migrations` shows this seed as the only `0003` and the change's commit history is linear

## Workflow follow-up

- Update the defect register entry that records this squash regression, or add one if the register does not yet name it, and revalidate it after delivery.
- Archive the change after the project's review requirements are satisfied.
- Verify the archived result against the `notice-escalation-ladder` and `strategy-actions` requirement text.
