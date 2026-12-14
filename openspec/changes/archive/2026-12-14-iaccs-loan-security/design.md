# Design

See `proposal.md` — Why. This design applies the conditional check: it is a
cross-cutting change (loader, mapper, command summary, admin, form, template) touching a
decision-driving field, so the technical choices are recorded here rather than left to
implementation.

## Context

Constraints established by inspection of the code, the application database, and the
iAccs schema dump (`/home/mamerto/Workspace/mysql-docker/New Project 20261210 1711.sql`,
server 5.6.43, database `iaccsuplandruralbank01`):

- `loan.LoanSecurityType` is a tinyint FK to the two-row `loansecurity` lookup
  (`1 Secured`, `2 Unsecured`). `LoanAccount.LOAN_SECURITY_CHOICES` is exactly those two
  values, so the mapping is identity, not a translation table.
- Over the 9,187 SLC-12 loans in the dump — which match the application's 9,187 accounts
  one-to-one with zero unmatched keys — the flag is `1` for 434, `2` for 8,747 and NULL
  for 6. The application currently holds `UNSECURED` for all 9,187 (`remedial/db.sqlite3`).
- The 434 secured loans split by current derived status: 392 CLOSED, 19 PERFORMING,
  17 NPL, 6 PAST_DUE. By source label: 383 Current, 16 Past Due Non Performing,
  16 In Litgtn, 13 ROPA, 5 Past Due Not Yet Non-Performing, 1 Restruct. Every ROPA loan is
  secured.
- `loan_security` is read by `strategy_service.record_decision` (Foreclosure requires
  SECURED), `litigation_service.raise_source_flagged_batch` (skips Foreclosure targets on
  non-secured accounts), `RemedialStrategyForm`/assessment form (hide the Foreclosure
  choice), the account list filter (`views/account.py:52`), two report payloads
  (`reporting/views.py:198,279`), and three templates. `upsert_loan_account` writes it on
  every call, so whichever caller supplies it last owns it.
- `source_status` set the precedent for a source-provided field: read-only in admin
  (`admin.py:60`), annotated on the account detail page
  (`account_detail.html:44-45`), and written only by callers that know it
  (`main.py:74-77`). `loan_security`, by contrast, is in the officer's account form field
  list (`forms.py:93`).

## Goals / Non-Goals

**Goals**

- Every imported account records the security value the bank's core system holds.
- Unknown source values are visible in the import report, never silently absorbed.
- The authority for the field is unambiguous to an officer looking at the account, even
  though the field stays writable.

**Non-Goals**

- No import of `Collateral` rows (`LoanCOLLTYPE`, `LoanCOLLAMT`, `LoanCOLLDESC`,
  `LoanCOLL_DateLatestAppraisal`). The model and `StrategyAssessment.collaterals` are
  ready for that, but it is a separate capability with its own value semantics.
- No reconciliation rule for the 126 loans where `LoanCOLLTYPE` and the security flag
  disagree.
- No officer-override mechanism and no provenance column: under this change the source is
  the single authority for security.
- No CSV provenance guard. The CSV contract keeps requiring an explicit `loan_security`;
  that value survives until the next iAccs import, which is what "source wins" means.
- No change to the Foreclosure rule itself, the litigation bulk-raise eligibility rules,
  or the ECL/cascade behaviour.

## Decisions

### D1 — The stored flag is the only accepted source; heuristics are rejected by data

The two obvious derivations are wrong in the live book, so neither is implemented:

| Candidate derivation | Measured outcome |
|---|---|
| `LoanCOLLAMT` is set ⇒ secured | 5,112 loans carry an amount, only 434 are secured — 4,648 false positives; and 98 of the 434 secured loans carry no amount |
| Product (`SLT`) ⇒ secured | Salary Loans: 7 secured of 2,170; Other Purposes Loan: 326 of 6,797; even ROPA and Small/Medium Scale are near-total but not total |
| `LoanCOLLTYPE = 7 (UNSECURED)` ⇒ unsecured | agrees on 8,631 of 8,747 unsecured loans, but disagrees on 126 (10 flagged secured with an "UNSECURED" collateral type; 116 flagged unsecured while naming a collateral type, 90 of them residential real estate) |

`LoanSecurityType` is the dedicated classifier with a dedicated two-row lookup; the
collateral fields describe what collateral was recorded, which is a different question and
is wrong for 90 loans even as a proxy.

### D2 — Source wins on every import; the edit surfaces say so

`upsert_loan_account` already writes `loan_security` from `defaults`, so "source wins" is
the default behaviour once the mapper supplies the value — no new write path. The
consequence (an officer edit is reverted by the next run) is made visible rather than
prevented:

- Django admin: `loan_security` joins `source_status` in `readonly_fields`, with the list
  filter retained (`admin.py:59-60`).
