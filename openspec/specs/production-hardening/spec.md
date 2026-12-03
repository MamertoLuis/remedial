# production-hardening Specification

## Purpose

Defines what a production deployment must never expose or contain. Development surfaces that leak request internals, secrets committed as configuration, sample-data commands, and unused infrastructure dependencies are production defects, not conveniences.

## Requirements

### Requirement: Development surfaces are unreachable outside debug

When debug is disabled, the system SHALL NOT expose the debug toolbar, any debug inspection route, or any diagnostic view that returns request metadata. Those surfaces MAY be available while debug is enabled.

#### Scenario: Debug route in production settings

- **WHEN** the application runs with debug disabled and a client requests a debug inspection route
- **THEN** the system SHALL return not-found and SHALL NOT return request metadata

#### Scenario: Debug toolbar absent from production

- **WHEN** the production settings module is loaded
- **THEN** the debug toolbar SHALL NOT be installed or placed in the middleware chain

#### Scenario: Diagnostics available in development

- **WHEN** the application runs with debug enabled
- **THEN** the developer-facing debug surfaces MAY be used

### Requirement: Production inherits the security middleware

The production settings module SHALL derive its middleware chain and app registry from the base settings, removing only development-only entries, so that an authentication or role-presence gate added to the base cannot be absent from a production deployment.

#### Scenario: Production carries both gates

- **WHEN** the production settings module is loaded
- **THEN** its `MIDDLEWARE` SHALL contain the authentication gate and the role-presence gate, in that order

#### Scenario: Filtering, not re-declaring

- **WHEN** a middleware is added to the base chain
- **THEN** the production chain SHALL include it without an edit to the production settings module

### Requirement: No credentials in the repository

The repository SHALL NOT contain credentials, keys, or passwords in source, templates, or configuration files. Every secret SHALL be read from the environment, and a missing required secret SHALL cause startup to fail rather than fall back to a default.

#### Scenario: Missing required secret fails fast

- **WHEN** the production settings module loads without the required secret key
- **THEN** startup SHALL fail with an explicit error

#### Scenario: No credential literals

- **WHEN** the tracked source tree is scanned for credential-shaped literals
- **THEN** no live credential SHALL be found

### Requirement: Development-only commands are not deployable

Sample-data, dummy-data, and diagnostic management commands SHALL NOT be available in a production deployment. They MAY be available when an explicit development flag is set.

#### Scenario: Production command list

- **WHEN** the command list is inspected under production settings
- **THEN** sample, dummy-data, and diagnostic commands SHALL NOT be listed

### Requirement: Declared runtime dependencies are used

The project SHALL NOT declare a runtime dependency that no code imports, and SHALL NOT ship a message-broker or API framework without a demonstrated requirement.

#### Scenario: Unused dependency removed

- **WHEN** the dependency manifest is inspected
- **THEN** every declared runtime dependency SHALL be imported somewhere in the codebase, or be justified in the technical documentation

### Requirement: Linting is part of the delivery gate

The delivery gate SHALL include a static check that fails on undefined names and unused imports, in addition to the existing system check and test suite.

#### Scenario: Undefined name fails the gate

- **WHEN** a change introduces an undefined name
- **THEN** the delivery gate SHALL fail