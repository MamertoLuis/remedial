# Data Model Assessment

Covers `docs/instructions.md` Phase 0 items 3, 5, 7. Complements `architecture-inventory.md` sections 3 and 6.

## 1. Model inventory

25 model classes: 24 concrete plus the abstract `AuditableModel` base (`account_master/models.py:9`).

| Model | App | PK | Purpose | Evidence |
|---|---|---|---|---|
| `User` | users | `id` (BigAuto) | Custom user with a 4-value `role` field | `users/models.py:6`, `:13` |
| `AuditableModel` (abstract) | account_master | — | `created_at/by`, `updated_at/by` on every domain model | `account_master/models.py:9`-`28` |
| `Borrower` | account_master | `borrower_id` (Char) | Borrower master, CBS-mirrored | `account_master/models.py:31`, `:46` |
| `LoanAccount` | account_master | `loan_id` (Char) | Loan master, CBS-mirrored | `account_master/models.py:125`, `:145` |
| `RemedialStrategy` | account_master | `strategy_id` | Strategy record with status lifecycle | `account_master/models.py:66`, `:83` |
| `Guarantor` | account_master | `guarantor_id` | Guarantor detail | `account_master/models.py:209` |
| `Collateral` | account_master | `collateral_id` | Collateral with appraisal date | `account_master/models.py:248` |
| `StrategyAssessment` | account_master | `assessment_id` | One-to-one financial assessment snapshot for a strategy | `account_master/models.py:284`, `:316` |
| `StrategyActionCatalogEntry` | account_master | `catalog_entry_id` | Per-strategy-type action template | `account_master/models.py:366` |
| `StrategyAction` | account_master | `action_id` | Executable action with status | `account_master/models.py:394` |
| `StrategyApproval` | account_master | `approval_id` | Maker-checker decision on an action | `account_master/models.py:534` |
| `LitigationEntry` | account_master | `litigation_id` | Litigation recommendation with approval status | `account_master/models.py:570` |
| `CollectionActivityLog` | account_master | `activity_id` | Collection activity record | `account_master/models.py:642` |
| `Exposure` | account_master | `exposure_id` | Dated balance observation | `account_master/models.py:678` |
| `DelinquencyStatus` | account_master | `delinquency_id` | Dated DPD/classification observation | `account_master/models.py:738` |
| `ECLProvisionHistory` | account_master | `provision_id` | Provision computed per exposure | `account_master/models.py:801` |
| `Alert` | account_master | `alert_id` | Alert with generic entity reference | `account_master/models.py:867` |
| `AlertRule` | account_master | `rule_id` | Alert evaluation rule | `account_master/models.py:1093` |
| `AlertRuleRecipient` | account_master | `id` | M2M through table | `account_master/models.py:1239` |
| `AlertLog` | account_master | `log_id` | Alert action history | `account_master/models.py:1254` |
| `EscalationStage` | account_master | `stage_id` | Ordered ladder template | `account_master/models.py:1318` |
| `EscalationState` | account_master | `escalation_id` | Current ladder position per account | `account_master/models.py:1346` |
| `Notice` | account_master | `notice_id` | Issued notice history | `account_master/models.py:1413` |
| `CompromiseAgreement` | compromise_agreement | `compromise_id` | Approved compromise arrangement | `compromise_agreement/models.py:10`, `:27` |
| `CompromiseInstallment` | compromise_agreement | `installment_id` | Installment schedule row | `compromise_agreement/models.py:119`, `:123` |

`reporting` has no models (`reporting/models.py` is empty); reports compute from `account_master` at request time.

## 2. Referential policy — every FK

Complete list from `grep -n "on_delete" account_master/models.py compromise_agreement/models.py reporting/models.py users/models.py`. No omission.

