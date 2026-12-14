# iaccs-sync Specification

## Purpose

Keeps the remedial portfolio synchronized with the iAccs core-banking source by providing canonical loan and borrower identity mapping and point-in-time exposure/delinquency ingestion through a single-hop, read-only import command.

## Requirements

### Requirement: Canonical loan identity from the iAccs loan key

The system SHALL map each iAccs loan, identified by the five-part loan key (BR_CODE, SLC_CODE=12, SLT_CODE, REF_NO, CLIENTID), to exactly one LoanAccount whose loan_id is rendered as `{BR_CODE:02d}-12-{SLT_CODE:02d}-{REF_NO}-{CLIENTID}`. Re-importing an existing loan key SHALL update the existing account and create no duplicate.

#### Scenario: New loan is created from its five-part key

- **WHEN** the importer encounters an iAccs loan key that has no matching LoanAccount
- **THEN** the system creates a LoanAccount whose loan_id is rendered from the five-part key

#### Scenario: Existing loan is updated in place

- **WHEN** the importer encounters an iAccs loan key that already has a matching LoanAccount
- **THEN** the system updates that account's fields and creates no duplicate

### Requirement: Borrower identity from the client key

The system SHALL map each iAccs client, identified by (ClientIDBrCode, ClientID), to exactly one Borrower whose borrower_id is derived from the client key, and SHALL link every imported LoanAccount to the borrower referenced by that loan's CLIENTID.

#### Scenario: Borrower is created and linked

- **WHEN** the importer processes a loan whose client has no matching Borrower
- **THEN** the system creates the Borrower, records its derived borrower_id, and links the LoanAccount to it

#### Scenario: Borrower is reused across loans

- **WHEN** the importer processes multiple loans that share the same client
- **THEN** all those LoanAccounts link to the same Borrower and no duplicate Borrower is created

### Requirement: Point-in-time exposure with schedule-based days past due

The system SHALL record, for each loan and cutoff date, a point-in-time Exposure snapshot containing principal outstanding and days past due. Days past due SHALL be computed by the aggregate-shortfall rule: walk the loan's `amortsched` installments in due-date order, find the oldest installment whose cumulative scheduled principal due exceeds total principal repaid, and take (cutoff minus that due date) in days — floored at 0, and 0 when that due date has not arrived.

#### Scenario: Snapshot is upserted per account and as-of date

- **WHEN** the importer imports an exposure for a loan and cutoff date that already has an Exposure row
- **THEN** the existing row is updated in place with the new balance and days past due

#### Scenario: Current loan reports zero days past due

- **WHEN** scheduled principal due through the cutoff is fully covered by repayments
- **THEN** the Exposure records 0 days past due

#### Scenario: Underpaid loan reports days past due

- **WHEN** the oldest installment whose cumulative principal due exceeds repayments fell due 95 days before the cutoff
- **THEN** the Exposure records 95 days past due

### Requirement: Existing derivation cascade runs unchanged

When the importer writes an Exposure, the system SHALL trigger the existing cascade that derives DelinquencyStatus (aging bucket, classification, NPL flag) from days past due, updates LoanAccount.status, and creates rule-based ECL provisioning through delinquency post-save handling. The authoritative iAccs classification (cts_type) SHALL NOT override the derived classification.

#### Scenario: Imported delinquency moves account to NPL and provisions

- **WHEN** an exposure with 95 days past due is imported for an account
- **THEN** the account's status becomes NPL and a rule-based ECL provision record is created for the exposure's as-of date

#### Scenario: Source classification does not override derivation

- **WHEN** a loan's iAccs status and the app's derived classification would differ
- **THEN** the app keeps the classification derived from days past due

### Requirement: Read-only source access with no partial writes on failure

The importer SHALL execute only read statements against the iAccs MySQL database, resolve connection settings from the environment (MYSQL56_* convention), and never modify the source database. Row-level failures SHALL be collected and reported without aborting the remaining loans, and the command SHALL exit non-zero when any row failed.

#### Scenario: Source database unreachable

