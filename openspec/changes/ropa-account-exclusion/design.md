# Design

See `proposal.md` — Why. This design applies because the change is cross-cutting (importer, mapper, classification, escalation, litigation, provisioning, reports) and touches a decision-driving field.

## Context

Constraints established by inspection of the code and the live iAccs source (`iaccsuplandruralbank01`, server 5.6.43):

- `cts_type` holds the loan-status lookup: `11 Current`, `12 Past Due Not Yet Non-Performing`, `13 In Litgtn`, `14 Restruct`, `18 ROPA`, `21 Past Due Non Performing`. `loan.LoanSTATUS` is a tinyint FK to it, and `loader._MASTER_SQL` already selects `l.LoanSTATUS` and joins `cts_type`; only the write is missing.
- There is no ROPA table, column, or loan-to-asset link in the source. `assetprofile` and `assetacquisition` are the fixed-asset register, not ROPA. The loan status code is the only ROPA signal.
- The live book holds 13 ROPA loans, all `LoanSecurityType = 1`. Seven have zero outstanding and already derive `CLOSED`; six carry balances totalling ₱2,871,851.65 with schedule DPD of 982-4,928, so they derive `NPL` and open ladders today.
- `status` is derived, not authored: `upsert_exposure`/`upsert_delinquency_status` call `_update_loan_account_status`, which calls `derive_status(classification, outstanding_balance)` and then `sync_escalation_on_snapshot`. `views/account.py` also exposes a manual status-cycle action.
- NPL is consumed in two ways: status-keyed (dashboard ratios, past-due aging, provision coverage, active portfolio) and snapshot-keyed (`reporting/views.py` filters `delinquency_statuses__npl_flag=True`).
- ECL provisioning is a `post_save` handler on `DelinquencyStatus`, keyed on the snapshot classification, and writes a new `ECLProvisionHistory` row while marking the previous one `is_current=False`.
- `EscalationState.CloseReason` already carries `cured`, `arrangement`, `terminal`, `litigation`; `close_escalation` is idempotent (returns `None` when no open state exists).

## Goals / Non-Goals

**Goals**

- One recognisable ROPA predicate, derived from a stable source classifier, that every rule can read without querying iAccs.
- A derived `CLOSED` state that reverses on the next snapshot when the source moves the loan out of ROPA.
- Keep the delinquency snapshot an honest audit record while removing ROPA from every NPL consumer.

**Non-Goals**

- Reclassifying ROPA balances out of the loan portfolio total; `loan_portfolio_breakdown` continues to sum all accounts and will show ROPA under a `CLOSED` row.
- Modelling the ROPA asset register (property records, valuation, disposal).
- Reworking the strategy lifecycle for closed accounts; existing strategies are left untouched.
- Cleaning source data where the label and code disagree.

## Decisions

### D1 — ROPA is recognised by source code `18`, persisted on the account

Add a nullable `source_status_code` integer to `LoanAccount`, written by the importer from the already-selected `LoanSTATUS` column, and expose `is_ropa` as a property comparing it to a single module constant `ROPA_STATUS_CODE = 18`. The raw code is stored rather than a boolean so the rule stays greppable and the same field can carry other code-based mappings later.

