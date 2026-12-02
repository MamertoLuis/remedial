# Design

## Context

See `proposal.md` - Why. Constraints:

- `phase-1a-security-access` may or may not be archived first; this change touches no file that 1a rewrites except `remedial/urls.py` (different sections) and `account_master/urls.py` (different routes). Land 1a first where possible to keep review surfaces disjoint.
- Django 6.0.2 with `USE_TZ = True`; stored timestamps are UTC instants, which are correct — only calendar-date derivation is wrong.
- 447 tests; `make audit` is the gate. Instructions 15.16: the application must stay runnable.
- `docs/discovery/data-model-assessment.md` §2 carries the full relation list; `§9` records migration state.

## Goals / Non-Goals

**Goals:**

- Close `SEC-05`, `SEC-06`, `SEC-11`, `SEC-19`, `SEC-20`, `SEC-23`, `SEC-24` with tests that fail before and pass after.
- Make destructive history loss impossible at the database level, not by convention.
- Make production configuration incapable of exposing the debug plane.

**Non-Goals:**

- Authentication and installment integrity (`phase-1a`).
- Object-level authorization, audit event log, maker-checker — later changes.
- Any data-model redesign beyond `on_delete` and `archived_at`.

## Decisions

### D1: `PROTECT` on 17 recovery-plane relations; keep `CASCADE` on 3 operational ones

Convert these 17 relations to `PROTECT` — the complete set, enumerated so the count cannot drift:

| Source model | Field | Target | Citation |
|---|---|---|---|
| `LoanAccount` | `borrower` | `Borrower` | `account_master/models.py:146` |
| `Guarantor` | `account` | `LoanAccount` | `account_master/models.py:224` |
| `Collateral` | `account` | `LoanAccount` | `account_master/models.py:267` |
| `Exposure` | `account` | `LoanAccount` | `account_master/models.py:686` |
| `ECLProvisionHistory` | `exposure` | `Exposure` | `account_master/models.py:813` |
| `DelinquencyStatus` | `account` | `LoanAccount` | `account_master/models.py:765` |
| `RemedialStrategy` | `account` | `LoanAccount` | `account_master/models.py:85` |
| `StrategyAssessment` | `strategy` | `RemedialStrategy` | `account_master/models.py:317` (OneToOne) |
| `StrategyAction` | `strategy` | `RemedialStrategy` | `account_master/models.py:418` |
| `StrategyApproval` | `action` | `StrategyAction` | `account_master/models.py:546` |
| `LitigationEntry` | `account` | `LoanAccount` | `account_master/models.py:589` |
| `CollectionActivityLog` | `account` | `LoanAccount` | `account_master/models.py:652` |
| `EscalationState` | `account` | `LoanAccount` | `account_master/models.py:1368` |
| `Notice` | `account` | `LoanAccount` | `account_master/models.py:1426` |
| `CompromiseAgreement` | `strategy` | `RemedialStrategy` | `compromise_agreement/models.py:31` |
| `CompromiseAgreement` | `account` | `LoanAccount` | `compromise_agreement/models.py:34` |
| `CompromiseInstallment` | `compromise_agreement` | `CompromiseAgreement` | `compromise_agreement/models.py:126` |

Retain `CASCADE` with a comment on `AlertRuleRecipient.alert_rule`, `AlertRuleRecipient.user`, and `AlertLog.alert`, which are operational routing/log data with no recovery-history value.

*Why the list rather than the count:* `data-model-assessment.md` §2 records 20 `CASCADE` relations, but §3's deletion tree omits `CompromiseAgreement.account` (`compromise_agreement/models.py:34`), and the 19/16 figures inherited from that tree are both wrong. Twenty minus the three retained leaves 17 to convert. Naming the relations makes the migration auditable and stops the omission from recurring in the task, the proposal, and the register.

*Why not just the tree:* `CompromiseAgreement.account` is the loan-side twin of the defect §3 calls out for `CompromiseAgreement.strategy` — a financial record destroyed by deleting a non-financial parent. It is the one a family-name summary silently hides.

