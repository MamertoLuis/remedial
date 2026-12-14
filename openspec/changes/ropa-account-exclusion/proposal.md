# Proposal

## Why

`ROPA` (Real and Other Properties Acquired) reaches the application only as an inert provenance string on `LoanAccount.source_status`; nothing branches on it. In the live iAccs book that is not a display gap. Thirteen SLC-12 loans are designated ROPA (`loan.LoanSTATUS = 18`), and six of them still carry balances totalling **₱2,871,851.65** with schedule-derived DPD of 982-4,928 days. They import as ordinary NPL accounts: the snapshot cascade opens a demand ladder, the NPL reports list them, the NPL ratio counts them, and — since security is now imported — they pass the Foreclosure security gate because all thirteen are secured. A ROPA account is a property the bank has already acquired, not a loan to collect. Leaving it in the collection book inflates NPL and keeps a 100% loan-loss provision against an asset the bank already holds.

## What Changes

- The importer records the source loan-status **code** (`loan.LoanSTATUS`) on the loan account, and ROPA is recognised by code `18` — one greppable constant, never label text. The label stays recorded as provenance and still drives nothing.
- **ROPA overrides security**: a ROPA account records `SECURED` regardless of `LoanSecurityType`, and is no longer counted in the "unknown security flag" import warning.
- **ROPA means closed**: the account's derived status becomes `CLOSED` while the source designates it ROPA, so it leaves the active portfolio, the past-due and NPL ratios, the account list and the provision-coverage denominator. The override is re-derived on every snapshot, so a loan that leaves ROPA returns to its schedule-derived status on the next import.
- **The fact plane stays honest**: the delinquency snapshot keeps its computed DPD, classification and NPL flag. ROPA is excluded where NPL is consumed, not by falsifying the snapshot.
- **No loan-loss provision while ROPA**: provisioning records a zero-rate current row instead of the classification rate, superseding the previous provision and preserving history.
- **The ladder closes with a new reason `ropa`** and does not reopen while the account remains ROPA; it starts again normally once the source moves the loan out of ROPA.
- **Litigation entries cannot be raised on a ROPA account**; an existing approved entry remains as audit history.
- **BREAKING**: none for the data model — one additive nullable column and one new choice value. Behaviour changes for the 6 live ROPA accounts that still carry balances.

## Capabilities

### New Capabilities

- (none — every behaviour belongs to an existing capability.)

### Modified Capabilities

- `iaccs-sync`: the importer records the source status code and applies the ROPA rules for security and derived status.
- `portfolio-metrics`: ROPA accounts are excluded from NPL and past-due computation and carry no loan-loss provision.
- `notice-escalation-ladder`: the ladder closes with reason `ropa` and stays closed while the account is ROPA.
- `litigation-entry`: a ROPA account is ineligible for a litigation entry.

## Impact

- **Code**: `account_master/models.py` (source status code field, `is_ropa`, `CloseReason.ROPA`), one additive migration, `services/iaccs/{loader,mapper}.py` (the code is carried from the already-selected `LoanSTATUS` column; security override), `services/main.py` (write rule for the code), `services/classification.py` (derived-status override), `services/escalation_service.py` (close and open guards), `services/litigation_service.py` (raise guard), `services/ecl_service.py` (zero-rate row), `reporting/views.py` (the two snapshot-keyed NPL reports), `admin.py`, `forms.py`, templates.
- **Dependencies**: none added.
- **Systems**: the next import flips 6 accounts from NPL to CLOSED, closes their open ladders with `ropa`, and leaves the 7 already-closed ROPA accounts unchanged. Security records do not change (13 of 13 are already secured).
- **Data**: additive column; no rewrite or destructive operation. Historical delinquency and ECL rows are preserved; the current provision is superseded by a zero-rate row.
- **Docs**: `docs/TECHNICAL-MANUAL.md` (import, status derivation, ladder close reasons) and `docs/DEMO-USER-MANUAL.md` (ROPA account visibility).

<!-- @sdd-state -->
```yaml
version: "2.3.0"
feature_id: "ROPA-ACCOUNT-EXCLUSION"
phase: "IMPLEMENT"
status: "COMPLETED"
last_update: "2026-12-14T07:35:05Z"
evidence_checksum: ""
```