| Source model | Field | Target | `on_delete` | Citation |
|---|---|---|---|---|
| `AuditableModel` | `created_by` | `users.User` | `SET_NULL` | `account_master/models.py:11`, `:14` |
| `AuditableModel` | `updated_by` | `users.User` | `SET_NULL` | `account_master/models.py:19`, `:22` |
| `RemedialStrategy` | `account` | `LoanAccount` | **`CASCADE`** | `:84`, `:85` |
| `LoanAccount` | `borrower` | `Borrower` | **`CASCADE`** | `:146` |
| `Guarantor` | `account` | `LoanAccount` | **`CASCADE`** | `:223`, `:224` |
| `Collateral` | `account` | `LoanAccount` | **`CASCADE`** | `:266`, `:267` |
| `StrategyAssessment` | `strategy` | `RemedialStrategy` | **`CASCADE`** (OneToOne) | `:316`, `:317` |
| `StrategyAction` | `catalog_entry` | `StrategyActionCatalogEntry` | `PROTECT` | `:412`, `:414` |
| `StrategyAction` | `strategy` | `RemedialStrategy` | **`CASCADE`** | `:417`, `:418` |
| `StrategyApproval` | `action` | `StrategyAction` | **`CASCADE`** | `:545`, `:546` |
| `StrategyApproval` | `approver` | `users.User` | `PROTECT` | `:548`, `:550` |
| `LitigationEntry` | `account` | `LoanAccount` | **`CASCADE`** | `:588`, `:589` |
| `LitigationEntry` | `raised_by` | `users.User` | `SET_NULL` | `:601`, `:603` |
| `LitigationEntry` | `decided_by` | `users.User` | `SET_NULL` | `:609`, `:611` |
| `CollectionActivityLog` | `account` | `LoanAccount` | **`CASCADE`** | `:651`, `:652` |
| `CollectionActivityLog` | `action` | `StrategyAction` | `SET_NULL` | `:654`, `:656` |
| `Exposure` | `account` | `LoanAccount` | **`CASCADE`** | `:685`, `:686` |
| `DelinquencyStatus` | `account` | `LoanAccount` | **`CASCADE`** | `:764`, `:765` |
| `ECLProvisionHistory` | `exposure` | `Exposure` | **`CASCADE`** | `:812`, `:813` |
| `Alert` | `created_by` | `users.User` | `SET_NULL` | `:937`, `:939` |
| `Alert` | `assigned_to` | `users.User` | `SET_NULL` | `:946`, `:948` |
| `AlertRuleRecipient` | `alert_rule` | `AlertRule` | **`CASCADE`** | `:1244` |
| `AlertRuleRecipient` | `user` | `users.User` | **`CASCADE`** | `:1245` |
| `AlertLog` | `alert` | `Alert` | **`CASCADE`** | `:1260`, `:1262` |
| `AlertLog` | `performed_by` | `users.User` | `SET_NULL` | `:1271`, `:1273` |
| `EscalationState` | `account` | `LoanAccount` | **`CASCADE`** | `:1367`, `:1368` |
| `EscalationState` | `current_stage` | `EscalationStage` | `SET_NULL` | `:1370`, `:1372` |
| `Notice` | `account` | `LoanAccount` | **`CASCADE`** | `:1425`, `:1426` |
| `Notice` | `stage` | `EscalationStage` | `SET_NULL` | `:1428`, `:1430` |
| `Notice` | `issued_by` | `users.User` | `SET_NULL` | `:1437`, `:1439` |
| `CompromiseAgreement` | `strategy` | `RemedialStrategy` | **`CASCADE`** | `compromise_agreement/models.py:31` |
| `CompromiseAgreement` | `account` | `LoanAccount` | **`CASCADE`** | `compromise_agreement/models.py:34` |
| `CompromiseAgreement` | `created_by` | `users.User` | `SET_NULL` | `compromise_agreement/models.py:63` |
| `CompromiseAgreement` | `updated_by` | `users.User` | `SET_NULL` | `compromise_agreement/models.py:69` |
| `CompromiseInstallment` | `compromise_agreement` | `CompromiseAgreement` | **`CASCADE`** | `compromise_agreement/models.py:126` |

Non-FK relations: `StrategyAssessment.guarantors`/`collaterals` M2M (`account_master/models.py:351`, `:354`); `AlertRule.recipients` M2M through `AlertRuleRecipient` (`:1164`).

## 3. Referential-integrity defect: `CASCADE` across the historical plane

`docs/instructions.md` 6.1 requires `PROTECT` or archival for borrowers, loan accounts, and historical remedial records. Twenty of the 35 relations are `CASCADE`, and they are precisely the historical ones.

