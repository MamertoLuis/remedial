# Spec Delta

## MODIFIED Requirements

### Requirement: Non-administrators view core-mirrored records read-only

The system SHALL render all list and detail views of Borrower, LoanAccount, and Exposure for every authenticated user holding an assigned role, and SHALL NOT present create, edit, or delete controls for those records to users without the SYSTEM_ADMINISTRATOR role.

#### Scenario: Non-administrator sees read-only detail view

- **WHEN** a user with a role other than SYSTEM_ADMINISTRATOR opens a Borrower or LoanAccount detail page
- **THEN** the page renders the record data without create, edit, or delete actions for it

#### Scenario: Administrator sees edit controls

- **WHEN** a user with the SYSTEM_ADMINISTRATOR role opens the same detail page
- **THEN** the page renders the create, edit, or delete actions for the record

#### Scenario: Account with no assigned role is refused

- **WHEN** an authenticated user whose role is empty opens a Borrower or LoanAccount list or detail page
- **THEN** the response is 403 and the record data is not rendered
