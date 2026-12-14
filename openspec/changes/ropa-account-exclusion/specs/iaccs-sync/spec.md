# Spec Delta

## MODIFIED Requirements

### Requirement: Source loan status is carried as provenance

The importer SHALL record the loan status label the source reports for each loan on its loan account, and SHALL NOT let that label drive account status, classification, aging, NPL, escalation, or any strategy. The source status code SHALL be recorded separately and SHALL drive only the ROPA rules defined in this capability.

#### Scenario: Source status is recorded on the account

- **WHEN** the importer processes a loan whose source status is "In Litgtn"
- **THEN** the loan account records "In Litgtn" as its source status while its derived status continues to come from days past due

#### Scenario: Provenance does not override derivation

- **WHEN** the source reports a status label that disagrees with the derived account status or classification
- **THEN** the derived values stand and the source label is retained only as provenance

#### Scenario: Re-import refreshes the recorded status

- **WHEN** a later import finds the same loan key reporting a different source status
- **THEN** the recorded source status is updated on the existing account and no duplicate account is created

#### Scenario: Accounts imported before provenance was recorded are backfilled

- **WHEN** an account imported before this behaviour existed is processed by a later import
- **THEN** its source status is filled in from that import

#### Scenario: The label stays inert while the code drives ROPA

- **WHEN** the source reports a status label other than ROPA together with the ROPA status code
- **THEN** the account is treated as ROPA, while the recorded label still drives no status, classification, aging, NPL, escalation, or strategy behaviour

### Requirement: Loan security is carried from the source flag

The importer SHALL record each loan's security classification — secured or unsecured — from the source's `loan.LoanSecurityType` flag on the loan account, SHALL refresh it from the source on every import, and SHALL import a missing or unknown source value as unsecured while reporting the count. A loan the source designates ROPA SHALL be recorded as secured regardless of the flag. That recorded value SHALL gate Foreclosure eligibility.

#### Scenario: Secured loan is recorded as secured

- **WHEN** the importer processes a loan whose source security flag is secured
- **THEN** the loan account records it as secured, and it satisfies the Foreclosure security precondition that previously failed for every imported account

#### Scenario: Unsecured loan is recorded as unsecured

- **WHEN** the importer processes a loan whose source security flag is unsecured
- **THEN** the loan account records it as unsecured

#### Scenario: Missing or unknown source value is imported as unsecured and reported

- **WHEN** a loan's source security flag is null or outside the two known values
- **THEN** the account records unsecured security and the import reports how many loans had no usable source flag, in both the preview and the write run

#### Scenario: ROPA overrides an unsecured or missing flag

- **WHEN** the importer processes a loan the source designates ROPA whose security flag is unsecured or missing
- **THEN** the account records secured security and is not counted among the loans with no usable source flag

#### Scenario: Re-import takes the source value

- **WHEN** an existing account's recorded security differs from the source flag
- **THEN** the import overwrites the recorded value with the source value and creates no duplicate account

#### Scenario: The source value overrides an officer edit

- **WHEN** an officer changes an account's security and a later import finds a different source value
- **THEN** the import restores the source value, because the source is the authority for this field

#### Scenario: Security drives Foreclosure while the source status label drives nothing

- **WHEN** an imported account is evaluated for a Foreclosure recommendation
- **THEN** its security precondition is judged on the recorded security value, while the recorded source status label still drives no status, classification, aging, NPL, escalation, or strategy behaviour

## ADDED Requirements

### Requirement: ROPA designation is recorded from the source status code

The importer SHALL record the source loan-status code on each loan account and SHALL treat code `18` as ROPA. The code SHALL be refreshed on every import and written only by callers that supply it, so a CSV or manual write never blanks a recorded code. A loan is ROPA only when its recorded code is `18`; the label text alone never designates it.

#### Scenario: ROPA code is recorded on the account

- **WHEN** the importer processes a loan whose source loan-status code is 18
- **THEN** the loan account records the code and is treated as ROPA

#### Scenario: ROPA recognition does not depend on the label

- **WHEN** the source renames the ROPA label but keeps code 18, or reports a label reading "ROPA" with a different code
- **THEN** the account's ROPA designation follows the code, not the label text

#### Scenario: Re-import reverses a ROPA designation

- **WHEN** a later import finds the same loan reporting a code other than 18
- **THEN** the recorded code is updated and the account is no longer treated as ROPA

#### Scenario: A write without a code does not blank it

- **WHEN** a CSV import or manual account write omits the source status code
- **THEN** the previously recorded code remains unchanged

<!-- @sdd-state -->
```yaml
version: "2.3.0"
feature_id: "ROPA-ACCOUNT-EXCLUSION"
phase: "IMPLEMENT"
status: "COMPLETED"
last_update: "2026-12-14T07:35:05Z"
evidence_checksum: ""
```
