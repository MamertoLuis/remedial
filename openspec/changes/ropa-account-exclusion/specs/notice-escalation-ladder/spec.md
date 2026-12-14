# Spec Delta

## MODIFIED Requirements

### Requirement: Escalation closes on cure, arrangement approval, or terminal recommendation

The system SHALL close an account's escalation state when (a) the account's status returns to performing, (b) an approved compromise or restructuring arrangement exists for the account, (c) the officer reverses the terminal stage by recommending Legal Action or Foreclosure, which SHALL create an active RemedialStrategy of the corresponding type, (d) an account-level litigation entry on the account is approved, or (e) the source designates the account ROPA. A ladder closed because of an approved arrangement SHALL remain closed if that arrangement is later rescinded; the account escalates through a direct strategy recommendation rather than reopening the ladder.

#### Scenario: Cured account closes the ladder

- **WHEN** the account's mirrored status becomes performing while an escalation state is open
- **THEN** the escalation state is closed with reason "cured"

#### Scenario: Approved arrangement closes the ladder

- **WHEN** a compromise or restructuring arrangement is approved for the account
- **THEN** the escalation state is closed with reason "arrangement" and no further notices are scheduled

#### Scenario: Terminal stage creates a legal or foreclosure strategy

- **WHEN** an officer reaches the terminal stage and recommends Legal Action or Foreclosure
- **THEN** the system closes the escalation state and creates an active RemedialStrategy of type Legal Action or Foreclosure on the account

#### Scenario: Rescinded arrangement keeps the ladder closed

- **WHEN** an arrangement that closed an account's ladder is later rescinded with approval
- **THEN** the escalation state remains closed and no notices are scheduled for the account

#### Scenario: Approved litigation entry closes the ladder

- **WHEN** a manager approves an account-level litigation entry while the account has an open escalation state
- **THEN** the escalation state is closed with reason "litigation" and no further notice is due for the account

#### Scenario: ROPA designation closes the ladder

- **WHEN** a snapshot is imported for an account the source designates ROPA while its escalation state is open
- **THEN** the escalation state is closed with reason "ropa" and no further notice is due for the account

## ADDED Requirements

### Requirement: Ladder does not open while the account is ROPA

While the source designates an account ROPA, the snapshot cascade SHALL NOT create a new escalation state for that account, and the officer SHALL NOT be able to advance or issue a notice on a closed ROPA ladder. The guard SHALL be state-based: once the source no longer designates the account ROPA, a delinquent snapshot SHALL start a ladder normally.

#### Scenario: Later delinquency does not reopen a ROPA ladder

- **WHEN** a snapshot is imported for a delinquent account the source designates ROPA
- **THEN** no new escalation state is created and no notices become due

#### Scenario: Leaving ROPA restores normal escalation

- **WHEN** a later snapshot finds the account no longer designated ROPA and still delinquent
- **THEN** the ladder starts at the first stage as it would for any delinquent account

<!-- @sdd-state -->
```yaml
version: "2.3.0"
feature_id: "ROPA-ACCOUNT-EXCLUSION"
phase: "IMPLEMENT"
status: "COMPLETED"
last_update: "2026-12-14T07:35:05Z"
evidence_checksum: ""
```
