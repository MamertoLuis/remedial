# Spec Delta

## MODIFIED Requirements

### Requirement: Bulk raise skips ineligible accounts and reports each reason

The system SHALL skip an account that already holds an active entry, an account whose security forbids the batch's target strategy type, and an account the source designates ROPA, creating no entry for it, and SHALL report every skipped account together with the reason it was skipped.

#### Scenario: Accounts with an active entry are skipped and reported

- **WHEN** an account in the requested batch already holds a PENDING_APPROVAL or APPROVED entry
- **THEN** no new entry is created for it and the batch reports it as skipped

#### Scenario: A target type the account's security forbids is skipped and reported

- **WHEN** the batch targets Foreclosure and an account in the batch is not SECURED
- **THEN** no entry is created for that account and the batch reports it as skipped with the security reason

#### Scenario: A ROPA account is skipped and reported

- **WHEN** an account in the requested batch is designated ROPA by the source
- **THEN** no entry is created for that account and the batch reports it as skipped with the ROPA reason

## ADDED Requirements

### Requirement: ROPA accounts are ineligible for a new litigation entry

An account the source designates ROPA SHALL NOT accept a new account-level litigation entry, raised singly or in bulk, because the property is already acquired and the account is out of the collection system. An entry that already exists when the account becomes ROPA SHALL remain recorded as audit history and SHALL NOT be revoked automatically.

#### Scenario: Single raise is declined for a ROPA account

- **WHEN** an account officer raises a litigation entry on an account the source designates ROPA
- **THEN** the system declines the raise and creates no entry

#### Scenario: Existing entry survives the ROPA designation

- **WHEN** an account holding a PENDING_APPROVAL or APPROVED entry is later designated ROPA
- **THEN** the entry keeps its recorded state and decision history

<!-- @sdd-state -->
```yaml
version: "2.3.0"
feature_id: "ROPA-ACCOUNT-EXCLUSION"
phase: "IMPLEMENT"
status: "COMPLETED"
last_update: "2026-12-14T07:35:05Z"
evidence_checksum: ""
```