```
Borrower
  +-- LoanAccount            CASCADE   :146
        +-- Exposure                CASCADE   :686
        |     +-- ECLProvisionHistory    CASCADE   :813
        +-- DelinquencyStatus       CASCADE   :765
        +-- RemedialStrategy        CASCADE   :85
        |     +-- StrategyAssessment     CASCADE (OneToOne)  :317
        |     +-- StrategyAction         CASCADE             :418
        |     |     +-- StrategyApproval CASCADE             :546
        |     +-- CompromiseAgreement    CASCADE   compromise:31
        |           +-- CompromiseInstallment CASCADE compromise:126
        +-- CompromiseAgreement     CASCADE   compromise:34 (second parent)
        +-- LitigationEntry         CASCADE   :589
        +-- CollectionActivityLog   CASCADE   :652
        +-- EscalationState         CASCADE   :1368
        +-- Notice                  CASCADE   :1426
        +-- Guarantor               CASCADE   :224
        +-- Collateral              CASCADE   :267
```

Deleting one `Borrower` row therefore removes the complete recovery history of every account that borrower holds. `delete_borrower` is reachable by any `SYSTEM_ADMINISTRATOR` (`account_master/views/borrower.py:95`), so this is a live single-click data-loss path, not a theoretical one. Recorded as `SEC-06`.

`CompromiseAgreement.strategy` is also `CASCADE` (`compromise_agreement/models.py:31`), which means deleting a strategy record silently deletes the approved compromise and all its installments — a financial record destroyed by a non-financial action.

## 4. Constraint gaps

`grep -rn "CheckConstraint\|MinValueValidator\|validators=" --include=models.py .` returns no matches. There are **zero** database-level or field-level value constraints in the project.

| Instruction 6.3 requirement | Current state | Evidence |
|---|---|---|
| Nonnegative balances | No constraint; `principal_outstanding`, `accrued_interest`, `accrued_penalty` are plain decimals | `account_master/models.py:697`-`699` |
| Valid days past due | No constraint; `IntegerField(default=0)` accepts negatives | `account_master/models.py:700`, `:776` |
| Valid dates | No constraint; `booking_date`/`maturity_date` can be inverted | `account_master/models.py:147`-`148` |
| Valid payment amounts | No payment model exists to constrain | see section 6 |
| Valid installment schedules | `amount_due` unconstrained; `number_of_installments` accepts 0 | `compromise_agreement/models.py:53`, `:130` |
| Valid classification values | `CharField(choices=...)` only; choices are not enforced at the DB level, and `blank=True, null=True` accepts empty | `account_master/models.py:781` |
| Consistent account/borrower relationships | Enforced only by FK existence; no cross-field rules | — |

Application-level guards exist in the import path (`account_master/services/csv_import.py:102`-`:140`) but only for CSV input. Any other writer — console, admin, service caller — bypasses them.

## 5. Snapshot uniqueness defect

`Exposure` and `DelinquencyStatus` both carry a `snapshot_type` field with `EVENT`/`MONTH_END` values (`account_master/models.py:690`-`692`, `:769`-`771`), but their uniqueness rules ignore it:

```
UniqueConstraint(fields=["account", "as_of_date"], name="uniq_exposure_account_asof")        :726-730
UniqueConstraint(fields=["account", "as_of_date"], name="uniq_delinquency_account_asof")     :788-792
```

`docs/instructions.md` 6.2 says: *"Do not permit uniqueness rules to unintentionally prevent valid snapshot types on the same date."* These constraints do exactly that. An `EVENT` snapshot can never coexist with a `MONTH_END` snapshot for the same account and date, so the month-end observation overwrites or is rejected against the event observation. The `snapshot_type` column is currently decorative. Recorded as `SEC-07`.

## 6. Missing entities

Entities that `docs/instructions.md` requires but the schema does not have:

