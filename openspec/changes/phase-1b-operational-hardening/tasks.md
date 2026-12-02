# Tasks

## 1. Retention test baseline

- [ ] 1.1 Add `account_master/tests/tests_security_retention.py` asserting `ProtectedError` for deleting a borrower with accounts, a loan account with exposures, and a strategy with a compromise. Verify the suite fails today, because the cascade currently succeeds.

## 2. Historical retention

- [ ] 2.1 Change `on_delete` to `PROTECT` on the 17 recovery-plane relations enumerated in `design.md` D1 and add the migration; add a comment naming the three retained `CASCADE` relations. Verify `python manage.py makemigrations --check` is clean, the 1.1 suite passes, and a test asserting the count of `CASCADE` relations across `account_master/models.py` and `compromise_agreement/models.py` returns exactly 3 - the retained ones - so a missed relation cannot pass on a clean `makemigrations` alone.
- [ ] 2.2 Add nullable `archived_at` to `Borrower` and `LoanAccount`, a default manager excluding archived rows, and turn `delete_borrower` into an archive action keeping the route name. Verify archiving hides the borrower from active lists while its history and attribution remain readable.
- [ ] 2.3 Update fixtures and tests that relied on cascading deletes so they archive instead. Verify `make test` passes with no `ProtectedError` leaking into unrelated tests.
- [ ] 2.4 Document the retention matrix and archival rule in `docs/TECHNICAL-MANUAL.md`, and verify the documented matrix matches the model `on_delete` values.

## 3. Production hardening

- [ ] 3.1 Gate the `__debug__` include behind `settings.DEBUG`, delete the `debug-meta` route and view, and exclude `debug_toolbar` from production `INSTALLED_APPS` and `MIDDLEWARE`. Verify a production-settings test resolves neither route and finds no debug entry in production middleware.
- [ ] 3.2 Remove `celery`, `djangorestframework`, and `django-extensions` from `pyproject.toml`, run `uv sync`, and confirm no import breaks. Verify `make audit` passes and `uv tree` no longer contains the broker stack.
- [ ] 3.3 Add `ruff` with the `F` and `E9` rule sets, a `lint` target, and wire it into `make audit` before tests. Verify a deliberately introduced undefined name fails `make audit`.
- [ ] 3.4 Move `load_dummy_*`, `test_snapshot`, `find_duplicates`, and the sample CSVs out of `management/commands/` into a non-discovered `management/dev/` package. Verify `python manage.py help` no longer lists them and `seed_demo` still works.
- [ ] 3.5 Align `AGENTS.md` with the OpenSpec workflow actually in use: replace `.specs/` paths with `openspec/`, drop the nonexistent `make sync`, and point skills at `.pi/skills/`. Verify no instruction references a path that does not exist.

## 4. Banking date

- [ ] 4.1 Set `TIME_ZONE = "Asia/Manila"` in `base.py` and update date-sensitive tests with an explicit Philippine-date expectation and a comment. Verify a frozen-time test at 17:00 PHT stores the Philippine date and `make test` passes.
- [ ] 4.2 Document the business-date rule and its effect on cut-offs in `docs/TECHNICAL-MANUAL.md`, and verify the document names `Asia/Manila` consistently.

## 5. Integration and delivery

- [ ] 5.1 Run `make audit` and confirm system check, lint, and the full suite pass. Verify the output ends with the audit success line.
- [ ] 5.2 Revalidate the register: mark `SEC-05`, `SEC-06`, `SEC-11`, `SEC-19`, `SEC-20`, `SEC-23`, `SEC-24` closed in `docs/discovery/security-findings.md` and update `last_revalidated`. Verify seven entries read `Status: CLOSED`.
- [ ] 5.3 Verify the change touched only the files listed in `proposal.md` - Impact by inspecting `git status --porcelain`. Verify no unrelated path appears.

## Workflow follow-up

- Archive the change after review and a smoke test of borrower archival, the debug routes under both settings, and a report as-of date.
- Open `data-integrity-constraints-and-snapshots` next; it is the only unblocked successor in `docs/discovery/refactoring-roadmap.md`.