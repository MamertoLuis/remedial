# Dependency Map

Covers `docs/instructions.md` Phase 0 items 4, 6, 8. Shows how modules actually call each other, so a change can be scoped without guessing at blast radius.

## 1. Intended layering, and where it is broken

`docs/instructions.md` 12.2 requires views to authenticate, validate, invoke a service, and return; business logic belongs in services.

```
INTENDED                              ACTUAL
view --> service --> model            view --> model          (many views query directly)
                                      view --> service --> model
                                      model.save() --> other models   (compromise schedule)
                                      view --> ORM aggregation        (all reports)
```

| Violation | Evidence | Consequence |
|---|---|---|
| Schedule generation in `save()` | `compromise_agreement/models.py:74`-`:117` | Any `save()` on an agreement deletes and rebuilds installments; no transaction boundary; triggered from forms, admin, shell |
| Report logic in views | `reporting/views.py:14`-`:418` | No reuse, no service-level tests, no as-of parameter |
| Views querying models directly | `account_master/views/account.py:31`-`:130`, `borrower.py:13`-`:58`, `delinquency.py:81`, `collection_activity.py:12`-`:25` | Duplicated filtering; no single place to add account scoping (`SEC-08`) |
| Service used only for writes | `views/exposure.py:5`, `views/borrower.py:5`, `views/delinquency.py:5` | Reads bypass any future authorization layer |

## 2. Ingest path

```
                      +---------------------------+
  CSV file ---------->| services/csv_import.py    |
                      |  import_borrowers_file    |  :215
                      |  import_accounts_file     |  :299
                      |  import_exposures_file    |  :412
                      +------------+--------------+
                                   |
                  +----------------+-----------------+
                  |                                  |
                  v                                  v
      services/__init__ re-exports            services/iaccs/dpd.py
      main.upsert_borrower      :25              compute_dpd_for_loan   :19
      main.upsert_loan_account  :48                     |
      main.upsert_exposure      :81                     v
                  |                            services/iaccs/loader.py
                  v                                   |  (schedule fetch)
              models.Borrower                         v
              models.LoanAccount              services/iaccs/connection.py
              models.Exposure                 query()          :110
              models.DelinquencyStatus
                  |
                  v
      main._auto_create_delinquency_status  :113
      classification.derive_*               :23, :42, :59
      escalation_service.sync_escalation_on_snapshot  :339
      ecl_service.update_ecl_provision      :68
```

Citations: `account_master/services/csv_import.py:28`, `:215`, `:299`, `:412`, `:444`, `:521`; `account_master/services/main.py:16`-`:18`, `:113`, `:140`, `:177`; `account_master/services/iaccs/loader.py:36`-`:37`; `account_master/services/iaccs/dpd.py:16`.

### 2.1 iAccs sync path

```
management/commands/import_from_iaccs.py
        |  imports services.iaccs.connection           :18
        |  imports services.iaccs.loader.sync_from_iaccs :19
        v
services/iaccs/loader.py
    fetch_loan_masters      :124
    fetch_loan_aggregates   :138
    fetch_schedules         :155
    fetch_loan_repayments   :232
    build_records           :268
    import_loans            :336  --> main.upsert_* (indirectly, via defaults builders)
        |
        +--> services/iaccs/mapper.py  render_loan_id :36, compute_schedule_dpd :73
        +--> services/iaccs/connection.py  query :110  (read-only guard _is_read_only :100)
```

### 2.2 The coupling that defeats CBS-agnosticism

`import_exposures_file` requires a live iAccs connection even when the input is a plain CSV:

- `csv_import.py:412` accepts `conn=None`, then hard-fails: `"Exposure imports require a live iAccs connection (MYSQL56_* env) to compute days past due from the repayment schedule."` (`:425`-`:428`).
- `:444` lazily imports `services/iaccs/dpd` and `:521` calls it per row.
- The command that wraps it imports `services.iaccs.connection` directly (`account_master/management/commands/import_exposures.py:16`).

Part 4.1 requires the standard edition to import CSV without a CBS. Today a bank with no iAccs install cannot import exposures at all. Recorded as `SEC-21`. The coupling is also encoded in the existing `csv-import` spec ("as in the iaccs import"), so fixing it needs a delta spec, not just code.

Secondary coupling: `csv_import.py:505`-`:514` refuses to write a row when an `IACCS`-sourced snapshot already exists for the same account and date. That is iAccs provenance awareness inside a generic importer.

## 3. Strategy / approval / compromise chain

