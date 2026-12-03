# access-control Specification

## Purpose

Defines who may reach banking information and how that decision is enforced: every request for account, strategy, compromise, litigation, alert, or report data requires an authenticated session, accounts are provisioned by an administrator rather than by self-service, and authorization is decided on the server — never by hidden controls, client state, or request headers.

## Requirements

### Requirement: Authenticated access to banking data

Every request for borrower, loan account, exposure, delinquency, collection activity, remedial strategy, compromise agreement, litigation, escalation, notice, alert, and management report information SHALL require an authenticated session. A request without one SHALL NOT render any such data, and SHALL instead redirect to the login page or return a not-found or forbidden response.

#### Scenario: Anonymous report request

- **WHEN** an unauthenticated client requests any management report route
- **THEN** the response SHALL NOT contain report data, and SHALL redirect to login or return 403

#### Scenario: Anonymous portfolio and list requests

- **WHEN** an unauthenticated client requests the account list, the portfolio summary, an account's collection activity list, or the compromise agreement list or detail
- **THEN** the response SHALL NOT contain any borrower, loan, exposure, collection, or compromise data

#### Scenario: Anonymous alert and search requests

- **WHEN** an unauthenticated client requests an alert endpoint or the search endpoint
- **THEN** the response SHALL require authentication and SHALL NOT return alert or borrower data

### Requirement: Administrator-managed account provisioning

The system SHALL NOT create an account or assign an operational role through public self-service registration. Account creation SHALL be performed by an authorized administrator, and creation SHALL NOT apply a default operational role: an account created without a named role SHALL hold an empty role until an administrator assigns one.

#### Scenario: Self-service registration is unavailable

- **WHEN** a client requests the public registration route
- **THEN** the system SHALL NOT create an account, SHALL NOT render a registration form, and SHALL state that accounts are provisioned by an administrator

#### Scenario: Creation applies no default role

- **WHEN** an administrator creates a user without naming a role
- **THEN** the stored account SHALL hold an empty role and SHALL NOT carry the default operational role that self-service registration previously granted

### Requirement: Server-side authorization enforcement

Authorization decisions SHALL be made on the server for every request. The system SHALL NOT treat a hidden or disabled interface control, a client-side check, or the presence or absence of a request header as an authorization decision.

#### Scenario: Forged request header

- **WHEN** a client sends a state-changing request that includes a framework-identifying header but no authenticated session
- **THEN** the system SHALL NOT perform the action, and SHALL require authentication

#### Scenario: Direct URL access bypasses no check

- **WHEN** an authenticated user requests a route their role does not permit
- **THEN** the system SHALL return 403 and SHALL NOT perform the action

### Requirement: CSRF protection on state-changing requests

Every state-changing request SHALL require a valid CSRF token. An endpoint SHALL be exempt only when it is authenticated and the exemption is explicitly documented with its justification; an unauthenticated endpoint SHALL NOT be CSRF-exempt.

#### Scenario: Missing CSRF token

- **WHEN** an authenticated client submits a state-changing request without a valid CSRF token
- **THEN** the system SHALL reject the request with 403 and SHALL NOT write data

#### Scenario: No unauthenticated write endpoints

- **WHEN** any state-changing endpoint is inspected
- **THEN** it SHALL require authentication or carry a documented, justified exemption
