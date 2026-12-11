# Design

See `proposal.md` — Why. The constraints that shape the approach, established by inspection:

- `loader._MASTER_SQL` already selects `l.LoanSTATUS` and `cts.CTS_TypeDesc` (loader.py:50-51); `l.LoanRESTRUCT` is selected as `restructured` (loader.py:52). None is consumed. `mapper.build_loan_defaults` hardcodes `"status": "PERFORMING"` (mapper.py:136), and the cascade re-derives status from days past due. So the plumbing to carry the label exists; only the write is missing.
- `LoanAccount` has `transaction_type` (`NEW`/`RESTRUCTURED`/`RENEWED`, blank/nullable) which the importer never sets; it is not the same vocabulary as the source status label.
- `litigation-entry` forbids auto-derivation in a MUST sentence, and `litigation_service.raise_litigation_entry` already enforces `_require_officer`, a rationale, a start date, and one active entry per account (`get_active_entry`).
- `EscalationState.CloseReason` currently has `cured`, `arrangement`, `terminal`. `start_escalation` already has one reopening guard (`_arrangement_rescinded_after_closure`, escalation_service.py:110) to copy.
- `start_escalation` is called from `sync_escalation_on_snapshot`, which the snapshot path calls on every upsert — so any closure added now will be undone by the next import unless the guard lands in the same change.

## Goals / Non-Goals

**Goals**

- The source's own view of a loan (in litigation, ROPA, restructured, past due) stops disappearing at import and becomes visible on the account.
- Recording 78 in-litigation accounts costs one officer action and one manager decision per account, not 156 manual actions — without changing who is allowed to raise or who decides.
- An account in litigation stops pretending to be mid-escalation, and stays that way across daily imports.

**Non-Goals**

- No automatic litigation entry, approved or pending. The `litigation-entry` invariant stays intact.
- No bulk *approval*. The manager decides each entry; batching that would remove the check the change is preserving (a queue grouping is a UI nicety, not a decision shortcut).
- `ROPA` and `Restruct` stay provenance: no Foreclosure candidate creation, no `transaction_type` mapping, no Restructuring strategy. That is a later change (`strategy-lifecycle` / `institution-configuration`).
- No automatic recording of a true litigation filing date: the source has none.
- No change to the escalation ladder template, stages, or notice mechanics.

## Decisions

### D1 — A `source_status` field on the loan account, carrying the human label

Add `LoanAccount.source_status = CharField(max_length=50, blank=True)` and write `master["status_desc"]` verbatim (truncated to 50). One additive migration; existing rows stay empty until the next import fills them.

Alternatives rejected:

| Option | Why not |
|---|---|
| Store the numeric `LoanSTATUS` code | Unreadable to an officer, and it needs a mapping table that the source can change under us. The label is what the core system's own screens show. |
| Reuse `transaction_type` | Different vocabulary (`NEW`/`RESTRUCTURED`/`RENEWED`), already meaningful, and would collide the moment `Restruct` and `RENEWED` disagree. |
| Store on `Exposure` alongside `source` | Exposure is point-in-time; the loan's portfolio state is a property of the loan, and it must be queryable for the candidate queue without dragging the latest snapshot. |
| New `LoanSourceStatus` history table | Real value one day (status changes over time), but the queue needs "what does the source say now", and history is not required to deliver that. YAGNI now. |

Provenance is explicitly inert: no derivation reads it, `status`/classification/aging/NPL still come from days past due, and the existing `iaccs-sync` requirement that source classification never overrides derivation still holds.

### D2 — The batch raise is an officer action; entries are PENDING_APPROVAL

The queue lives at a new officer-only route ("Source-flagged litigation") listing accounts where `source_status` matches the litigation label set, that hold no active entry, and that are not archived. The officer submits one form: target strategy type (`Legal Action` or `Foreclosure`), batch start date, and confirms. The service creates one `PENDING_APPROVAL` entry per eligible account via the **existing** `raise_litigation_entry` path, with `raised_by` = the officer and a rationale naming the source label and the as-of date of the latest snapshot used.

Alternatives rejected:

| Option | Why not |
|---|---|
| Import creates PENDING entries | Would require rewriting `litigation-entry`'s "never derived from a data signal" requirement, and produces entries with no human author and no rationale an officer stands behind. |
| Import creates APPROVED entries | A machine decision opens legal action. Directly contradicts maker-checker. |
| Per-account manual raise (status quo) | 78 × (raise + approve); this is the cost the change exists to remove. |
| Officer batch raise + manager batch approve | Cheaper, but collapses 78 decisions into one click, which is precisely the control that makes litigation approvals meaningful. Deliberately excluded; a manager may still approve quickly because the queue shows all 78 at once. |