```
views/remedial_strategy.py
  create_remedial_strategy      :23  --> services.strategy_service.create_strategy_recommendation :184
  update_remedial_strategy      :54  --> strategy_service./ *_check_entry_gates :79
  remedial_strategy_detail      :78
  _handle_strategy_post        :118  --> strategy_service.select_action :251
                                   --> strategy_service.execute_action  :278
                                   --> StrategyApproval (models :534)
  approval_queue               :204  --> strategy_service.list_pending_approvals :422
        |
        +--> services/litigation_service.py  (imported at :10)
        |
        v
models.RemedialStrategy :66 --> StrategyAssessment :284 (OneToOne, :316)
                            --> StrategyAction :394 --> StrategyActionCatalogEntry :366 (PROTECT)
                            --> StrategyApproval :534 (approver PROTECT :550)
                            --> CompromiseAgreement :10 (CASCADE, compromise/models :31)
                                  --> CompromiseInstallment :119
```

Citations: `account_master/views/remedial_strategy.py:10`, `:23`, `:54`, `:118`, `:204`; `account_master/services/strategy_service.py:79`, `:184`, `:251`, `:278`.

**Coupling note:** `strategy_service` does **not** import `compromise_agreement`; the link is a forward FK from `compromise_agreement` back into `account_master.models`. That direction is why compromise logic can be extracted without touching strategy code, and why `CompromiseAgreement.strategy` cascading is the only structural dependency (`SEC-06`).

**Coupling note:** `litigation_service` is imported by the *strategy* view (`remedial_strategy.py:10`) but `litigation_service` does not import `strategy_service`; the gate is documented as a comment reference (`litigation_service.py:8`). The dependency is one-way at runtime and duplicated in intent.

## 4. Escalation / notice chain

```
services/main.py
  upsert_delinquency_status :143 --> sync_escalation_on_snapshot :140/:177
                                          |
                                          v
                            services/escalation_service.py
                              get_open_state      :40
                              get_first_stage     :50
                              get_next_stage      :55
                              start_escalation    :75
                              close_escalation   :145
                              issue_notice       :174
                              recommend_terminal :232
                              has_pending_ptp    :265
                              pause_escalation   :285
                              sync_escalation_on_snapshot :339
                                          |
                                          v
                            models.EscalationStage :1318
                            models.EscalationState :1346
                            models.Notice          :1413

views/escalation.py :5 --> escalation_service.get_open_state, issue_notice
```

`escalation_service` imports only `..models` (`:13`) and Django time helpers (`:11`). It has no dependency on strategy, alert, or compromise modules, which makes it the cleanest extraction candidate in the codebase.

## 5. Alert chain

```
services/alert_service.py
    imports: ..models :9, compromise_agreement.models :18,
             ..services.dashboard_service :19
        |
        +--> AlertService.get_alert_counts      (views/dashboard.py:16, alert_list.py:59, alerts_api.py:13)
        +--> AlertService.get_active_alerts     (views/dashboard.py:17, alerts_api.py:14)
        +--> AlertService.acknowledge_alert     (alerts_api.py:70, :286)
        +--> AlertService.resolve_alert         (alerts_api.py:99)
        +--> AlertService.dismiss_alert         (alerts_api.py:128)
        |
        v
models.Alert :867, AlertRule :1093, AlertRuleRecipient :1239, AlertLog :1254
```

`alert_service --> dashboard_service --> compromise_agreement.models` is the longest cross-app chain in the system: evaluating an alert pulls portfolio KPIs, which pull compromise installments. That means an alert refresh touches the compromise app even though alerts have no compromise-specific rule.

## 6. Reporting dependencies

```
reporting/views.py :6  --> account_master.models.LoanAccount, Exposure,
                           DelinquencyStatus, RemedialStrategy
```

All six reports depend on `account_master` models only. They do **not** import `DashboardService`, do not share KPI definitions with the dashboard, and re-implement "latest exposure per account" independently:

| Report | Latest-snapshot technique | Citation |
|---|---|---|
| `loan_portfolio_breakdown` | `Subquery` + `Coalesce` | `reporting/views.py:24`-`:35` |
| `past_due_aging_summary` | latest `DelinquencyStatus` per account | `:75`+ |
| `npl_portfolio_analysis` | latest delinquency filter | `:157`+ |
| `top_20_npl_accounts` | latest delinquency | `:231`+ |
| `loan_officer_performance_summary` | group by `account_officer_id` | `:295`+ |

`DashboardService` (`services/dashboard_service.py:32`) computes overlapping KPIs with a different implementation. Two sources of truth for "total portfolio" exist: `DashboardService.get_portfolio_kpis()` and `loan_portfolio_breakdown`. They can disagree. Recorded as part of the reporting change; no `SEC-nn` because the impact is report inconsistency, not a security defect.

## 7. Service module callers

Every module under `account_master/services/` and its callers.