- **WHEN** the importer cannot connect to the iAccs database
- **THEN** the command fails with a clear error and writes no data to the Django database

#### Scenario: A single loan fails mid-import

- **WHEN** one loan row fails validation while other loans succeed
- **THEN** the successful loans are written, the failure is reported, and the command exits non-zero

### Requirement: Import command contract

The system SHALL expose a management command `import_from_iaccs` that accepts a required cutoff date and an optional branch filter, and a `--dry-run` flag that reports what would be created or updated without writing rows. In both modes a row that cannot be imported SHALL be collected and reported, not abort the run.

#### Scenario: Dry run writes nothing

- **WHEN** the importer runs with `--dry-run`
- **THEN** it reports the borrowers, accounts, and exposures it would create or update and writes no rows

#### Scenario: Dry run reports the same creates and updates as the import

- **WHEN** a borrower, loan account, or exposure for the snapshot already exists in the database
- **THEN** the dry run reports that row as an update, and a dry run over the same snapshot and database reports exactly the counts the write run produces, including after a previous successful import

#### Scenario: A row that cannot be imported is reported, not fatal

- **WHEN** one source row cannot be mapped or probed — for example a loan whose reference or client key is null
- **THEN** that row is reported as an error naming the row, the other rows are still counted, and the command exits non-zero because rows failed

#### Scenario: Branch filter limits the import

- **WHEN** the importer runs with a branch filter
- **THEN** only loans of that branch are imported

### Requirement: Source loan status is carried as provenance

The importer SHALL record the loan status label the source reports for each loan on its loan account, so the status the core banking system holds stays visible after import, and SHALL NOT let that recorded label drive account status, classification, aging, NPL, escalation, or any strategy.

#### Scenario: Source status is recorded on the account

- **WHEN** the importer processes a loan whose source status is "In Litgtn"
- **THEN** the loan account records "In Litgtn" as its source status while its derived status continues to come from days past due

#### Scenario: Provenance does not override derivation

- **WHEN** the source reports a status that disagrees with the derived account status or classification
- **THEN** the derived values stand and the source label is retained only as provenance

#### Scenario: Re-import refreshes the recorded status

- **WHEN** a later import finds the same loan key reporting a different source status
- **THEN** the recorded source status is updated on the existing account and no duplicate account is created

#### Scenario: Accounts imported before provenance was recorded are backfilled

- **WHEN** an account imported before this behaviour existed is processed by a later import
- **THEN** its source status is filled in from that import

### Requirement: Loan security is carried from the source flag

The importer SHALL record each loan's security classification — secured or unsecured — from the source's `loan.LoanSecurityType` flag on the loan account, SHALL refresh it from the source on every import, and SHALL import a missing or unknown source value as unsecured while reporting the count. That recorded value SHALL gate Foreclosure eligibility; unlike the source status label, it drives a decision.

#### Scenario: Secured loan is recorded as secured

- **WHEN** the importer processes a loan whose source security flag is secured
- **THEN** the loan account records it as secured, and it satisfies the Foreclosure security precondition that previously failed for every imported account

#### Scenario: Unsecured loan is recorded as unsecured

- **WHEN** the importer processes a loan whose source security flag is unsecured
- **THEN** the loan account records it as unsecured

#### Scenario: Missing or unknown source value is imported as unsecured and reported

- **WHEN** a loan's source security flag is null or outside the two known values
- **THEN** the account records unsecured security and the import reports how many loans had no usable source flag, in both the preview and the write run

#### Scenario: Re-import takes the source value

- **WHEN** an existing account's recorded security differs from the source flag
- **THEN** the import overwrites the recorded value with the source value and creates no duplicate account

#### Scenario: The source value overrides an officer edit

- **WHEN** an officer changes an account's security and a later import finds a different source value
- **THEN** the import restores the source value, because the source is the authority for this field

#### Scenario: Security drives Foreclosure while the source status label drives nothing

- **WHEN** an imported account is evaluated for a Foreclosure recommendation
- **THEN** its security precondition is judged on the recorded security value, while the recorded source status label still drives no status, classification, aging, NPL, escalation, or strategy behaviour
