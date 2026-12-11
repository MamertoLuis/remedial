# Spec Delta

## ADDED Requirements

### Requirement: Action catalogs ship with the schema

The system SHALL provision each strategy type's action catalog, including the rescind templates that rescinding an arrangement reuses, as part of the database schema, so an active strategy offers its actions on a freshly migrated database without an operator seeding step.

#### Scenario: Freshly migrated database holds the catalogs

- **WHEN** migrations are applied to a database with no catalog entries
- **THEN** all six strategy types expose their action templates with their approval flags, and the rescind templates used by the officer-declared-failure flow resolve by code

#### Scenario: Seeding preserves administrator tuning

- **WHEN** the seed runs again against a catalog whose template names or approval flags were edited in administration
- **THEN** the edited entries keep their values and any missing entry is added

#### Scenario: Reversal keeps entries that recorded actions reference

- **WHEN** the seeding is reversed while an action or approval references a catalog entry
- **THEN** that entry remains so recorded executions keep their template, and only unreferenced seeded entries are removed
