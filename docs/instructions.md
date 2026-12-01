# REMEDIAL LOAN MANAGEMENT SYSTEM (RLMS)
## Master Refactoring Prompt and Architectural Requirements

**Project:** Remedial Loan Management System (RLMS)  
**Organization:** Upland Rural Bank of Dalaguete, Cebu, Inc.  
**Technology Foundation:** Django / Python  
**Refactoring Strategy:** Substantial Architectural Refactoring – No Full Rewrite  
**Product Direction:** Core Banking System Agnostic  
**Primary Purpose:** Loan Collection and Recovery Management

---

# PART 1. PROJECT CONTEXT

## 1.1 Existing Application

The Remedial Loan Management System (RLMS) is an existing Django-based application developed to assist rural banks in managing delinquent loans, collection activities, remedial strategies, compromise agreements, litigation, and loan recovery.

The initial implementation already contains substantial functionality, including:

- Borrower and loan account management.
- Loan exposure monitoring.
- Delinquency classification and monitoring.
- Remedial strategy management.
- Borrower financial assessments.
- Collection activity monitoring.
- Compromise agreements and installment schedules.
- Litigation management.
- Escalation and notice management.
- Alert management.
- ECL/provision monitoring.
- Management dashboards and reports.
- CSV-based data import.

The application is currently operating as a demonstration system on a private server.

The existing source code has undergone an initial static review. Several architectural, financial integrity, access-control, data validation, and reporting weaknesses have been identified.

## 1.2 Strategic Decision

DO NOT REWRITE THE ENTIRE APPLICATION.

Perform substantial architectural refactoring while retaining the existing Django foundation and reusable business functionality.

The objective is to transform the existing application into a secure, maintainable, extensible, and commercially viable banking management product.

Preserve existing functionality unless:
1. It is demonstrably defective.
2. It creates security or financial integrity risks.
3. It conflicts with the approved target architecture.
4. It must be replaced by a better implementation.

Do not discard working business functionality merely to achieve architectural uniformity.

Before implementing major changes, inspect the existing codebase, database schema, migrations, dependencies, services, views, forms, templates, and tests.

Prepare a baseline inventory of existing functionality and dependencies.

---

# PART 2. BUSINESS PURPOSE AND SYSTEM BOUNDARIES

## 2.1 Primary Purpose

RLMS is a management information and operational control tool for loan collection and recovery.

It is intended to help banks:

- Identify delinquent and potentially problematic loan accounts.
- Monitor collection performance.
- Organize and document collection activities.
- Assess borrower financial conditions.
- Recommend appropriate remedial strategies.
- Monitor implementation of approved strategies.
- Manage compromise agreements.
- Monitor expected and actual recovery.
- Track legal actions and foreclosure activities.
- Monitor collection personnel performance.
- Provide management with timely and reliable reports.

## 2.2 What RLMS Is NOT

RLMS is NOT a core banking system.

It must NOT:

- Process borrower payments.
- Receive or hold borrower funds.
- Post accounting transactions.
- Modify official CBS loan balances.
- Independently reverse payment transactions.
- Replace the bank's accounting system.
- Replace the core banking system's official loan records.

The bank's Core Banking System (CBS) remains the authoritative source for financial transactions and official loan balances.

RLMS consumes and analyzes banking information for collection and recovery management.

## 2.3 Source of Truth

Establish the following hierarchy:

| Information | Authoritative source |
|---|---|
| Borrower payments | CBS |
| Loan balances | CBS |
| Principal outstanding | CBS |
| Accrued interest | CBS |
| Payment reversals | CBS |
| Official loan account status | CBS |
| Collection activities | RLMS |
| Remedial strategies | RLMS |
| Strategy assessments | RLMS |
| Collection recommendations | RLMS |
| Compromise agreement monitoring | RLMS |
| Recovery monitoring | RLMS |
| Management reports | RLMS, based on validated imported data |

