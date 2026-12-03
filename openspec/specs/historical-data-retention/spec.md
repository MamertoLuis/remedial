# historical-data-retention Specification

## Purpose

Keeps recovery history alive. Exposure snapshots, classifications, strategies, approvals, compromises, installments, notices, and litigation entries are the evidence a bank uses to justify its decisions; removing a parent record must never silently remove that evidence.

## Requirements

### Requirement: Deleting a parent that has history is refused

The system SHALL refuse to delete a record that has dependent historical records, and SHALL surface an error naming the blocking dependants. This applies at minimum to borrowers, loan accounts, exposures, delinquency records, remedial strategies, strategy assessments, strategy actions, strategy approvals, compromise agreements, installments, litigation entries, collection activity records, escalation states, and notices.

#### Scenario: Borrower with loan accounts

- **WHEN** a user attempts to delete a borrower that has at least one loan account
- **THEN** the system SHALL refuse the deletion, SHALL NOT remove the borrower or any dependent record, and SHALL report that history blocks the deletion

#### Scenario: Loan account with exposure history

- **WHEN** a user attempts to delete a loan account that has exposure or delinquency records
- **THEN** the system SHALL refuse the deletion and SHALL preserve every snapshot

#### Scenario: Strategy with an approved compromise

- **WHEN** a user attempts to delete a remedial strategy that is linked to a compromise agreement
- **THEN** the system SHALL refuse the deletion and SHALL preserve the agreement and its installments

#### Scenario: Deletion is still possible when no history exists

- **WHEN** a parent record has no dependent historical records
- **THEN** the system MAY delete it through the authorized administrative path

### Requirement: Legitimate removal is archival, not destructive

When a borrower, loan account, or strategy must leave active use, the system SHALL retain the record and its history in a non-active state rather than deleting it. Archived records SHALL remain readable for audit and reporting.

#### Scenario: Archiving preserves history

- **WHEN** a borrower is removed from active servicing through the supported administrative path
- **THEN** the borrower and all dependent history SHALL remain stored and readable, and SHALL be excluded from active operational lists

#### Scenario: Archived records stay attributable

- **WHEN** an archived record is read later
- **THEN** its creation and last-update attribution SHALL still be present