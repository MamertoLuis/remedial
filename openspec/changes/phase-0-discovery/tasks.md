# Tasks

## 1. Discovery foundations

- [x] 1.1 Create `docs/discovery/README.md` with the document index, the evidence convention (`path:line` plus commit SHA), the snapshot commit from `git rev-parse HEAD`, and an explicit list of areas not inspected. Verify the file opens with the index and that the recorded SHA matches `git rev-parse HEAD`.
- [x] 1.2 Confirm the working tree is clean before measuring by running `git status --porcelain`; record the result in `README.md`. Verify the tree is clean so the SHA cited everywhere describes exactly the code measured.

## 2. Architecture and data model inventory

- [x] 2.1 Write `docs/discovery/architecture-inventory.md`: the three settings modules, the four apps, the service-layer layout, URL mounts, middleware stack, and the `INSTALLED_APPS` mismatch between `base.py` and `production.py`. Verify every claim carries a `path:line` citation.
- [x] 2.2 Write `docs/discovery/data-model-assessment.md`: every model in `account_master`, `compromise_agreement`, `users`, `reporting`, the FK `on_delete` policy per relation, and the missing `Payment` / `ImportBatch` entities. Verify the `on_delete` table lists every FK found by `grep -rn "ForeignKey(" --include=models.py` with no omissions.
- [x] 2.3 Record the data-integrity findings from 2.2 as register entries (`SEC-nn`) with severity per design D4, including `CASCADE` on `Borrower -> LoanAccount` and `LoanAccount -> Exposure/DelinquencyStatus/EscalationState`. Verify each entry cites the model line that exhibits the defect.

## 3. Functionality and dependency inventory

- [x] 3.1 Write `docs/discovery/functionality-inventory.md`: one entry per user-facing capability (dashboard, accounts, borrowers, collection activity, exposure, delinquency, strategies, approvals, compromise, litigation, escalation, alerts, reports, imports), each marked Implemented / Partial / Missing against `docs/instructions.md`. Verify the inventory covers every view module under `account_master/views/`, `compromise_agreement/views.py`, `reporting/views.py`, and `users/views.py`.
- [x] 3.2 Write `docs/discovery/dependency-map.md`: the import path (`csv_import` → `iaccs/{connection,dpd,loader,mapper}` → models), the strategy/approval/compromise chain, the escalation/alert chain, and the reporting dependencies. Verify the map names every module under `account_master/services/` and shows its callers.
- [x] 3.3 Classify unused or duplicate code (for example the leftover `docs/` reference in `AGENTS.md` versus `openspec/`, and `TESTING`-style auth bypass helpers) and record each as a LOW finding with a citation. Verify no file is deleted or modified in this task.

## 4. Security findings register

- [x] 4.1 Write the register skeleton in `docs/discovery/security-findings.md` with columns id, severity, instruction reference, evidence, fix phase, and `last_revalidated`. Verify the table header and the severity legend appear before the first finding.
- [x] 4.2 Record CRITICAL entries: `mark_installment_paid` fabricating `amount_paid` and its `HX-Request` auth/CSRF bypass; unauthenticated `account_list`, `portfolio_summary`, and `create_borrower`/`update_borrower`/`delete_borrower` views. Verify each entry cites the exact function line and the instruction Part it violates.
- [x] 4.3 Record HIGH and MEDIUM entries: `__debug__/` and `debug-meta/` mounted unconditionally; `debug_toolbar` in `production.py` middleware; user-editable `amount_paid`/`payment_date`/`status` on installments; absence of object-level account scoping; absence of a self-approval guard; missing import audit persistence. Verify every entry maps to a Phase 1-3 roadmap item.
- [x] 4.4 Add a `last_revalidated` line to the register header and set it to the snapshot date. Verify the field is present and matches `README.md`.

## 5. Refactoring roadmap

- [x] 5.1 Write `docs/discovery/refactoring-roadmap.md` with the dependency-ordered change list from design D5, each change naming its problem statement, scope, affected apps/files, security and migration implications, required tests, acceptance criteria, prerequisites, and rollback considerations. Verify every change entry contains all ten fields required by `docs/instructions.md` Part 15.
- [x] 5.2 Add the blocking rule and sequencing note: no change starts before its prerequisite is archived; every change still carries its own proposal and delta spec. Verify the rule is stated once, unambiguously, and linked from `README.md`.
- [x] 5.3 Cross-check every `SEC-nn` in `security-findings.md` against at least one roadmap change. Verify with `grep -o "SEC-[0-9]*" docs/discovery/security-findings.md | sort -u` and confirm each id appears in the roadmap.

## 6. Integration checks

- [x] 6.1 Verify the whole change touched only `docs/discovery/` and `openspec/changes/phase-0-discovery/` by running `git status --porcelain` and confirming no source, settings, migration, or template paths appear.
- [x] 6.2 Run `openspec validate "phase-0-discovery" --no-interactive` and confirm it reports `Change 'phase-0-discovery' is valid` with the `skip_specs` INFO.
- [x] 6.3 Verify each of the six documents is reachable from `docs/discovery/README.md` and that every document ends with a snapshot SHA line.

## Workflow follow-up

- Archive the change after review confirms the baseline is complete and the roadmap is accepted.
- Create the first Phase 1 change (`phase-1-security-hardening`) from the roadmap, with its own proposal and delta specs.