Never allow an RLMS operation to silently override authoritative CBS information.

---

# PART 3. TARGET ARCHITECTURE

## 3.1 Architectural Direction

Adopt a modular Django architecture with clear separation between:

1. Data integration.
2. Data validation.
3. Data reconciliation.
4. Core loan monitoring.
5. Collection management.
6. Remedial strategy management.
7. Approval workflows.
8. Compromise agreement monitoring.
9. Litigation and escalation.
10. Reporting and analytics.
11. Security and audit management.

Avoid unnecessary microservices.

Initially retain a modular monolithic architecture using Django.

Do not introduce distributed infrastructure unless there is a demonstrated business or technical requirement.

## 3.2 Target Data Flow

Implement the following conceptual architecture:

EXTERNAL BANKING DATA SOURCES
    |
    +-- CSV / Excel imports
    |
    +-- Future CBS connectors
    |
    v
INTEGRATION MANAGEMENT
    |
    v
DATA MAPPING
    |
    v
DATA VALIDATION
    |
    v
RECONCILIATION AND EXCEPTION HANDLING
    |
    v
STANDARDIZED RLMS DATA MODEL
    |
    +-- Loan Monitoring
    +-- Delinquency Monitoring
    +-- Collection Management
    +-- Remedial Strategies
    +-- Compromise Agreements
    +-- Litigation and Escalation
    +-- Alerts
    |
    v
REPORTING AND ANALYTICS
    |
    v
MANAGEMENT DASHBOARD

All integration methods must feed the same standardized internal data structures.

---

# PART 4. CORE BANKING SYSTEM AGNOSTIC INTEGRATION

## 4.1 Standard Edition: File-Based Integration

The standard RLMS deployment must support importing banking data through CSV and Excel files.

Provide standardized templates and configurable field mapping.

Initially support these datasets:

1. Borrower Master.
2. Loan Account Master.
3. Loan Exposure.
4. Delinquency Information.
5. Payment Transactions.
6. Collateral Information.
7. Guarantor Information.
8. Other datasets only where justified by existing business functionality.

Do not assume every CBS uses the same column names or data structures.

## 4.2 Import Workflow

Every import must follow this workflow:

1. Upload file.
2. Identify dataset type.
3. Validate file structure.
4. Map external columns to standardized RLMS fields.
5. Validate required fields and data types.
6. Validate business rules.
7. Detect duplicate records.
8. Detect invalid or unmatched account references.
9. Present import preview.
10. Present validation errors and warnings.
11. Require authorized user confirmation.
12. Commit valid records transactionally.
13. Record import history.
14. Generate an import summary.

Failed imports must not partially corrupt existing data.

Where partial acceptance is appropriate, it must be explicitly controlled and clearly reported.

## 4.3 Integration Audit Trail

Every import must record:

- Import batch ID.
- Source file name.
- Dataset type.
- Uploading user.
- Upload timestamp.
- Source institution or CBS identifier.
- Reporting/as-of date.
- Number of records received.
- Number of valid records.
- Number of rejected records.
- Number of inserted records.
- Number of updated records.
- Number of unchanged records.
- Validation errors.
- Import status.

Preserve sufficient information to reproduce and investigate an import.

## 4.4 Future Professional Edition: Direct CBS Integration

Design the architecture so that future integrations can support:

- Read-only database connections.
- REST APIs.
- Secure scheduled file transfers.
- SFTP.
- Other authorized data exchange mechanisms.

Direct CBS integration is a future capability, not a prerequisite for the current refactoring.

Do not hard-code iAccs-specific assumptions into the core business logic.

Create a connector abstraction so different CBS providers can be supported independently.

All connectors must produce the same standardized RLMS data structures.

Direct database integration must use read-only credentials and bank-approved access arrangements.

---

# PART 5. PAYMENT AND COLLECTION MONITORING

## 5.1 Fundamental Rule

The CBS records the money.

