# Spec Delta

## MODIFIED Requirements

### Requirement: Past due loan definition

A loan SHALL be considered past due when its days past due is at least 1, where days past due is derived from the loan's repayment schedule and therefore already captures unpaid amortizations; past due SHALL include every non-performing loan, which is past due by definition. An account the source designates ROPA SHALL NOT be considered past due.

#### Scenario: Loan with one day past due is past due

- **WHEN** a loan has exactly 1 day past due
- **THEN** the loan is counted as past due

#### Scenario: NPL loans are counted as past due

- **WHEN** a loan is non-performing (more than 90 days past due)
- **THEN** the loan is also counted as past due

#### Scenario: Current loan is not past due

- **WHEN** a loan has 0 days past due
- **THEN** the loan is not counted as past due

#### Scenario: Total past due balance includes NPL

- **WHEN** the Total Past Due balance KPI is computed
- **THEN** it sums the outstanding principal of every past due loan, including the outstanding principal of NPL loans

#### Scenario: ROPA account is not past due

- **WHEN** a ROPA account has 4,080 days past due on its repayment schedule
- **THEN** it is not counted as past due and its balance is not in the past due total

### Requirement: NPL loan definition

A loan SHALL be classified as non-performing (NPL) when its days past due is more than 90 days; a loan with exactly 90 days past due SHALL NOT be classified NPL and SHALL remain counted as past due. An account the source designates ROPA SHALL NOT be classified NPL regardless of its days past due.

#### Scenario: Exactly 90 days is not NPL

- **WHEN** a loan has exactly 90 days past due
- **THEN** the loan is not classified NPL and remains counted as past due

#### Scenario: Below 90 days is not NPL

- **WHEN** a loan has 89 days past due
- **THEN** the loan is not classified NPL

#### Scenario: More than 90 days is NPL

- **WHEN** a loan has 91 or more days past due
- **THEN** the loan is classified NPL

#### Scenario: ROPA account is not NPL

- **WHEN** a ROPA account has 4,080 days past due on its repayment schedule
- **THEN** it is not classified NPL and does not appear in any NPL report or NPL count

### Requirement: Past Due Ratio

The system SHALL report a Past Due Ratio equal to the number of past due loans (including NPL) divided by the number of accounts in the active portfolio, expressed as a percentage; the active portfolio SHALL exclude CLOSED and WRITEOFF accounts, and ROPA accounts SHALL be excluded from both the numerator and the denominator.

#### Scenario: NPL loans are in the ratio numerator

- **WHEN** the Past Due Ratio is computed
- **THEN** NPL loans are included in the past due count that forms the numerator

#### Scenario: Denominator is the active portfolio

- **WHEN** the Past Due Ratio is computed
- **THEN** CLOSED and WRITEOFF accounts are excluded from the denominator

#### Scenario: ROPA accounts leave the ratio

- **WHEN** the Past Due Ratio is computed for a portfolio containing ROPA accounts with balances
- **THEN** those accounts are in neither the numerator nor the denominator

#### Scenario: All active loans past due

- **WHEN** every account in the active portfolio is past due
- **THEN** the Past Due Ratio is 100%

#### Scenario: No active loan past due

- **WHEN** no account in the active portfolio is past due
- **THEN** the Past Due Ratio is 0%

### Requirement: NPL Ratio shares the active-portfolio denominator

The NPL Ratio SHALL equal the number of NPL loans divided by the same active-portfolio denominator as the Past Due Ratio, so both ratios use one denominator definition that excludes CLOSED and WRITEOFF accounts. ROPA accounts SHALL be excluded from the NPL numerator.

#### Scenario: Written-off accounts excluded from NPL ratio

- **WHEN** the NPL Ratio is computed
- **THEN** WRITEOFF accounts are excluded from the denominator

#### Scenario: Same denominator as Past Due Ratio

- **WHEN** the NPL Ratio is computed
- **THEN** its denominator is the same active-portfolio denominator used by the Past Due Ratio

#### Scenario: ROPA accounts do not enter the NPL numerator

- **WHEN** the NPL Ratio is computed for a portfolio containing a ROPA account with a balance
- **THEN** the account is not counted as NPL

### Requirement: Portfolio-by-status breakdown

The portfolio-by-status breakdown SHALL present Current, Past Due, and Written Off slices, where the Past Due slice covers the umbrella definition (including NPL) and NPL is shown as a nested subset of Past Due. A ROPA account SHALL be presented as CLOSED and SHALL NOT contribute to the Past Due or NPL slices.

#### Scenario: NPL is nested under Past Due

- **WHEN** the portfolio-by-status breakdown is rendered
- **THEN** the Past Due slice includes the NPL balance and NPL is displayed as a subset of Past Due

#### Scenario: Slices cover the portfolio

- **WHEN** the portfolio-by-status breakdown is rendered
- **THEN** the Current, Past Due, and Written Off slices together account for the full portfolio

#### Scenario: ROPA balance sits in the closed slice

- **WHEN** the portfolio-by-status breakdown is rendered for a portfolio containing a ROPA account with a balance
- **THEN** its balance is presented under CLOSED and is absent from the Past Due and NPL slices

## ADDED Requirements

### Requirement: ROPA accounts carry no loan-loss provision

While an account is designated ROPA, rule-based provisioning SHALL record a zero provision rate and zero provision amount as the current provision for its exposure, superseding the previous provision while preserving it in history. Provisioning SHALL return to the classification-based rate once the account is no longer designated ROPA.

#### Scenario: ROPA account provisions nothing

- **WHEN** the provisioning cascade runs for an exposure whose account is designated ROPA
- **THEN** the current provision records a zero rate and zero amount, and the earlier classification-based provision remains in history

#### Scenario: Provisioning resumes after ROPA ends

- **WHEN** a later snapshot finds the account no longer designated ROPA
- **THEN** provisioning returns to the classification-based rate for the exposure

#### Scenario: Provision coverage ignores ROPA

- **WHEN** the provision coverage ratio is computed
- **THEN** ROPA accounts are absent from both the provision total and the NPL exposure total

<!-- @sdd-state -->
```yaml
version: "2.3.0"
feature_id: "ROPA-ACCOUNT-EXCLUSION"
phase: "IMPLEMENT"
status: "COMPLETED"
last_update: "2026-12-14T07:35:05Z"
evidence_checksum: ""
```