Batch outcomes are reported as created / skipped-active-entry / skipped-security / skipped-no-flag, so a partial batch is never silent.

### D3 — The litigation label set is one named constant

`SOURCE_LITIGATION_LABELS = frozenset({"in litgtn"})` matched case-insensitively against the trimmed `source_status`. A single constant keeps the matching honest and greppable; institution-specific label configuration belongs to change 7's configuration work. To stop a typo from silently hiding accounts, the queue lists every distinct `source_status` present in the book with counts, so an unexpected label such as `In Litign` is visible next to the eligible list rather than invisible.

### D4 — Approving an entry closes the ladder, and the cascade stops reopening it

- `EscalationState.CloseReason` gains `LITIGATION = "litigation"`.
- `litigation_service.approve_litigation_entry` closes any open escalation state through `escalation_service.close_escalation(account, "litigation", user=approver)` after the status transition, so the closure carries the approving manager as actor.
- `start_escalation` gains a guard: when an approved litigation entry exists on the account, return `(None, False)` instead of creating a state — mirroring `_arrangement_rescinded_after_closure`.

The guard is not optional polish: `sync_escalation_on_snapshot` runs on every import, so without it tomorrow's import recreates the exact ladder the approval closed, and the account returns to "escalating" while in court.

Accepted consequence: an approved entry cannot be un-approved, so that account's ladder will not reopen. That is intended — litigation supersedes the notice ladder — and the control that prevents a mistaken approval is the manager's decision, plus Django admin for correction.

### D5 — The start date is the batch date, labelled as such

The source carries no filing date for litigation, so the officer supplies one date for the batch (defaulting to today) and the rationale states that it is the date recorded for the batch, not a verified filing date. Alternative rejected: inferring a start date from the loan's maturity or first delinquency, which is what produced the misleading `2013-04-11` on the one entry raised by hand — the maturity date masquerading as a litigation date.

### D6 — Re-running is a no-op, and that is the safety property

Because `get_active_entry` already refuses a second active entry, re-submitting the batch after approvals creates nothing and reports all 78 as skipped. A partially completed batch can therefore be retried safely without producing duplicates.

## Risks / Trade-offs

- **[The manager queue gains 78 pending entries at once.]** → They share one batch and one rationale shape; the queue is filtered and the officer's report states the batch. Accepted, because the alternative (bulk approval) removes the control.
- **[`source_status` is a snapshot of the label, not its history.]** → A loan that leaves litigation loses the trail. Mitigation: the status that matters for behaviour (the entry) is permanent and audited; provenance refresh is idempotent per import. History is out of scope by D1.
- **[Label drift silently shrinks the eligible set.]** → The distinct-label listing in the queue (D3) makes unknown labels visible; matching is case- and whitespace-insensitive.
- **[A wrong batch start date is frozen onto 78 entries once approved.]** → The value is shown on the entry and in the batch confirmation; correction is a Django admin edit as SYSTEM_ADMINISTRATOR, the same remedy used for the hand-raised entry today.
- **[Approving an entry closes a ladder that was legitimately mid-escalation.]** → That is the point: notices stop when litigation starts. If the litigation ends, the entry cannot be revoked, so a fresh escalation is not possible — recorded as an accepted limitation, and the eventual fix (entry lifecycle / closure) belongs with change 4's approval work.
- **[Provenance field is populated only for accounts the importer touches.]** → A CSV-imported or manually entered account keeps it blank. Accepted: the field is source-specific by definition.

## Migration Plan

1. Add `0004_loanaccount_source_status` (additive, nullable-safe) and the `litigation` close-reason value.
2. Run the import again for the current cutoff: 9,187 accounts gain `source_status`; the eligible set appears in the officer queue.
3. Officer submits one batch (target `Legal Action`, batch date today): 78 entries pending; accounts already holding an active entry are skipped and reported.
4. Manager approves from the queue: each approval closes that account's open ladder with reason `litigation`.
5. Run the import once more and assert no new escalation state appears for those accounts.
6. Rollback: reverse the field migration (drops the column); entries and closures remain as normal business data — no ladder reopen is needed, and the guard disappears with the code.

## Open Questions

None that affect the specs, the approach, or the task breakdown. Whether `ROPA`/`Restruct` should eventually drive Foreclosure candidates or `transaction_type` belongs to a later change and is intentionally not encoded here.