RLMS monitors the collection and recovery of the money.

## 5.2 Payment Import

Payment transactions must originate from imported CBS data.

Each payment record should contain, where available:

- External transaction reference.
- Loan account identifier.
- Borrower identifier.
- Transaction date.
- Posting date.
- Payment amount.
- Transaction type.
- Transaction status.
- Reversal reference.
- Import batch identifier.
- Import timestamp.

Use the external transaction reference and source-system identity to prevent duplicate payment imports.

Do not rely solely on transaction date and amount to identify duplicates.

## 5.3 Payment Reconciliation

Implement payment reconciliation against:

- Loan accounts.
- Outstanding exposures.
- Compromise agreement installments.
- Scheduled collection obligations.

Handle:

- Full payments.
- Partial payments.
- Multiple payments for one installment.
- Excess payments.
- Unmatched payments.
- Reversed payments.
- Late payments.
- Payments imported after the original transaction date.

Do not automatically allocate an unmatched payment to an installment without a documented allocation rule.

## 5.4 Compromise Agreement Installments

Separate:

A. Scheduled installment amount.

B. Actual payment imported from CBS.

C. Amount applied to the installment.

D. Remaining installment balance.

Suggested statuses:

- UPCOMING
- DUE
- PARTIALLY_PAID
- PAID
- OVERDUE
- REVERSED
- CANCELLED, where applicable

Calculate installment status using verified imported payment information and the installment schedule.

Remove the manual Mark as Paid functionality.

Remove direct user editing of amount_paid, payment_date, and payment status.

Any correction must originate from corrected source data or a controlled reconciliation adjustment with an audit trail.

RLMS must never create a fictitious payment record.

---

# PART 6. DATA MODEL AND HISTORICAL INTEGRITY

Review the existing models before introducing new structures.

Retain reusable models where appropriate.

Strengthen the following areas:

## 6.1 Referential Integrity

Prevent accidental deletion of borrowers, loan accounts, and historical remedial records.

Use appropriate PROTECT or archival strategies for records that must remain historically available.

## 6.2 Historical Snapshots

Ensure historical exposure and delinquency imports cannot overwrite current loan account status using backdated information.

Current status must be derived from the latest valid and accepted data.

Distinguish:

- Historical snapshots.
- Daily snapshots.
- Month-end snapshots.
- Corrected snapshots.

Do not permit uniqueness rules to unintentionally prevent valid snapshot types on the same date.

## 6.3 Data Validation

Introduce appropriate database constraints and application validation for:

- Nonnegative balances.
- Valid days past due.
- Valid dates.
- Valid payment amounts.
- Valid installment schedules.
- Valid classification values.
- Valid approval states.
- Consistent account and borrower relationships.

## 6.4 Transaction Safety

Use database transactions for important multi-step operations.

Use appropriate locking and concurrency controls for:

- Import commits.
- Payment reconciliation.
- Strategy activation.
- Approval decisions.
- Compromise agreement schedule generation.
- Litigation status transitions.
- Escalation transitions.

---

# PART 7. SECURITY AND ACCESS CONTROL

Security remediation is a priority.

## 7.1 Authentication

All banking information and operational functions must require authentication.

No public route should expose borrower, loan, collection, compromise, or management information.

Remove production access to debugging endpoints.

## 7.2 Role-Based Access Control

Retain and improve the existing role concept.

The initial role framework should support:

- SYSTEM ADMINISTRATOR
- ACCOUNT OFFICER
- MANAGER
- BOARD MEMBER

Do not assume that these roles alone are sufficient.

Implement account-level and organizational-unit authorization.

## 7.3 Proposed Responsibilities

SYSTEM ADMINISTRATOR:
- User administration.
- Technical configuration.
- System maintenance.
- Integration configuration.

ACCOUNT OFFICER:
- View authorized accounts.
- Record collection activities.
- Prepare borrower assessments.
- Recommend remedial strategies.
- Monitor assigned accounts.