*Why `PROTECT` over soft-delete flags:* `PROTECT` is enforced by the database and cannot be bypassed from a view, admin action, or shell. Soft delete needs a custom manager on ~20 models and still permits a raw `delete()`.

*Alternative rejected:* `RESTRICT` — `PROTECT` gives a clearer error message and matches the existing `StrategyApproval.approver` precedent (`account_master/models.py:550`).

### D2: Borrower and loan removal become archival

Add nullable `archived_at` to `Borrower` and `LoanAccount`, a default manager excluding archived rows, and turn `delete_borrower` into an archive action that keeps its route name.

*Why keep the route name:* the `ui-workspace` preserved-URL requirement holds, and the operation is legitimate — only the destruction is wrong.

*Trade-off:* archived rows disappear from active lists. Templates and tests are updated together; an "include archived" filter is out of scope.

### D3: Debug surfaces keyed to `DEBUG`, excluded explicitly in production

Wrap the `__debug__` include in `remedial/urls.py` with `if settings.DEBUG`, delete the `debug-meta` route and view, and in `production.py` exclude `debug_toolbar` from both `INSTALLED_APPS` and `MIDDLEWARE` explicitly.

*Why explicit exclusion:* production inherits `base.INSTALLED_APPS`; relying on "nobody adds it" is exactly how the current state arose.

### D4: Timezone changed without rewriting stored timestamps

Set `TIME_ZONE = "Asia/Manila"`. `USE_TZ = True` already stores UTC instants, so existing rows keep their instants; only date derivation changes.

*Why not migrate data:* the instants are correct; deriving calendar dates from UTC was the bug. Rewriting timestamps would corrupt them.

*Trade-off:* date-sensitive assertions that passed under UTC are updated deliberately, each with a comment stating the Philippine-date expectation.

### D5: Lint gate scoped to correctness, not style

Add `ruff` with `F` (pyflakes) and `E9` (syntax/runtime) enabled, invoked by a new `lint` target that `make audit` runs before tests. Do not enable style rules.

*Why narrow:* the goal is undefined names and unused imports — the class of defect that produced the shadowed duplicate module and duplicate routes — without a reformat that obscures review.

### D6: Development commands move out of the discovered path

Move `load_dummy_*`, `test_snapshot`, `find_duplicates`, and the sample CSVs from `management/commands/` into a non-discovered `management/dev/` package, reachable only from an explicit development path.

*Why move rather than raise:* a command that exists and raises still appears in `manage.py help` and is one settings edit from running. Moving it removes it from discovery.

### D7: Dependencies pruned only after import verification

Remove `celery`, `djangorestframework`, and `django-extensions` after confirming zero import sites (recorded in `architecture-inventory.md` §7), then `uv sync` and `make audit`.

*Why now:* instructions 12.3 forbids introducing broker infrastructure without demonstrated need; the stack is present without a worker module.

## Risks / Trade-offs

- **`PROTECT` breaks existing delete flows and fixtures** → update fixtures to archive; gating tests assert `ProtectedError`. This is the main churn source.
- **Archival changes list contents** → default manager plus template and test updates in the same group; documented in the technical manual.
- **Timezone flips date-sensitive assertions** → update each with a Philippine-date comment; never "fix" by reverting the timezone.
- **Removing dependencies breaks a transitive import** → `uv sync` and `make audit` must both pass before the group closes.
- **Moving commands breaks `seed_demo`** → `seed_demo` is the only caller that must keep working; it is tested.
- **Lint adoption surfaces hundreds of pre-existing findings** → the `F`/`E9` scope is chosen so existing code passes; any surfaced defect is fixed in this change, not suppressed.

## Migration Plan

1. `on_delete` migration first (no data movement), then the additive `archived_at` migration (nullable, safe on live data).
2. Code changes deploy with the migrations; the default manager changes list behaviour immediately.
3. Timezone, settings, and dependency changes deploy with the code; no data migration.
4. Rollback: reverse the migrations in order (drop `archived_at`, restore `on_delete`), revert the settings and middleware changes together. No data is lost by the change itself; a revert is required to regain destructive deletes.

## Open Questions

None blocking. Whether archived records appear in reports is deferred to `reporting-kpi-standardization` and does not change this task breakdown.