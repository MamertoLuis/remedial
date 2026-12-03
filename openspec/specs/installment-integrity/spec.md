# installment-integrity Specification

## Purpose

Makes an installment's paid state a consequence of recorded data rather than a human assertion. The core banking system records money; this system may only reflect what was recorded.

## Requirements

### Requirement: No route, form, or action may assert a payment

The system SHALL NOT expose any route, form field, button, or API that sets an installment's paid amount, payment date, or paid status. Those values SHALL be determined only from recorded source data.

#### Scenario: Former manual paid action is gone

- **WHEN** any client requests the former manual paid endpoint
- **THEN** the system SHALL return not-found and SHALL NOT change the installment

#### Scenario: Forged framework header cannot pay

- **WHEN** an unauthenticated client sends a request to any installment route with a framework-identifying header
- **THEN** the system SHALL require authentication and SHALL NOT mark anything paid

#### Scenario: Submitted paid amount is ignored

- **WHEN** a user submits a form containing a paid amount, payment date, or paid status for an installment
- **THEN** the system SHALL ignore those values and the stored installment SHALL be unchanged

### Requirement: Installment financial fields are not user-editable

An installment's paid amount, payment date, and status SHALL NOT be editable through any user-facing form. Only non-financial attributes may be edited by a user.

#### Scenario: Update form excludes financial fields

- **WHEN** the installment update form is rendered
- **THEN** it SHALL NOT present a paid amount, payment date, or paid status control

#### Scenario: Installment state is derived

- **WHEN** an installment's state is displayed without any recorded source payment
- **THEN** it SHALL be shown as unpaid, regardless of user intent