MANAGER:
- Review recommendations.
- Approve authorized strategies.
- Review collection performance.
- Supervise remedial operations.
- Approve controlled adjustments where authorized.

BOARD MEMBER:
- Read-only management and oversight access.
- View approved reports and dashboards.
- No routine operational modification rights.

Final permissions must be configurable according to the bank's approved authority matrix.

## 7.4 Maker-Checker

Implement segregation of duties for material actions.

At minimum:

- Strategy approvals.
- Compromise agreement approvals.
- Material changes to collection plans.
- Controlled reconciliation adjustments.
- Reversals or corrections.
- Other actions designated by bank policy.

Users must not approve their own transactions or recommendations where maker-checker applies.

## 7.5 Application Security

Review and correct:

- CSRF protection.
- Authentication enforcement.
- Authorization enforcement.
- Session security.
- Password handling.
- Input validation.
- Output encoding.
- Sensitive information exposure.
- Debug configuration.
- Production security settings.
- API access controls.

Never rely on hidden buttons or frontend restrictions as security controls.

Authorization must be enforced server-side.

---

# PART 8. REMEDIAL STRATEGY MANAGEMENT

Retain and improve the existing remedial strategy framework.

Support strategies such as:

- Restructuring.
- Rescheduling.
- Collection intensification.
- Compromise settlement.
- Legal action.
- Foreclosure.
- Other approved remedial measures.

Maintain a documented workflow:

RECOMMENDATION
    |
ASSESSMENT
    |
MANAGER REVIEW
    |
APPROVAL OR REJECTION
    |
IMPLEMENTATION
    |
MONITORING
    |
EVALUATION
    |
CLOSURE OR ESCALATION

A strategy must not be activated merely because an officer created or edited a record.

Use consistent validation and approval services.

Ensure only eligible secured loans can receive foreclosure recommendations.

Preserve the history of previous strategies and assessments.

---

# PART 9. ECL AND CLASSIFICATION

Review the existing simplified ECL calculation.

Do not automatically treat DPD-based percentage calculations as compliant PFRS 9 expected credit losses.

Separate:

- Internal remedial-risk indicators.
- Regulatory loan classification.
- Accounting impairment calculations.

The existing simplified calculation may be retained as an internal monitoring indicator if properly labelled.

Any future PFRS 9 calculation must be separately designed, validated, documented, and approved.

Do not silently replace existing accounting assumptions.

---

# PART 10. REPORTING AND MANAGEMENT ANALYTICS

Review and correct all existing dashboard and report calculations.

Provide consistent definitions for:

- Total loan portfolio.
- Past-due portfolio.
- Past-due ratio.
- NPL portfolio.
- NPL ratio.
- Delinquency aging.
- Collection efficiency.
- Recovery rate.
- Compromise agreement performance.
- Remedial strategy effectiveness.
- Loan officer collection performance.
- Provision coverage.
- Write-offs and recoveries.

Use monetary amounts where the indicator is intended to measure monetary exposure.

Avoid mixing account counts and monetary amounts.

Use the latest valid data for current portfolio reports.

Historical reports must use the relevant historical reporting date.

Document each KPI formula.

Do not assume that a report is correct simply because it produces a result.

---

# PART 11. MULTI-BANK PRODUCT ARCHITECTURE

RLMS should eventually support deployment to multiple banks.

However, the initial commercial architecture should use:

**Separate bank deployments with a common codebase.**

Each bank should have its own:

- Database.
- Users.
- Borrowers.
- Loan accounts.
- Branches.
- Import mappings.
- CBS integration configuration.
- Operational settings.
- Reports.
- Audit records.

Do not implement shared multi-tenant hosting at this stage unless required by a demonstrated business need.

Avoid hard-coded bank names, branch names, classifications, or operational assumptions.

Use configuration where institution-specific variation is expected.