Alternatives: label matching on `source_status` (rejected — the label is operator-editable in the core system, and the `actvtlog` audit shows the source's own labels drifting); balance-equals-zero (rejected — six of thirteen ROPA loans still carry balances, and many ordinary settled loans also reach zero).

### D2 — Honest fact plane, exclusion at consumption (Option A)

The delinquency snapshot keeps its computed DPD, classification, and NPL flag. ROPA is removed from NPL where NPL is consumed. The status override removes ROPA from every status-keyed consumer for free; only the two snapshot-keyed report queries need an explicit exclusion, and that exclusion is written once and reused.

Alternative: neutralise the snapshot (write `C`/`npl_flag=False`/`Current` for ROPA). Rejected — it produces a self-contradictory row (DPD 4,080 with classification `C`), destroys the evidence of why the account was delinquent, and would have to be re-suppressed on every import or the next snapshot restores `L`.

### D3 — The override lives in `derive_status`, fed by `is_ropa`

`derive_status` stays a pure function and gains an `is_ropa` argument; `_update_loan_account_status` passes the account's flag. Because every write path funnels through it, one change covers import, CSV, and manual snapshots, and the value is recomputed on every snapshot, so leaving ROPA restores the schedule-derived status without an operator action.

Alternative: a separate `is_closed_by_ropa` dimension. Rejected — it duplicates the status vocabulary and forces every existing status consumer to learn a second axis.

### D4 — Ladder close reason `ropa`, guarded by state rather than a transition

Add `CloseReason.ROPA` and a first branch in `sync_escalation_on_snapshot`: if the account is ROPA, close any open state with that reason; otherwise fall through to the existing arrangement/cured/delinquent logic. `start_escalation` refuses while the account is ROPA. Because the guard reads current state, it is idempotent and needs no previous-value comparison.

Alternatives: detect the ROPA transition in the importer (rejected — misses manual and CSV writes, and a missed transition leaves a ladder open forever); reuse `litigation` as the close reason (rejected — conflates two different exits and misreports the account's history).

### D5 — Provisioning records a zero-rate current row

`update_ecl_provision_for_account` checks the account's ROPA flag and writes a zero rate and zero amount with a ROPA remark, superseding the previous row while preserving it in history. When ROPA ends, the next snapshot writes the classification-based rate again.

Alternatives: skip provisioning for ROPA (rejected — the last 100% row stays `is_current`, so the double count survives); delete the provision rows (rejected — destroys the audit trail).

### D6 — Security override applied before the unknown-flag counter

`loan_security_from_source` receives the status code and returns `SECURED` for ROPA before consulting the flag; the import's unknown-security counter treats a ROPA loan as known. The source flag still governs every non-ROPA loan.

Alternative: rely on the flag alone (rejected — a null or unsecured flag would import a ROPA account as unsecured, contradicting the domain rule and silently withholding the security precondition).

### D7 — Litigation eligibility enforced in the service

`raise_litigation_entry` declines a ROPA account, and the bulk raise adds ROPA to its skip reasons and reports it like the existing ones. The guard belongs in the service because it owns the "one active entry per account" invariant, not in the view or form.

Alternative: hide the form action only (rejected — the service is callable from the bulk path and tests, and a UI-only guard is not an invariant).

```mermaid
flowchart TD
    A["iAccs loan master"] --> B["LoanSTATUS code + label + security flag"]
    B --> C["LoanAccount.source_status_code + source_status"]
    C --> D{"code = 18?"}
    D -- yes --> E["is_ropa = true"]
    D -- no --> F["is_ropa = false"]
    E --> G["loan_security = SECURED"]
    E --> H["derive_status -> CLOSED"]
    E --> I["close ladder with reason ropa"]
    E --> J["provision rate = 0"]
    H --> K["status-keyed consumers exclude ROPA"]
    J --> L["snapshot-keyed NPL reports apply one shared exclusion"]
    C --> M["delinquency snapshot keeps DPD, classification, npl_flag"]
    M --> L
```

## Risks / Trade-offs

- **[Manual status cycle can flip a ROPA account's status until the next import]** → Disable or annotate the status action for ROPA accounts and state on the account page that the source owns the closed state, mirroring the existing `loan_security` treatment.
- **[The close reason hides a concurrently approved arrangement]** → ROPA is checked first by design; the ladder history still records the earlier transitions, and the approved arrangement keeps its own record.
- **[An approved litigation entry survives the ROPA designation]** → Accepted: an approved entry is irrevocable by design, so it remains as audit history while the ladder closes with `ropa`.
- **[`loan_portfolio_breakdown` still totals ROPA balances]** → Accepted and stated as a non-goal; the balance moves from the NPL slice to the CLOSED slice rather than leaving the report.
- **[The delinquency activity feed still shows ROPA classification changes]** → Accepted: the feed is history, and suppressing it would falsify the record; it is not an NPL computation.
- **[Source code drift]** → The constant is one greppable value; if iAccs ever renumbers ROPA, the import records the new code and no account is treated as ROPA until the constant is updated.

## Migration Plan

1. Add the nullable `source_status_code` column and the `ropa` choice; no data rewrite.
2. Deploy; existing accounts have no code until the next import, so no behaviour changes yet.
3. Run `import_from_iaccs` for the normal backfill: it records the code, flips the six live ROPA accounts to `CLOSED`, closes their ladders with `ropa`, and supersedes their provisions with zero-rate rows.
4. Verify: thirteen accounts carry code 18, six changed status, seven unchanged, no security value changed.
5. Rollback: revert the code and re-import; the nullable column is harmless, and the next snapshot restores derived statuses, reopens ladders for delinquent non-ROPA accounts, and restores classification-based provisioning. Ladders closed with `ropa` remain closed with that reason, which is accurate history.

## Open Questions

- Whether ROPA should get a dedicated chip and account-list filter (today it is visible only as `source_status` on the detail page and as a `CLOSED` row). Deferrable; it changes presentation, not behaviour.

<!-- @sdd-state -->
```yaml
version: "2.3.0"
feature_id: "ROPA-ACCOUNT-EXCLUSION"
phase: "IMPLEMENT"
status: "COMPLETED"
last_update: "2026-12-14T07:35:05Z"
evidence_checksum: ""
```
