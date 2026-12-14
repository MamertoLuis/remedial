# Spec Delta

## ADDED Requirements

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

<!-- @sdd-state -->
```yaml
version: "2.3.0"
feature_id: "iaccs-loan-security"
phase: "VERIFY"
status: "COMPLETED"
last_update: "2026-12-14T00:00:00Z"
evidence_checksum: "60d5f09"
```