The system must not permit data leakage between institutions.

---

# PART 12. TECHNICAL IMPLEMENTATION

## 12.1 Preserve Existing Technology

Retain Django and Python unless the codebase inspection establishes a compelling technical reason to change them.

Retain the existing modular monolithic architecture.

Use PostgreSQL for production.

SQLite may remain available for local development and automated testing where appropriate.

Do not introduce microservices, message brokers, or complex infrastructure without a clear requirement.

## 12.2 Service Layer

Centralize important business operations in dedicated services.

Examples:

- ImportService.
- DataValidationService.
- ReconciliationService.
- PaymentMatchingService.
- DelinquencyService.
- StrategyService.
- ApprovalService.
- CompromiseAgreementService.
- EscalationService.
- ReportingService.

Views should primarily:

1. Receive requests.
2. Authenticate and authorize users.
3. Validate request data.
4. Invoke the relevant service.
5. Return responses.

Do not duplicate business logic across views.

## 12.3 Background Processing

Initially use reliable scheduled or management-command-based processing where appropriate.

Introduce background workers only when demonstrated by processing volume, scheduling requirements, or operational needs.

## 12.4 Configuration

Separate development, testing, and production settings.

Never store secrets or credentials in source code.

Production must fail safely when required configuration is missing.

Remove development-only tools and debug endpoints from production.

Use Philippine business timezone (Asia/Manila) for banking dates and reporting cut-offs.

---

# PART 13. IMPLEMENTATION PRIORITIES

Execute refactoring in controlled stages.

## PHASE 0 – CODEBASE DISCOVERY AND BASELINE

Before making changes:

1. Inspect the complete project structure.
2. Identify all Django applications.
3. Map models and relationships.
4. Map views, URLs, forms, services, and templates.
5. Review migrations.
6. Review dependencies.
7. Review existing tests.
8. Identify unused or duplicate code.
9. Identify all existing functionality.
10. Identify critical security and data integrity issues.

Deliverables:

- Architecture inventory.
- Existing functionality inventory.
- Dependency map.
- Security findings.
- Data model assessment.
- Refactoring roadmap.

Do not delete or replace existing functionality during discovery.

## PHASE 1 – CRITICAL SECURITY AND FINANCIAL INTEGRITY

Priority items:

1. Secure all banking-data routes.
2. Disable unsafe installment payment endpoint.
3. Remove manual payment posting.
4. Remove unauthorized financial field editing.
5. Correct role and object-level authorization.
6. Secure alert endpoints.
7. Remove production debug routes and tools.
8. Correct production security configuration.
9. Correct exposed credentials.
10. Establish audit logging.

Do not proceed to production deployment without passing security tests.

## PHASE 2 – DATA INTEGRITY AND INTEGRATION REFACTORING

Implement:

1. Standardized import data structures.
2. Configurable field mapping.
3. Import validation.
4. Import preview.
5. Import history.
6. Duplicate detection.
7. Reconciliation.
8. Payment transaction imports.
9. Historical snapshot protection.
10. Exception management.

## PHASE 3 – BUSINESS LOGIC REFACTORING

Improve:

1. Delinquency classification.
2. Remedial strategy workflows.
3. Approval services.
4. Compromise agreement management.
5. Payment matching.
6. Escalation management.
7. Litigation workflows.
8. Alert management.

## PHASE 4 – REPORTING AND ANALYTICS

Correct and standardize all KPI calculations.

Ensure reports use consistent data sources, dates, and formulas.

## PHASE 5 – PRODUCT READINESS

Prepare the architecture for:

- Separate bank deployments.
- Bank-specific configurations.
- Configurable import mappings.
- Future CBS connectors.
- Deployment automation.
- Documentation.
- Licensing and edition management, when commercially required.

---

# PART 14. TESTING AND ACCEPTANCE CRITERIA

Do not consider a feature complete merely because the code runs.

