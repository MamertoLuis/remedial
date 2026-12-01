# Spec Delta

## MODIFIED Requirements

### Requirement: Restyle preserves functional behavior

The restyle SHALL preserve every existing URL name, view name, template context variable, form field name, form `method` and `action`, GET filter parameter name, pagination parameter (`page`), search parameter, and export endpoint; the system SHALL present the same data and results as before the restyle. An endpoint MAY be retired only when an approved capability change explicitly retires it and names the retired route in that change's proposal.

#### Scenario: All existing routes still resolve

- **WHEN** a user navigates to any route that existed before the restyle and has not been retired by an approved capability change
- **THEN** the route resolves with the same URL name and renders the same underlying data

#### Scenario: Form and filter parameters are unchanged

- **WHEN** a user submits any existing form or filter that reads or writes through GET or POST parameters
- **THEN** the parameter names and values accepted are exactly those accepted before the restyle

#### Scenario: Export endpoints keep their format

- **WHEN** a user triggers any existing export action (for example, the term sheet PDF)
- **THEN** the export is produced by the same endpoint in the same format as before

### Requirement: Destructive actions confirm first

Destructive or status-changing actions (deleting a borrower, changing account status, acknowledging/resolving/dismissing alerts) SHALL require confirmation through the shared confirm modal before the action is submitted, while the action's endpoint and effect SHALL remain as defined by the capability that owns it. Marking an installment paid is no longer such an action, because paid state is derived from recorded source data.

#### Scenario: Destructive action requires confirmation

- **WHEN** a user triggers a destructive or status-changing action
- **THEN** a confirmation modal appears and the action is only submitted after the user confirms

#### Scenario: Confirmation does not change the action

- **WHEN** a user confirms a destructive action in the modal
- **THEN** the request is sent to the endpoint that action owns with the same parameters and produces the same effect as before