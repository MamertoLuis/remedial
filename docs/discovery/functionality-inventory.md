# Functionality Inventory

Covers `docs/instructions.md` Phase 0 item 9: what the system actually does today, marked against the target. Status vocabulary:

- **Implemented** — the behavior exists and matches the instruction's intent.
- **Partial** — the behavior exists but omits or contradicts a named requirement.
- **Missing** — no implementation exists.

## 1. Coverage map — every view module

| Module | Symbols | Capability |
|---|---|---|
| `account_master/views/dashboard.py` | `dashboard` (:11), `portfolio_summary` (:41) | Dashboard |
| `account_master/views/account.py` | `account_list` (:31), `create_account` (:134), `account_detail` (:160), `generate_ecl_provision` (:251), `update_account` (:297), `update_account_status` (:311) | Accounts, ECL |
| `account_master/views/borrower.py` | `borrower_list` (:13), `borrower_detail` (:40), `create_borrower` (:61), `update_borrower` (:76), `delete_borrower` (:96) | Borrowers |
| `account_master/views/collection_activity.py` | `collection_activity_list` (:12), `create_collection_activity` (:28), `update_collection_activity` (:57) | Collection activity |
| `account_master/views/exposure.py` | `create_exposure` (:13), `update_exposure` (:38), `exposure_list` (:60) | Exposure |
| `account_master/views/delinquency.py` | `create_delinquency_status` (:16), `update_delinquency_status` (:49), `delinquency_list` (:81) | Delinquency |
| `account_master/views/remedial_strategy.py` | `create_remedial_strategy` (:23), `update_remedial_strategy` (:54), `remedial_strategy_detail` (:78), `_handle_strategy_post` (:118), `approval_queue` (:204) | Strategies, approvals |
| `account_master/views/escalation.py` | `escalation_ladder_detail` (:12), `issue_escalation_notice` (:35) | Escalation |
| `account_master/views/litigation.py` | `raise_litigation_entry` (:18), `litigation_entry_queue` (:62), `decide_litigation_entry` (:82) | Litigation |
| `account_master/views/alert_list.py` | `alert_list` (:10) | Alerts |
| `account_master/views/alerts_api.py` | 8 endpoints (:9`, `:56`, `:83`, `:112`, `:142`, `:208`, `:268`) | Alerts |
| `account_master/views/search.py` | `SearchView` (:8), `search` (:87) | Search |
| `account_master/views/debug.py` | `debug_meta` (:3) | Debug (see `SEC-05`) |
| `compromise_agreement/views.py` | 4 CBVs, 2 functions | Compromise |
| `reporting/views.py` | 6 report functions | Reports |
| `users/views.py` | `profile` (:8) | Profile |

All 16 view modules are accounted for. No view module is unclassified.

## 2. Capability inventory

### 2.1 Dashboard and portfolio overview — Partial

**Exists:** `dashboard` (`account_master/views/dashboard.py:11`), `portfolio_summary` (`:41`), KPIs from `DashboardService` (`account_master/services/dashboard_service.py:32`), "needs attention" tests (`account_master/tests/tests_dashboard_needs_attention.py`). Spec: `ui-workspace`.

**Gaps:** `portfolio_summary` is unauthenticated (`SEC-02`). KPI definitions are not documented and mix account counts with monetary amounts in places (`dashboard_service.py`); Part 10 requires explicit formulas and monetary units. No as-of date control.

### 2.2 Borrowers — Implemented (read) / Partial (write control)

**Exists:** list, detail, create, update, delete; admin-gated writes (`account_master/views/borrower.py:60`, `:75`, `:95`); role-based visibility tests (`account_master/tests/tests_views_gating.py:82`). Specs: `account-upsert`, `core-data-edit-access`.

**Gaps:** `delete_borrower` cascades away all history (`SEC-06`); no archival. `borrower_id` is the PK, so a corrected CBS id cannot be merged. No object-level scoping (`SEC-08`).

### 2.3 Loan accounts — Partial

**Exists:** list with annotated latest exposure (`account_master/views/account.py:31`), detail with related tables (`:159`), admin-gated create/update (`:133`, `:296`), status advance (`:310`). Spec: `account-upsert`.

**Gaps:** `account_list` unauthenticated (`SEC-02`). `update_account_status` cycles status with `% len(choices)` (`account.py:311`-`:320`) — a blind state machine, not a validated transition, which Part 8/14 forbids. `account_officer_id` is free text (`SEC-08`).

### 2.4 Exposure and snapshots — Partial

**Exists:** create/update (admin-gated), list; `upsert_exposure` derives DPD and classification (`account_master/services/main.py:81`); snapshot types `EVENT`/`MONTH_END` (`account_master/models.py:690`). Spec: `account-upsert`.

**Gaps:** uniqueness ignores `snapshot_type` (`SEC-07`); no nonnegative constraint (`SEC-09`); no "corrected snapshot" type; backdated writes can change current status because nothing pins "latest accepted".

### 2.5 Delinquency and classification — Partial

**Exists:** DPD → aging → classification → status derivation (`account_master/services/classification.py:23`, `:42`, `:59`); dated records with `npl_flag`/`npl_date` (`account_master/models.py:738`-`:785`); delinquency views.

**Gaps:** classification is `CharField(choices=...)` with `blank=True, null=True` and no DB constraint (`SEC-09`). No documented formula. No spec covers classification directly.

### 2.6 ECL and provisioning — Partial

**Exists:** simplified DPD-percentage provision (`account_master/services/ecl_service.py:14`, `:68`, `:109`), current-flag uniqueness (`account_master/models.py:846`-`:853`), history table, generation endpoint. No spec.

**Gaps:** `generate_ecl_provision` is unauthenticated and CSRF-exempt (`SEC-14`). The calculation is presented as "ECL" without the disclaimer Part 9 requires; Part 9 says the simplified figure may be kept only if labelled as an internal indicator, and no label exists in the model or template. No separation between remedial-risk indicator, regulatory classification, and accounting impairment.

### 2.7 Collection activity — Partial

**Exists:** list/create/update (`account_master/views/collection_activity.py:12`, `:28`, `:57`); `ActivityService`; evidence gating via `_validate_evidence_action` (`account_master/services/main.py:203`); promise-to-pay fields (`account_master/models.py:665`-`:668`).

**Gaps:** `collection_activity_list` unauthenticated (`SEC-02`). No collection efficiency or recovery-rate computation from these records (Part 10). No write-audit beyond `created_by`.

### 2.8 Remedial strategy lifecycle — Partial

**Exists:** strategy create/update/detail, assessment snapshot (`account_master/models.py:284`), action catalog and actions (`:366`, `:394`), approval decisions (`:534`), manager approval queue (`account_master/views/remedial_strategy.py:204`), escalation/foreclosure eligibility gates (`account_master/services/strategy_service.py:79`), board mutation guard (`remedial_strategy.py:15`). Specs: `strategy-lifecycle`, `strategy-assessment`, `strategy-actions`.

**Gaps:** the instruction's documented workflow is RECOMMENDATION → ASSESSMENT → MANAGER REVIEW → APPROVAL/REJECTION → IMPLEMENTATION → MONITORING → EVALUATION → CLOSURE/ESCALATION. Implementation collapses implementation/monitoring/evaluation into an action list with `status` and `outcome` (`account_master/models.py:403`-`:428`). No evaluation step, no strategy effectiveness metric. Approval covers actions, not the strategy itself (`SEC-13`).

### 2.9 Approvals and maker-checker — Partial

**Exists:** `approval_queue` (`account_master/views/remedial_strategy.py:204`), `StrategyApproval` with `approver` `PROTECT` (`account_master/models.py:534`-`:562`), `can_execute` guard (`:447`).

**Gaps:** applies only to strategy actions. Compromise, reconciliation adjustments, reversals, and "material changes to collection plans" have no approval mechanism (`SEC-13`). No explicit self-approval prohibition at the service layer.

### 2.10 Compromise agreements and installments — Partial (and financially unsound)

**Exists:** list/detail/create/update, schedule generation in `save()`, term-sheet PDF (`compromise_agreement/views.py:262`), status field with `PENDING_APPROVAL`/`ACTIVE`/... (`compromise_agreement/models.py:15`-`:24`). Spec: `strategy-compromise-supersede`.

**Gaps:** `amount_paid`/`payment_date`/`status` are user-editable (`SEC-15`); `mark_installment_paid` fabricates payments (`SEC-04`); schedule regenerates by deleting installments unless one is `PAID` (`compromise_agreement/models.py:88`-`:95`); only `PAID`/`UNPAID` statuses (`SEC-15`); no link to any payment source; list/detail unauthenticated (`SEC-02`); no approval record (`SEC-13`). Part 5.4's four separate quantities (scheduled, imported, applied, remaining) have no representation.

### 2.11 Litigation — Implemented (scoped)

**Exists:** raise (officer), queue and decide (manager) (`account_master/views/litigation.py:18`, `:62`, `:82`), service-level role checks and transition guards (`account_master/services/litigation_service.py:33`, `:40`, `:124`), one-open-entry constraint (`account_master/models.py:623`-`:629`). Spec: `litigation-entry`.

**Gaps:** secured-loan eligibility for foreclosure is checked in the strategy service but not on the litigation path; cascades are `CASCADE` (`SEC-06`). Otherwise this is the best-controlled workflow in the codebase.

### 2.12 Escalation and notices — Implemented (scoped)

**Exists:** ladder template (`account_master/models.py:1318`), per-account state with one-open constraint (`:1388`-`:1393`), start/close/pause/issue/recommend-terminal (`account_master/services/escalation_service.py:75`, `:145`, `:174`, `:232`, `:285`), notice history (`account_master/models.py:1413`). Spec: `notice-escalation-ladder`.

**Gaps:** stage ordering is configurable in admin with no validation that durations are monotonic; `EscalationStage` rows can be edited while states reference them (`SET_NULL`). No org-unit routing.

### 2.13 Alerts — Implemented (mechanism) / Partial (integrity)

**Exists:** `Alert`, `AlertRule`, `AlertRuleRecipient`, `AlertLog`; evaluation in `AlertService`; refresh/acknowledge/resolve/dismiss/detail/rule-create APIs (`account_master/views/alerts_api.py:9`, `:56`, `:83`, `:112`, `:142`, `:208`, `:268`); all endpoints login-required.

**Gaps:** duplicate routes make bulk actions unreachable (`SEC-17`); `entity_id` is free text (`SEC-18`, `data-model-assessment.md` section 8); `AlertRuleRecipient.user` cascades, so deleting a user silently removes them from routing (`account_master/models.py:1245`).

### 2.14 Reporting and analytics — Partial (and inconsistent with Part 10)

**Exists:** six reports — portfolio breakdown, past-due aging, NPL analysis, top-20 NPL accounts, officer performance, index (`reporting/views.py:14`, `:75`, `:157`, `:231`, `:295`, `:419`). Spec: `portfolio-metrics`.

**Gaps:** all unauthenticated (`SEC-01`); formulas live inline in views (Part 12.2 violated); `loan_portfolio_breakdown` annotates the latest exposure per account (`reporting/views.py:27`-`:35`) with no as-of date parameter, so historical reporting is impossible (Part 10 "Historical reports must use the relevant historical reporting date"); officer performance groups by a free-text id (`:295`+); no collection-efficiency, recovery-rate, compromise-performance, strategy-effectiveness, provision-coverage, or write-off metrics exist (7 of the 13 Part 10 indicators missing).

### 2.15 Imports — Partial

**Exists:** CSV import for borrowers, accounts, exposures with whole-file validation, exact headers, ISO dates, no silent coercion, idempotent re-import (`account_master/services/csv_import.py:142`, `:215`, `:299`, `:412`); management commands; iAccs read-only sync with schedule-based DPD (`account_master/services/iaccs/loader.py:336`, `iaccs/dpd.py:19`); demo seeding. Specs: `csv-import`, `iaccs-sync`, `demo-data`.

**Gaps:** no import batch persistence or audit trail (`SEC-10`); no configurable field mapping (hard-coded headers); no import preview; no Excel support (Part 4.1 requires CSV **and** Excel); no payment import at all (Parts 4.1 item 5, 5.2); no duplicate detection beyond within-file natural keys (`csv_import.py:570`); no reconciliation or exception queue; connector abstraction absent (`iaccs/connection.py:78` reads fixed env keys).

### 2.16 Search — Implemented

**Exists:** `SearchView` with `LoginRequiredMixin` (`account_master/views/search.py:8`), highlighting.

**Gaps:** none identified within scope. Results are not account-scoped, which is a `SEC-08` consequence.

### 2.17 Authentication, roles, and profile — Partial

**Exists:** django-allauth (`remedial/urls.py:9`), custom `User` with four roles (`users/models.py:6`-`:15`), `profile` view (`users/views.py:8`), role decorators (`account_master/decorators.py:10`, `:37`, `:68`), system-administrator role migration (`users/migrations/0003_assign_system_administrator_role.py`). Spec: `self-service-profile`.

**Gaps:** open signup granting `ACCOUNT_OFFICER` (`SEC-16`); no org unit (`SEC-08`); no session-hardening review; no password-expiry or MFA requirement in the instructions, so none is missing by spec.

### 2.18 Missing capabilities (whole instruction Parts with no implementation)

| Capability | Instruction | Status |
|---|---|---|
| Payment transaction import and storage | 5.2 | **Missing** |
| Payment reconciliation, matching rules, exception queue | 5.3 | **Missing** |
| Configurable field mapping and import templates | 4.1, 4.2 | **Missing** |
| Import preview and persisted import history | 4.2, 4.3 | **Missing** |
| Excel (.xlsx) import | 4.1 | **Missing** |
| Organizational-unit and account-level authorization | 7.2 | **Missing** |
| Generic maker-checker with self-approval prohibition | 7.4 | **Missing** |
| Cross-cutting audit event log | 7.5, 13 Phase 1.10 | **Missing** |
| CBS connector abstraction and per-CBS configuration | 4.4 | **Missing** |
| Institution/branch configuration for multi-bank deployment | 11 | **Missing** |
| PFRS 9 impairment separated from monitoring indicators | 9 | **Missing** (deliberately deferred by Part 9) |
| Collection efficiency, recovery rate, compromise performance, strategy effectiveness, provision coverage, write-off/recovery reporting | 10 | **Missing** |
| Deployment automation and edition/licensing | 13 Phase 5 | **Missing** |

## 3. Summary

| Status | Count of capabilities |
|---|---|
| Implemented | 3 (litigation, escalation, search) |
| Partial | 14 |
| Missing (capability or named indicator) | 13 items |

The pattern is consistent: the *recording* plane is largely built (borrowers, loans, exposure, strategies, escalation, litigation, alerts), while the *verification and governance* plane is not (payments, reconciliation, audit trail, object authorization, KPI definitions). That split is what the roadmap addresses.

---

Snapshot: `ada4a046d3f06047b6b37935977ee0c1ea4fabe6` (application source identical to `0c324a17d70784ccf31af1a546fd604751d5d76b`).
