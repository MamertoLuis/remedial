# Spec Delta

## ADDED Requirements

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