| Module | Imports | Callers |
|---|---|---|
| `main.py` | models `:6`; `ecl_service` `:16`; `escalation_service` `:17`; `classification` `:18` | `services/__init__` `:1`; `demo_seed.py:21`; `views/account.py:17`, `borrower.py:5`, `exposure.py:5`, `delinquency.py:5`, `collection_activity.py:5`; `management/commands/import_*.py`, `test_snapshot.py`; tests |
| `classification.py` | `decimal` only `:14` | `services/__init__` `:11`; `main.py:18`; `management/commands/repair_legacy_npl_rows.py:24`, `load_dummy_delinquency.py:3`, `update_delinquency.py:4` |
| `csv_import.py` | models `:27`; `services` upserts `:28`; lazy `iaccs.dpd` `:444` | `management/commands/import_borrowers.py:10`, `import_accounts.py:12`, `import_exposures.py:15` |
| `ecl_service.py` | models `:6` | `services/__init__` `:21`; `main.py:16`; `views/account.py:277` (inline); `management/commands/update_ecl_provisions.py:5` |
| `provision_service.py` | models `:3` | `services/__init__` `:20` (star import); `account_master/admin.py:25`; tests |
| `escalation_service.py` | models `:13` | `services/__init__` `:26`; `main.py:17`; `views/escalation.py:5` |
| `litigation_service.py` | `users.models.User` `:13`; models `:15` | `services/__init__` `:38`; `views/litigation.py:9`; `views/remedial_strategy.py:10` |
| `strategy_service.py` | models `:23` | `views/remedial_strategy.py:10`; tests (no re-export in `__init__`) |
| `activity_service.py` | models `:6`; compromise models `:13` | `views/dashboard.py:6` |
| `alert_service.py` | models `:9`; compromise models `:18`; `dashboard_service` `:19` | `views/dashboard.py:7`, `alert_list.py:5`, `alerts_api.py:4` |
| `dashboard_service.py` | models `:19`; compromise models `:27` | `views/dashboard.py:5`; `alert_service.py:19`; `management/commands/repair_legacy_npl_rows.py:25` |
| `demo_seed.py` | `main.upsert_exposure` `:21`; models `:22`; `users` `:18` | `management/commands/seed_demo.py:16` |
| `iaccs/connection.py` | `pymysql` `:23` | `iaccs/loader.py:37`; `management/commands/import_from_iaccs.py:18`, `import_exposures.py:16` |
| `iaccs/loader.py` | `mapper` `:36`; `connection.query` `:37` | `iaccs/dpd.py:16`; `management/commands/import_from_iaccs.py:19` |
| `iaccs/mapper.py` | stdlib only `:19`-`:21` | `iaccs/loader.py:36`; `iaccs/dpd.py:16` |
| `iaccs/dpd.py` | `loader`, `mapper` `:16` | `csv_import.py:444`-`:521`; `tests_csv_import_contract.py:19` |
| `iaccs/__init__.py` | empty | — |

## 8. Cross-app dependency direction

```
reporting ----------> account_master
compromise_agreement -> account_master
account_master.alert_service -----------> compromise_agreement   (via dashboard_service)
account_master.activity_service --------> compromise_agreement
account_master.dashboard_service -------> compromise_agreement
account_master.csv_import -------------> account_master.iaccs
```

`account_master` is not a leaf: it imports `compromise_agreement.models` from three services (`activity_service.py:13`, `alert_service.py:18`, `dashboard_service.py:27`) while `compromise_agreement` imports `account_master.models` back (`compromise_agreement/models.py:3`). That is a **circular app dependency** at the module level. It works because Django imports models lazily, but it means neither app can be extracted first without breaking the other. Recorded as a roadmap sequencing constraint for the service-extraction change.

## 9. Blast-radius notes for the roadmap

| If you change | You must also check |
|---|---|
| `main.upsert_exposure` / `upsert_delinquency_status` | `csv_import`, `iaccs.loader`, `demo_seed`, 5 view modules, 4 management commands, `escalation_service`, `ecl_service` |
| `CompromiseAgreement.save()` | every write path that touches an agreement: 2 CBVs, 1 function view, admin, `load_dummy_compromise`, tests |
| `LoanAccount` fields | `reporting/views.py:295` (officer performance), `dashboard_service`, `main`, `iaccs.mapper.build_loan_defaults`, all account templates |
| `classification.derive_*` | `main`, `escalation_service.sync_escalation_on_snapshot`, `ecl_service`, 3 management commands, `portfolio-metrics` spec |
| `Alert.EntityType` values | alert-service evaluations, templates, fixtures, and any stored `entity_type` rows (`SEC-18`) |

## 10. Handoff

| Finding | Register id |
|---|---|
| CSV exposure import requires live iAccs | `SEC-21` |
| Circular `account_master` ↔ `compromise_agreement` dependency | roadmap sequencing note (section 8) |
| Duplicate portfolio KPI implementations | reporting change, section 6 |
| Dead alert bulk routes (map shows single caller) | `SEC-17` |

---

Snapshot: `ada4a046d3f06047b6b37935977ee0c1ea4fabe6` (application source identical to `0c324a17d70784ccf31af1a546fd604751d5d76b`).