| Missing entity | Required by | Consequence today |
|---|---|---|
| `PaymentTransaction` | Parts 5.2, 5.3; 6.4 | No imported payment can be stored, matched, reversed, or deduplicated. `grep -n "payment" account_master/models.py` returns two comments, no model |
| Payment external reference uniqueness | Part 5.2 | Duplicate payments cannot be prevented because no row exists to compare |
| `ImportBatch` | Parts 4.3, 4.2, 13 Phase 2 | `ImportSummary` is an in-memory dataclass (`account_master/services/csv_import.py:76`-`:89`); batch id, as-of date, uploading user, rejected count, and errors are discarded when the command exits |
| `FieldMapping` / import template | Parts 4.1, 4.2 | Column names are hard-coded per importer (`csv_import.py:142`-`:186`); no configurable mapping |
| `ReconciliationException` | Parts 5.3, 13 Phase 2 | Unmatched payments have nowhere to land; no exception queue |
| `Institution` / `OrganizationUnit` | Parts 7.2, 11 | No org unit exists, so organizational authorization has no subject |
| Generic `AuditEvent` | Part 7.5, 13 Phase 1 item 10 | Audit is limited to per-model `created_by/updated_by` and `AlertLog`; no cross-cutting event log |
| Generic approval/maker-checker request | Part 7.4 | Only `StrategyApproval` exists, and only for strategy actions; compromise approval and reconciliation adjustments have no approval subject |
| CBS connector configuration | Part 4.4 | iAccs connection settings come from a fixed `.env` key set (`account_master/services/iaccs/connection.py:78`); no connector abstraction or per-CBS config |

The absence of `PaymentTransaction` is the single largest structural gap between the current schema and the target architecture: the entire Part 5 monitoring model (scheduled amount vs. imported amount vs. applied amount vs. remaining balance) has no place to store its data.

## 7. Audit attribution gaps

Every `created_by`/`updated_by` is `SET_NULL` (`account_master/models.py:14`, `:22`, and the per-model overrides). Deleting a user erases authorship from every record that user touched, while the `PROTECT` on `StrategyApproval.approver` (`:550`) shows the codebase already knows how to preserve an approver reference. Instruction 6.1 and Part 14's "historical records remain auditable" both fail here. Recorded as `SEC-12`.

## 8. Identity and typing defects

| Defect | Evidence | Impact |
|---|---|---|
| `LoanAccount.account_officer_id` is a `CharField`, not a FK to `User` | `account_master/models.py:155` | No way to scope queries to the signed-in officer; officer performance reports must string-match |
| `Alert.entity_id` is a `CharField` with a free-text `entity_type` | `account_master/models.py:910`-`916` | No referential integrity; alerts can point at deleted or non-existent rows |
| `Alert.EntityType.REMEDIAl_STRATEGY` has a lowercase `l` | `account_master/models.py:895` | Any code comparing to `REMEDIAl_STRATEGY` versus a corrected spelling silently mismatches |
| `CompromiseInstallment.status` has only `PAID`/`UNPAID` | `compromise_agreement/models.py:120`-`:122` | No `UPCOMING`, `DUE`, `PARTIALLY_PAID`, `OVERDUE`, `REVERSED`, `CANCELLED` required by 5.4 |
| `CompromiseInstallment.amount_paid`/`payment_date` are user-editable fields | `compromise_agreement/models.py:131`-`:134`; `compromise_agreement/forms.py:32`-`:36` | A human can type a payment into existence, which Part 5.4 forbids |
| `CompromiseAgreement.save()` generates the schedule | `compromise_agreement/models.py:74`-`117` | Business logic in a model `save()`: no transaction boundary, no service layer, and it silently deletes and regenerates installments unless one is `PAID` |

## 9. Migration state

Migrations are versioned (a deliberate reversal of the earlier policy, per `.gitignore:22`): 11 files in `account_master`, 4 in `compromise_agreement`, 4 in `users`, 0 in `reporting`. No destructive migration is pending; the roadmap's schema changes (payment, import batch, snapshot uniqueness) will each require a migration with a rollback plan under instruction 15.6.

## 10. Handoff

| Assessment | Register id |
|---|---|
| `CASCADE` on historical relations | `SEC-06` |
| Missing nonnegative/date/DPD constraints | `SEC-09` |
| Snapshot uniqueness ignores `snapshot_type` | `SEC-07` |
| `SET_NULL` audit attribution | `SEC-12` |
| `account_officer_id` as free text | `SEC-08` (part of object-level authorization) |
| Editable installment payment fields | `SEC-04` |
| `Alert.EntityType` typo | `SEC-13` |
| Missing `PaymentTransaction` / `ImportBatch` | `SEC-10` |

---

Snapshot: `ada4a046d3f06047b6b37935977ee0c1ea4fabe6` (application source identical to `0c324a17d70784ccf31af1a546fd604751d5d76b`).
