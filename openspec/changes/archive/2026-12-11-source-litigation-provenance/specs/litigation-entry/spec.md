# Spec Delta

## ADDED Requirements

### Requirement: Officer raises litigation entries in bulk for source-flagged accounts

The system SHALL let an account officer raise account-level litigation entries in one batch for accounts whose recorded source status reports litigation, creating one PENDING_APPROVAL entry per eligible account attributed to that officer with the batch's target strategy type and start date, and SHALL never create or decide an entry automatically.

#### Scenario: Batch raises one pending entry per flagged account

- **WHEN** an account officer submits a bulk raise with a target strategy type and start date for accounts whose source status reports litigation
- **THEN** one PENDING_APPROVAL litigation entry is created per eligible account, attributed to that officer, with the source status named in its rationale

#### Scenario: Re-submitting a completed batch creates nothing

- **WHEN** the officer submits the same batch again after its entries were created
- **THEN** no new entries are created and every account is reported as skipped for an active entry

#### Scenario: Nothing is auto-derived

- **WHEN** an import writes accounts whose source status reports litigation
- **THEN** no litigation entry is created until an officer raises one

### Requirement: Bulk raise skips ineligible accounts and reports each reason

The system SHALL skip an account that already holds an active entry and an account whose security forbids the batch's target strategy type, creating no entry for it, and SHALL report every skipped account together with the reason it was skipped.

#### Scenario: Accounts with an active entry are skipped and reported

- **WHEN** an account in the requested batch already holds a PENDING_APPROVAL or APPROVED entry
- **THEN** no new entry is created for it and the batch reports it as skipped

#### Scenario: A target type the account's security forbids is skipped and reported

- **WHEN** the batch targets Foreclosure and an account in the batch is not SECURED
- **THEN** no entry is created for that account and the batch reports it as skipped with the security reason