- Officer account form: field stays writable, gains a `help_text` stating that the next
  iAccs import overwrites it (`forms.py:93` field list, `_AccountForm` widget/help text).
- Account detail page: rendered with the same "recorded from the core banking source"
  annotation pattern as `source_status` (`account_detail.html:41,44-45`).

Alternatives rejected:

| Option | Why not |
|---|---|
| Set on create only, never overwrite | The source is the authority; a stale secured flag would keep Foreclosure open on a loan the bank has reclassified as unsecured, which is the more dangerous error direction. |
| Add `source_loan_security` + officer-editable `loan_security` | Correct if the bank wants an override, but no requirement asks for one; it doubles the write paths and needs its own spec. Deferred, not silently added. |
| Make the form field read-only | Manual and CSV-created accounts must still be able to declare security, and there is no reliable "imported by iAccs" marker (`source_status` is blank for one imported loan). |
| Keep it editable with no annotation | The field would silently revert, which is the failure mode this change exists to remove. |

### D3 — Unknown flags import as unsecured and are counted, in both modes

`LoanSecurityType` NULL (6 loans, all CLOSED) or any future value outside {1, 2} maps to
`UNSECURED`, and the summary gains a counter for "loans with no usable source security
flag". Unsecured is the safe direction (it can only withhold Foreclosure, never grant it),
and the component disagrees with the model default only in that the value is now derived
from the source record and reported.

The counter must be produced from the record itself, not from database state, so the
dry-run parity contract shipped in `2026-12-14-fix-iaccs-dry-run-report` keeps holding: the
preview and the write run report the same number.

### D4 — Mapping is identity, and it lives in the mapper

`LoanSecurityType` 1 → `SECURED`, 2 → `UNSECURED`, everything else → `UNSECURED`. The
`_MASTER_SQL` join is `LEFT JOIN loansecurity ls ON ls.LoanSecurityID = l.LoanSecurityType`
and selects `ls.LoanSecurityDesc` (plus the raw id for the unknown-value count, or the
label alone if the id proves unnecessary). The mapping itself sits in
`mapper.build_loan_defaults` next to the other field derivations, keeping `loader.py` to
SQL and wiring.

An integer comparison against `1` is deliberate instead of matching the label text: labels
are display data and could be relabelled in the source; the id is the stable classifier.

### D5 — The tension with provenance is stated, not hidden

`iaccs-sync` already requires that the recorded source status label drives nothing. This
change adds the one imported field that *does* drive a decision, so the spec states the
distinction explicitly (see the delta's final scenario) rather than leaving a reader to
infer that all imported values are inert.

## Risks / Trade-offs

- **[10 loans flagged secured while their collateral type reads "UNSECURED" become
  Foreclosure-eligible.]** → The manager approval on the strategy/litigation decision is
  the control, and the account shows both the recorded security and the source label. The
  disagreement list is raised with the bank for source correction.
- **[434 recorded values change on the next import, 42 of them live.]** → That is the
  point; the change is visible in the import summary and the accounts' detail pages, and
  the gate still requires the ladder/litigation/rescind preconditions.
- **[An officer's correction is silently reverted.]** → Mitigated by the three edit-surface
  changes (D2) so the authority is visible before and after the edit. A true override is a
  separate change if the bank asks for one.
- **[CSV account imports can still write a conflicting security value that the next iAccs
  import overwrites.]** → Accepted and documented; adding a provenance guard for accounts
  would change the `csv-import` contract and is out of scope.
- **[Six loans with no flag are reported as unknown forever.]** → They are all CLOSED, so
  nothing is gated; the counter stays visible until the bank fills the source field.

## Migration Plan

1. Land the SQL join, the mapper mapping, the summary counter, the three edit-surface
   changes, tests and docs in one commit. No migration, no deployment step.
2. Run `import_from_iaccs --dry-run --cutoff <date>` and confirm the preview reports the
   `security_unknown` count without writing.
3. Run the import: 434 accounts flip to `SECURED`, 8,747 stay `UNSECURED`, the 6 unknown
   are reported. Verify the 13 ROPA and 16 secured in-litigation accounts now pass the
   Foreclosure security check.
4. Rollback: revert the commit and re-run the import — the mapper stops supplying the
   field and `upsert_loan_account` falls back to its `UNSECURED` default, restoring
   today's state. No data migration to reverse.

## Open Questions

None that affect the specs, the approach, or the task breakdown. Whether the bank wants an
officer override for security, and whether collateral rows should be imported, are
recorded non-goals that would each need their own change.

<!-- @sdd-state -->
```yaml
version: "2.3.0"
feature_id: "iaccs-loan-security"
phase: "VERIFY"
status: "COMPLETED"
last_update: "2026-12-14T00:00:00Z"
evidence_checksum: "60d5f09"
```
