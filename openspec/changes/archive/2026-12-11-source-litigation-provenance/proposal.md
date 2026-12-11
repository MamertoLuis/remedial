# Proposal

## Why

The first production import of the iAccs portfolio exposed a silent data loss: `loader._MASTER_SQL` selects `loan.LoanSTATUS` and `cts_type.CTS_TypeDesc`, and neither is read anywhere. The mapper hands every account over as `PERFORMING` and the cascade re-derives status from days past due, so the source's own portfolio state is discarded. In the live source that state is not a rounding error:

```
  iAccs loan status (SLC 12)          loans
  Current                              8841
  Past Due Non Performing               177
  In Litgtn                              78
  Past Due Not Yet Non-Performing        65
  ROPA                                   13
  Restruct                               12
```

Those 78 in-litigation loans arrive as ordinary NPL accounts. The system's only way to record litigation is an account-level litigation entry, which must be raised by an officer and approved by a manager, one account at a time: 78 raises plus 78 approvals, done by hand, while the ladder opens a First Demand position on every one of them. The same blindness hits ROPA and Restruct, which are invisible to every screen.

## What Changes

- The importer records the source's loan status label verbatim as provenance on the loan account (`source_status`), so `In Litgtn`, `ROPA`, `Restruct`, `Past Due Non Performing` and the rest survive the import and are visible on the account. Provenance only: it drives no derivation, does not override `status`, classification, aging or NPL, and does not create strategies.
- The officer gets a **source-flagged litigation queue**: accounts whose recorded source status indicates litigation and that hold no active litigation entry, raised as entries **in one batch** with a single batch start date and target strategy type. Every entry is created `PENDING_APPROVAL`, attributed to the raising officer, and still requires manager approval — the existing `litigation-entry` invariant (officer raises, manager decides, never auto-derived) is preserved, not weakened.
- An **APPROVED** litigation entry closes the account's open escalation ladder with a new close reason `litigation`, and the snapshot cascade no longer reopens a ladder for an account holding an approved litigation entry. Without that second half, tomorrow's import would recreate the ladder that today's approval just closed.
- The bulk raise reports what it skipped and why (already active entry, target type not permitted for the account's security, no source litigation flag), so a batch of 78 never silently drops rows.
- **BREAKING**: none. The account field is additive and nullable for existing rows; existing ladders keep their current close reasons.

## Capabilities

### New Capabilities

- (none — every behaviour belongs to an existing capability.)

### Modified Capabilities

- `iaccs-sync`: the import carries the source loan status as recorded provenance on the account, without letting it drive derivation.
- `litigation-entry`: officers may raise entries in bulk for accounts the source reports as in litigation; entries remain officer-raised, pending manager approval, and one active per account.
- `notice-escalation-ladder`: an approved litigation entry closes the open ladder and the cascade does not reopen one while that entry is active.

## Impact

- **Code**: `LoanAccount.source_status` plus one additive migration; `services/iaccs/{loader,mapper}.py` to carry `status_desc`; `services/litigation_service.py` for the bulk raise; `services/escalation_service.py` for the `litigation` close reason and the reopen guard; call from `approve_litigation_entry`; one new officer queue view/template/route; admin list display.
- **Dependencies**: none added.
- **Systems**: the next import backfills `source_status` for all 9,187 accounts; the 78 in-litigation loans become visible, and one batch raise plus one approval batch replaces 156 manual actions. Accounts imported before this change keep an empty `source_status` until the next import.
- **Data**: additive column, no rewrite; no destructive operation; the reused 78 ladders close through the normal close path with an audit-visible reason.
- **Decisions recorded**: `ROPA` and `Restruct` are carried as provenance only and drive nothing in this change (mapping them to Foreclosure candidates or `transaction_type` is a later change).
