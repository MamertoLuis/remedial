# banking-date Specification

## Purpose

Fixes the business calendar. A payment, notice, or cut-off belongs to a Philippine banking day; deriving it from the server's UTC date silently records the wrong day for eight hours of every Philippine evening.

## Requirements

### Requirement: Banking dates use the Asia/Manila calendar

The system SHALL compute business dates — record dates, payment dates, notice dates, snapshot dates, and report as-of dates — from the Asia/Manila calendar, independently of the server's configured timezone.

#### Scenario: Late-evening Philippine transaction

- **WHEN** a record is created at 17:00 Philippine time while the server clock is in UTC
- **THEN** the stored business date SHALL be the current Philippine date, not the previous UTC date

#### Scenario: Month-end cut-off

- **WHEN** a month-end snapshot is taken at 23:00 Philippine time on the last day of the month
- **THEN** it SHALL be attributed to that month, not the following or preceding one

### Requirement: Report as-of dates follow the same calendar

A report's default as-of date SHALL be the latest available business date in the Asia/Manila calendar, and an explicit as-of date SHALL be interpreted in that calendar.

#### Scenario: Report default date

- **WHEN** a report is requested without an as-of date
- **THEN** it SHALL use the latest business date available under the Asia/Manila calendar