Every material change must have appropriate tests.

## Security Tests

- Anonymous users cannot access banking data.
- Account Officers cannot access unauthorized accounts.
- Board Members cannot perform operational modifications.
- Users cannot approve their own recommendations where prohibited.
- Direct URL access cannot bypass permissions.
- CSRF protection remains active.
- Payment data cannot be manually fabricated through RLMS forms or APIs.

## Integration Tests

- Valid CSV files import successfully.
- Valid Excel files import successfully.
- Invalid files are rejected with clear errors.
- Duplicate imports do not duplicate transactions.
- Historical imports do not overwrite current status incorrectly.
- Import failures do not corrupt existing data.
- Unmatched payments are identified.
- Reversed transactions are handled correctly.

## Financial Integrity Tests

- RLMS cannot create CBS payment transactions.
- RLMS cannot modify official CBS balances.
- Installment balances reflect verified imported payments.
- Partial payments are calculated correctly.
- Duplicate payments are not counted twice.
- Payment reversals update monitoring records.
- Historical records remain auditable.

## Business Workflow Tests

- Strategy recommendations follow approval rules.
- Compromise agreements require proper approval.
- Installment schedules generate correctly.
- Unauthorized status transitions are rejected.
- Litigation and escalation transitions are controlled.

## Reporting Tests

- KPI formulas are verified.
- Past-due and NPL amounts are correct.
- Historical reports use correct as-of dates.
- Loan officer performance reports do not double-count snapshots.

---

# PART 15. RULES FOR OPENSPEC EXECUTION

Follow these instructions throughout the project.

1. Do not assume the existing code is correct.
2. Do not assume every existing feature must be retained unchanged.
3. Do not rewrite the entire application.
4. Do not introduce unnecessary frameworks or infrastructure.
5. Do not remove working features without documenting the reason.
6. Do not make destructive database changes without migration and rollback planning.
7. Do not change the meaning of existing banking data silently.
8. Do not introduce payment-processing functionality.
9. Do not hard-code iAccs-specific integration assumptions.
10. Do not implement speculative functionality outside the approved scope.
11. Maintain backward compatibility where reasonably possible.
12. Document unavoidable breaking changes.
13. Use small, reviewable implementation changes.
14. Add automated tests for corrected behavior.
15. Update technical documentation.
16. Keep the application runnable after each implementation stage.
17. Preserve existing data and migration history.
18. Require explicit approval before destructive migrations or data transformations.

## OpenSpec Workflow

First, inspect the repository and prepare the discovery deliverables.

Then propose the OpenSpec changes grouped by implementation phase.

For each change, provide:

- Problem statement.
- Business justification.
- Scope.
- Affected applications and files.
- Proposed technical solution.
- Data migration implications.
- Security implications.
- Testing requirements.
- Acceptance criteria.
- Dependencies.
- Risks and rollback considerations.

Do not implement the entire refactoring in one operation.

Implement one approved change at a time.

Before starting a new phase, report completed work, outstanding defects, test results, and migration status.

---

# PART 16. EXPECTED FINAL OUTCOME

The refactored RLMS must become:

1. A reliable loan collection and recovery management system.
2. Independent of any particular core banking vendor.
3. Capable of importing standardized CSV and Excel files.
4. Architecturally prepared for future direct CBS integrations.
5. Secure and role-controlled.
6. Auditable and financially reliable.
7. Capable of monitoring compromise agreements using verified CBS payment data.
8. Suitable for deployment to individual banks using a common codebase.
9. Maintainable and extensible.
10. Commercially viable as a banking management software product.

**FINAL DIRECTIVE: Refactor the existing RLMS into a modular, secure, core-banking-agnostic collection and recovery management platform. Preserve valuable existing functionality. Correct architectural and operational weaknesses. Do not undertake a full rewrite unless the discovery phase produces compelling technical evidence that the existing foundation cannot reasonably support the target architecture.**
