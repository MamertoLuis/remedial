# Spec Delta

## ADDED Requirements

### Requirement: Ladder template ships with the schema

The system SHALL provision the fixed ladder template as part of the database schema, so a freshly migrated database already holds the ordered stages with their labels, durations, and terminal flag, and SHALL preserve stages an administrator has edited when seeding runs again.

#### Scenario: Freshly migrated database holds the ladder

- **WHEN** migrations are applied to a database with no ladder stages
- **THEN** the ordered template exists (First Demand, Warning, Legal Intent, each of 30 days, the last marked terminal) and the first delinquent account can open an escalation position without any operator seeding step

#### Scenario: Seeding preserves administrator tuning

- **WHEN** the seed runs again against a template whose stage labels or durations were edited in administration
- **THEN** the edited stages keep their values and any missing stage is added

#### Scenario: Reversal keeps stages that recorded history uses

- **WHEN** the seeding is reversed while escalation states or notices reference a stage
- **THEN** those stage rows remain so recorded notices and positions keep their meaning, and only unreferenced seeded stages are removed
