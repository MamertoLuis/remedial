# Security Findings Register

`last_revalidated`: 2026-12-03
Snapshot: `ada4a046d3f06047b6b37935977ee0c1ea4fabe6` (source identical to `0c324a17d70784ccf31af1a546fd604751d5d76b`)

Covers `docs/instructions.md` Phase 0 item 10. Scoped to security, financial integrity, and data integrity. See `README.md` for areas not inspected.

## Severity legend

| Level | Definition |
|---|---|
| `CRITICAL` | Exploitable without authentication, or lets the system record a financial fact that did not happen |
| `HIGH` | Broken access control, destroyed audit/history, or incorrect financial reporting with a bounded trigger |
| `MEDIUM` | Correctness or integrity defect requiring an authenticated actor or a specific sequence |
| `LOW` | Hygiene, dead code, or missing tooling with no direct data impact |

## Register

| ID | Sev | Finding | Instruction | Fix change |
|---|---|---|---|---|
| SEC-01 | CRITICAL | All six management report views are unauthenticated | 7.1, 7.5 | CLOSED |
| SEC-02 | CRITICAL | Account list, portfolio summary, collection list, and compromise list/detail are unauthenticated | 7.1, 7.5 | CLOSED |
| SEC-03 | CRITICAL | Live Gmail app password committed in source; removed in `ef8f1ad`, app password revoked by owner on 2026-12-02, value left in history as inert | 12.4, 13 Phase 1.9 | CLOSED |
| SEC-04 | CRITICAL | `mark_installment_paid` fabricates payments and bypasses auth/CSRF on `HX-Request` | 5.4, 7.5 | CLOSED |
| SEC-05 | HIGH | Debug toolbar and `__debug__/`/`debug-meta/` routes active in production | 7.1, 12.4, 13 Phase 1.7 | CLOSED |
| SEC-06 | HIGH | `CASCADE` on 20 relations destroys recovery history on parent delete | 6.1 | CLOSED |
| SEC-07 | HIGH | Snapshot uniqueness ignores `snapshot_type`, blocking valid same-date snapshots | 6.2 | `data-integrity-constraints-and-snapshots` |
| SEC-08 | HIGH | Authorization is role-only; no object-level or org-unit scoping exists | 7.2, 7.5 | `object-level-authorization-and-maker-checker` |
| SEC-09 | HIGH | No database or field constraints for balances, dates, or DPD | 6.3, 13 Phase 2 | `data-integrity-constraints-and-snapshots` |
| SEC-10 | HIGH | No `PaymentTransaction` or `ImportBatch` entity; import audit is in-memory only | 4.3, 5.2, 5.3 | `payment-transaction-foundation` |
| SEC-11 | HIGH | `TIME_ZONE = "UTC"` instead of `Asia/Manila` shifts banking dates and cut-offs | 12.4 | CLOSED |
| SEC-12 | MEDIUM | `created_by`/`updated_by` are `SET_NULL`, so deleting a user erases authorship | 6.1, 14 | `object-level-authorization-and-maker-checker` |
| SEC-13 | MEDIUM | Maker-checker exists only for strategy actions; no generic approval, no self-approval guard | 7.4 | `object-level-authorization-and-maker-checker` |
| SEC-14 | MEDIUM | `generate_ecl_provision` is `@csrf_exempt` and unauthenticated | 7.5, 13 Phase 1.2 | CLOSED |
| SEC-15 | MEDIUM | Installment `amount_paid`, `payment_date`, and `status` are user-editable form fields | 5.4, 13 Phase 1.4 | CLOSED |
| SEC-16 | CRITICAL | Self-service signup is open and grants the `ACCOUNT_OFFICER` role by default | 7.1, 7.2, 7.3 | CLOSED |
| SEC-17 | LOW | Three alert API paths are registered twice, making bulk actions unreachable | 7.5 | CLOSED |
| SEC-18 | LOW | `Alert.EntityType.REMEDIAl_STRATEGY` has a lowercase `l` | 12.x | CLOSED |
| SEC-19 | LOW | `celery`, `djangorestframework`, and `django-extensions` are declared but never imported | 12.3 | CLOSED |
| SEC-20 | LOW | `make audit` has no lint or format gate | 14 | CLOSED |
| SEC-21 | HIGH | CSV exposure import hard-requires a live iAccs connection to compute DPD | 4.1, 4.4 | `payment-transaction-foundation` |
| SEC-22 | LOW | `account_master/services.py` is a 286-line duplicate permanently shadowed by `services/` | 12.2 | `business-logic-service-extraction` |
| SEC-23 | LOW | `AGENTS.md` mandates a `.specs/` SDD framework, `.agents/skills/`, and `make sync` that do not exist here | 15 | CLOSED |
| SEC-24 | LOW | Dev-only management commands and sample CSVs ship in application code | 12.4 | CLOSED |
| SEC-25 | LOW | Portfolio KPIs implemented twice with different logic (dashboard service vs reports) | 10 | `reporting-kpi-standardization` |

---

## SEC-01 — All management report views are unauthenticated

**Severity:** CRITICAL · **Instruction:** 7.1 ("No public route should expose ... management information"), 7.5 · **Fix:** `phase-1a-security-access`

**Evidence:** `reporting/views.py:14` (`loan_portfolio_breakdown`), `:75` (`past_due_aging_summary`), `:157` (`npl_portfolio_analysis`), `:231` (`top_20_npl_accounts`), `:295` (`loan_officer_performance_summary`), `:419` (`reports_index`). `grep -c login_required reporting/views.py` returns `0`. Routes are mounted publicly at `remedial/urls.py:11` → `/reports/...` (`reporting/urls.py:6`-`:41`).

**Impact:** An anonymous visitor can read total portfolio balances, the NPL portfolio, the top-20 largest bad loans, and per-officer collection performance. `top_20_npl_accounts` names the worst borrowers. No credential is required.

**Verification of fix:** anonymous `GET` to each of the six routes returns `302` to the login page; an authenticated non-owner receives data only for authorized accounts.

**Status: CLOSED (2026-12-02, `phase-1a-security-access`).** `LoginRequiredMiddleware` is installed in `remedial/settings/base.py`, so authentication is required by default. `account_master/tests/tests_security_access.py::AnonymousAccessTests` asserts that all six report routes redirect an anonymous client to `/accounts/login/` and render no data; the suite failed on all six before the middleware was added.
---

## SEC-02 — Core domain list views are unauthenticated

**Severity:** CRITICAL · **Instruction:** 7.1, 7.5 · **Fix:** `phase-1a-security-access`

**Evidence:**

| View | Citation | Route |
|---|---|---|
| `account_list` | `account_master/views/account.py:31` (no decorator) | `/accounts/` |
| `portfolio_summary` | `account_master/views/dashboard.py:41` (no decorator) | `/portfolio/` |
| `collection_activity_list` | `account_master/views/collection_activity.py:12` (no decorator) | `/account/<id>/collection/` |
| `CompromiseAgreementListView` | `compromise_agreement/views.py:17` (no `LoginRequiredMixin`) | `/compromise/` |
| `CompromiseAgreementDetailView` | `compromise_agreement/views.py:26` (no `LoginRequiredMixin`) | `/compromise/<pk>/` |

Contrast: `create_account` is admin-gated (`account.py:133`), so the write side is protected while the read side is open.

**Impact:** Borrower names, loan identifiers, outstanding balances, collection notes, and compromise terms are readable anonymously. `account_list` annotates live exposure, so it is a portfolio dump.

**Verification of fix:** anonymous `GET` on each route redirects to login; no template renders for an anonymous session.

**Status: CLOSED (2026-12-02, `phase-1a-security-access`).** The account list, portfolio summary, collection activity list, and compromise list/detail now redirect anonymous clients to sign-in. `AnonymousAccessTests` covers each route; `test_collection_activity_list_requires_login` and the two `compromise_agreement` `_no_auth` tests assert the redirect.
---

## SEC-03 — Committed live credential

**Severity:** CRITICAL · **Instruction:** 12.4 ("Never store secrets or credentials in source code") · **Fix:** closed out-of-band (`ef8f1ad`, revoked 2026-12-02)

**Evidence:** `remedial/settings/development.py:20` → `# EMAIL_HOST_PASSWORD = 'sckglyikfghbulqe'`, present in `HEAD` at snapshot time (verified with `git grep -n "sckglyikfghbulqe" HEAD`). The accompanying user is a personal Gmail address at `:19`. Introduced in commit `d758ff1`.

**Impact:** The credential is a Google app password. It is committed, so it is in history and in every clone. Commenting the line out does not remediate it. The account owner must revoke the app password regardless of what this repository does next.

**Status: CLOSED (owner-attested, 2026-12-02).** The commented block was removed from the working tree in `ef8f1ad` (`fix(security): remove leaked email app password from settings`), replaced with guidance to source credentials from the environment. `grep -rn "sckglyikfghbulqe" --include=*.py .` returns nothing. The account owner confirmed the app password was revoked in the Google Account security settings. The string remains readable in history (introduced in `d758ff1`) and was deliberately not purged: a revoked app password cannot authenticate, and rewriting history would change every subsequent SHA and invalidate all clones. Any future scan that flags the string in history should treat this entry as the disposition record.

**Closure is owner-attested, not independently verified.** No repository action can prove revocation; this register records the owner's confirmation so later reviews do not re-open the finding.

---

## SEC-04 — Payment fabrication endpoint with header-based auth bypass

**Severity:** CRITICAL · **Instruction:** 5.4 ("Remove the manual Mark as Paid functionality", "RLMS must never create a fictitious payment record"), 7.5 · **Fix:** `phase-1a-security-access`

**Evidence:** `compromise_agreement/views.py:205`-`:247`. The decorator `test_exempt_hx` (`:187`-`:202`) wraps the view in `csrf_exempt` and returns early whenever `request.headers.get("HX-Request")` is truthy, skipping `login_required` entirely (`:193`-`:195`). The view then writes `installment.amount_paid = installment.amount_due`, `installment.payment_date = timezone.now().date()`, `installment.status = "PAID"` (`:229`-`:232`). Route: `compromise_agreement/urls.py:42`-`:46`.

**Impact:** `curl -X POST -H "HX-Request: true" /compromise/installments/<pk>/paid/` marks an installment paid without a session, without a CSRF token, and without any CBS payment existing. The comment at `:187` calls this a testing convenience; it is shipped behavior.

**Verification of fix:** route removed; `grep -rn "test_exempt_hx" .` returns nothing; a POST with a forged `HX-Request` header returns `404`, and status is derived only from imported payments.

**Status: CLOSED (2026-12-02, `phase-1a-security-access`).** The `mark_installment_paid` view, the `test_exempt_hx` decorator, and the route are deleted; the paid button, its confirm modal, and its HTMX wiring are gone from the templates. `ForgedRequestTests.test_former_paid_route_is_gone` posts to the former URL with `HX-Request: true` and asserts a 404 with the installment unchanged. `grep -rn "test_exempt_hx\|mark_installment_paid"` finds no source hits.
---

## SEC-05 — Debug surfaces enabled in production

**Severity:** HIGH · **Instruction:** 7.1, 7.5, 12.4, 13 Phase 1.7 · **Fix:** `phase-1b-operational-hardening`

**Evidence:**

- `remedial/urls.py:8` mounts `debug_toolbar.urls` at `/__debug__/` unconditionally.
- `account_master/urls.py:7` mounts `debug_meta`, which returns every request `META` key containing `IP`, `ADDR`, or `FORWARDED` (`account_master/views/debug.py:3`-`:5`) — unauthenticated and unguarded.
- `remedial/settings/base.py:51` installs `debug_toolbar`; `production.py` never overrides `INSTALLED_APPS`.
- `remedial/settings/production.py:76` explicitly appends `debug_toolbar.middleware.DebugToolbarMiddleware` to production middleware.
- No `INTERNAL_IPS` or `DEBUG_TOOLBAR_CONFIG` exists in any settings module, so only the toolbar's localhost default limits rendering.

**Impact:** `/debug-meta/` discloses proxy topology and client addressing to anyone. `/__debug__/` exposes SQL, settings, and request internals wherever the toolbar callback permits. The production middleware also adds per-request overhead.

**Verification of fix:** `remedial/urls.py` has no `__debug__` route; `account_master/urls.py` has no `debug-meta` route; `grep -rn "debug_toolbar" remedial/settings/production.py` returns nothing; production `INSTALLED_APPS` excludes it.

**Status: CLOSED (2026-12-03, `phase-1b-operational-hardening`).** `remedial/urls.py` mounts `__debug__` only while `settings.DEBUG` is true; the `debug-meta` route and `account_master/views/debug.py` are deleted; `production.py` derives `MIDDLEWARE` and `INSTALLED_APPS` from base and filters `debug_toolbar` out instead of re-declaring a copy. `tests_production_hardening` asserts neither debug path resolves with `DEBUG` off, that development still serves `/__debug__/render_panel/`, that the view module no longer imports, and that production middleware carries no debug entry but does carry the authentication and role gates.
---

## SEC-06 — `CASCADE` destroys the historical recovery plane

**Severity:** HIGH · **Instruction:** 6.1 ("Prevent accidental deletion of borrowers, loan accounts, and historical remedial records") · **Fix:** `phase-1b-operational-hardening`

**Evidence:** 20 `CASCADE` relations, enumerated in `data-model-assessment.md` section 2. The load-bearing ones: `LoanAccount.borrower` (`account_master/models.py:146`); `Exposure.account` (`:686`); `DelinquencyStatus.account` (`:765`); `RemedialStrategy.account` (`:85`); `LitigationEntry.account` (`:589`); `CollectionActivityLog.account` (`:652`); `EscalationState.account` (`:1368`); `Notice.account` (`:1426`); `CompromiseAgreement.strategy` (`compromise_agreement/models.py:31`); `CompromiseAgreement.account` (`compromise_agreement/models.py:34`). Deletion route: `account_master/views/borrower.py:95`.

**Impact:** One `delete_borrower` call removes the borrower's entire recovery history — every exposure snapshot, classification, strategy, approval, compromise, installment, notice, and litigation record. `CompromiseAgreement.strategy` means deleting a strategy deletes an approved financial arrangement.

**Verification of fix:** deleting a borrower with accounts is refused; a test asserts `ProtectedError` for every relation listed above.

**Status: CLOSED (2026-12-03, `phase-1b-operational-hardening`).** The 17 recovery-plane relations are `PROTECT` (`account_master/migrations/0013`, `compromise_agreement/migrations/0004`); the three retained `CASCADE` relations carry an inline comment and are asserted as an exact set. `tests_security_retention` asserts `ProtectedError` for a borrower with accounts, an account with exposures, and a strategy with a compromise, and that deletion still works without history. `Borrower.archived_at`/`LoanAccount.archived_at` with a default manager excluding archived rows make removal archival; `delete_borrower` keeps its route name and archives.
---

## SEC-07 — Snapshot uniqueness blocks valid same-date snapshots

**Severity:** HIGH · **Instruction:** 6.2 ("Do not permit uniqueness rules to unintentionally prevent valid snapshot types on the same date") · **Fix:** `data-integrity-constraints-and-snapshots`

**Evidence:** `account_master/models.py:726`-`:730` (`uniq_exposure_account_asof` on `["account", "as_of_date"]`) and `:788`-`:792` (`uniq_delinquency_account_asof` on the same fields), while both models carry `snapshot_type` with `EVENT`/`MONTH_END` (`:690`-`:692`, `:769`-`:771`).

**Impact:** A month-end snapshot cannot coexist with an event snapshot for the same account and date. Whichever writes second either fails or must overwrite, so `snapshot_type` cannot be used to distinguish snapshot kinds and historical accuracy is lost.

**Verification of fix:** migration widens both constraints to include `snapshot_type`; a test creates `EVENT` and `MONTH_END` rows for the same account/date and both persist.

---

## SEC-08 — Role-only authorization, no object or org-unit scoping

**Severity:** HIGH · **Instruction:** 7.2 ("Implement account-level and organizational-unit authorization"), 7.5 · **Fix:** `object-level-authorization-and-maker-checker`

**Evidence:** `account_master/decorators.py:10` (`system_admin_required`), `:37` (`officer_required`), `:68` (`manager_required`) check `request.user.role` and nothing else. No view filters a queryset by the signed-in user. `LoanAccount.account_officer_id` is a `CharField`, not a FK to `User` (`account_master/models.py:155`), so no join is even possible. No `OrganizationUnit`, `Branch`, or `Institution` model exists (`data-model-assessment.md` section 6).

**Impact:** Any authenticated `ACCOUNT_OFFICER` can read and act on every account in the bank. There is no notion of "my portfolio", so Part 7.3's "view authorized accounts" and "monitor assigned accounts" are unimplementable as specified, and Part 11's no-cross-institution-leakage requirement has no structural basis.

**Verification of fix:** an officer's list views and detail routes return only assigned accounts; direct URL access to an unassigned account returns `403`; a test asserts both.

---

## SEC-09 — No value constraints anywhere

**Severity:** HIGH · **Instruction:** 6.3 · **Fix:** `data-integrity-constraints-and-snapshots`

**Evidence:** `grep -rn "CheckConstraint\|MinValueValidator\|validators=" --include=models.py .` → no matches. Plain `DecimalField`s at `account_master/models.py:697`-`699`; `IntegerField(default=0)` DPD at `:700`, `:776`; date fields at `:147`-`:148`; `CompromiseInstallment.amount_due` at `compromise_agreement/models.py:130`.

**Impact:** Negative balances, negative DPD, inverted booking/maturity dates, and empty `classification` values are all storable. Only the CSV path validates (`account_master/services/csv_import.py:102`-`:140`); admin, shell, and direct service calls bypass it.

**Verification of fix:** migrations add check constraints; tests assert `IntegrityError` for negative balance, negative DPD, inverted dates, and an out-of-choices classification.

---

## SEC-10 — No payment or import-batch entity

**Severity:** HIGH · **Instruction:** 4.3 (integration audit trail), 5.2 (payment import), 5.3 (reconciliation) · **Fix:** `payment-transaction-foundation`

**Evidence:** `grep -n "payment" account_master/models.py` returns two comments and no model. `ImportSummary` is a dataclass held in memory (`account_master/services/csv_import.py:76`-`:89`); nothing persists batch id, uploading user, as-of date, rejected count, or row errors.

**Impact:** There is no place to store an imported CBS payment, so Part 5 cannot be implemented at all: no deduplication by external reference, no reversal handling, no partial-payment matching, no exception queue. Import history exists only in the operator's terminal.

**Verification of fix:** `PaymentTransaction` and `ImportBatch` tables exist with the Part 4.3 fields; a test imports the same file twice and asserts one payment row and one `ImportBatch` with `unchanged=all`.

---

## SEC-11 — Wrong timezone for banking dates

**Severity:** HIGH · **Instruction:** 12.4 ("Use Philippine business timezone (Asia/Manila) for banking dates and reporting cut-offs") · **Fix:** `phase-1b-operational-hardening`

**Evidence:** `remedial/settings/base.py:134` → `TIME_ZONE = "UTC"`; `USE_TZ = True` at `:138`. Every `timezone.now().date()` and report cut-off inherits UTC. Instance: `compromise_agreement/views.py:234`, and all `as_of_date` defaults computed in views/services.

**Impact:** Between 16:00 and 24:00 PHT, `date.today()` is the previous Philippine day. Payments, notices, and month-end cut-offs recorded in that window land on the wrong banking date — a silent, systematic off-by-one-day error in the data the reports then consume.

**Verification of fix:** `TIME_ZONE = "Asia/Manila"`; a test freezes time at 17:00 PHT and asserts the stored date equals the Philippine date.

**Status: CLOSED (2026-12-03, `phase-1b-operational-hardening`).** `TIME_ZONE = "Asia/Manila"`, and every business-date derivation uses `timezone.localdate()`: no `timezone.now().date()` or `date.today()` remains in application code. `tests_banking_date` freezes 17:00 PHT plus 07:00 PHT (23:00 UTC the previous day) and asserts the stored `stage_started_on` is the Philippine date in both cases.
---

## SEC-12 — Audit authorship is erased by user deletion

**Severity:** MEDIUM · **Instruction:** 6.1, Part 14 ("Historical records remain auditable") · **Fix:** `object-level-authorization-and-maker-checker`

**Evidence:** `account_master/models.py:14` and `:22` (`created_by`/`updated_by` `SET_NULL`), plus per-model `SET_NULL` at `:603`, `:611`, `:939`, `:948`, `:1273`, `:1432`, `:1441`; `compromise_agreement/models.py:63`, `:69`. `StrategyApproval.approver` is the lone `PROTECT` (`account_master/models.py:550`).

**Impact:** Deleting a user nulls authorship on every record they touched, so history becomes anonymous exactly when an insider leaves and accountability matters most. No generic `AuditEvent` exists to compensate.

**Verification of fix:** an append-only audit event records actor, action, entity, and timestamp for every write; deleting a user leaves prior events intact and attributable by id.

---

## SEC-13 — Maker-checker limited to strategy actions

**Severity:** MEDIUM · **Instruction:** 7.4 ("Implement segregation of duties for material actions ... Strategy approvals, compromise agreement approvals, controlled reconciliation adjustments ...") · **Fix:** `object-level-authorization-and-maker-checker`

**Evidence:** `StrategyApproval` (`account_master/models.py:534`-`:562`) and the action-execution guard `StrategyAction.can_execute` (`:447`) are the only approval mechanism. `CompromiseAgreement` has an `approval_level` and `approval_date` field (`compromise_agreement/models.py:44`-`:45`) but no approval record, no approver reference, and no request/decision state machine. No reconciliation adjustment path exists at all.

**Impact:** A compromise can be created already `ACTIVE` (`compromise_agreement/models.py:48`-`:50`) without anyone approving it. There is no structural barrier to the same user approving their own recommendation outside the strategy-action path, and no audit of who approved what.

**Verification of fix:** a generic approval request/decision model; compromise creation lands in `PENDING_APPROVAL`; approving one's own request returns `403`; a test asserts both.

---

## SEC-14 — Unauthenticated CSRF-exempt write endpoint

**Severity:** MEDIUM · **Instruction:** 7.5, 13 Phase 1.2 · **Fix:** `phase-1a-security-access`

**Evidence:** `account_master/views/account.py:250` → `@csrf_exempt` on `generate_ecl_provision`, with no `@login_required` and no role decorator. Route: `account_master/urls.py:131`. The handler creates an `ECLProvisionHistory` row via `update_ecl_provision` (`:277`-`:280`).

**Impact:** An anonymous request can trigger provision recalculation for any loan id, inserting or marking-current a financial record. Amplification and incorrect-provision risk, plus an unauthenticated write path.

**Verification of fix:** decorator removed; anonymous POST returns `302`; missing CSRF token returns `403`; provision rows are created only via a service call with an actor.

**Status: CLOSED (2026-12-02, `phase-1a-security-access`).** `generate_ecl_provision` carries `@login_required` and `@require_POST`; `@csrf_exempt` is removed. `ForgedRequestTests.test_ecl_provision_requires_csrf_token` asserts a token-less POST returns 403, and `test_ecl_provision_succeeds_with_session_and_token` asserts an authenticated POST carrying a token still returns `{"success": true}`.
---

## SEC-15 — Installment payment fields are user-editable

**Severity:** MEDIUM · **Instruction:** 5.4 ("Remove direct user editing of amount_paid, payment_date, and payment status") · **Fix:** `phase-1a-security-access`

**Evidence:** `CompromiseInstallment.amount_paid`, `payment_date`, `status` at `compromise_agreement/models.py:131`-`:139`; `CompromiseInstallmentForm` exposes them via `fields` at `compromise_agreement/forms.py:32`-`:42`; reachable through `CompromiseInstallmentCreateView`/`UpdateView` (`compromise_agreement/views.py:159`, `:176`) at routes `compromise_agreement/urls.py:31`, `:36`.

**Impact:** An authenticated user can type any `amount_paid` and any `payment_date`, bypassing `SEC-04`'s single-click path with a more flexible one. Installment state stops being a function of imported payments.

**Verification of fix:** those fields are read-only/derived; the update form exposes only non-financial attributes; a test asserts a POST attempting `amount_paid` leaves the value unchanged.

**Status: CLOSED (2026-12-02, `phase-1a-security-access`).** `CompromiseInstallmentForm.fields` lists only `compromise_agreement`, `installment_number`, `due_date`, and `amount_due`; the update page renders amount paid, payment date, and status read-only. `compromise_agreement/tests/tests_installment_integrity.py` asserts the form excludes the three fields and that a POST carrying them leaves the stored values untouched.
---

## SEC-16 — Open self-registration grants an operational role

**Severity:** CRITICAL · **Instruction:** 7.1, 7.2, 7.3 · **Fix:** `phase-1a-security-access`

**Evidence:** `remedial/urls.py:9` includes `allauth.urls`, which mounts `/accounts/signup/` by default. No `ACCOUNT_SIGNUP_*`, `ACCOUNT_ALLOW_*`, or email-verification setting exists in any settings module (`grep -rn "ACCOUNT_SIGNUP\|ACCOUNT_ALLOW\|ACCOUNT_EMAIL_VERIFICATION" remedial/settings/` → no matches), so allauth defaults apply. `User.role` defaults to `ACCOUNT_OFFICER` (`users/models.py:14`). No project `templates/account/` directory overrides the packaged templates.

**Impact:** Anyone who can reach the host can create an account and immediately holds the `ACCOUNT_OFFICER` role. Combined with `SEC-02` and `SEC-08`, that grants full read access to every borrower, loan, and compromise record in the bank. This is the highest-leverage single fix in the register.

**Verification of fix:** signup disabled or restricted to an administrator-invite flow; a test asserts `GET /accounts/signup/` returns `404`/redirect and that a created user cannot authenticate until assigned a role by an administrator.

**Status: CLOSED (2026-12-02, `phase-1a-security-access`).** `CustomAccountAdapter.is_open_for_signup` returns `False`, so `/accounts/signup/` renders `account/signup_closed.html` and creates no account; the login page no longer links to it. `User.role` has no default (`users/migrations/0004_alter_user_role.py`), so a new account holds no role until an administrator assigns one. `SignupClosedTests` and `ProvisioningTests` assert all of this.
---

## SEC-17 — Duplicate alert API routes

**Severity:** LOW · **Instruction:** 7.5 (authorization and API surface correctness) · **Fix:** `phase-1a-security-access`

**Evidence:** `account_master/urls.py:99` and `:116` both register `api/alerts/acknowledge/`; `:103` and `:121` register `api/alerts/resolve/`; `:104` and `:126` register `api/alerts/dismiss/`. Django resolves the first match, so the `bulk_alert_action` routes at `:116`-`:127` are unreachable and the `api_bulk_*` names never resolve.

**Impact:** Bulk acknowledge/resolve/dismiss silently does not work; the three named routes shadow each other, so a future fix to one path may not take effect.

**Verification of fix:** `grep -c "api/alerts/acknowledge/" account_master/urls.py` returns `1` for each of the three paths; `reverse("api_bulk_acknowledge")` resolves and posts successfully.

**Status: CLOSED (2026-12-02, `phase-1a-security-access`).** The three `bulk_alert_action` registrations moved to distinct paths under `api/alerts/bulk/`, so the single-alert routes are no longer shadowed and the bulk routes are reachable; the alert list posts bulk actions to the new path. `tests_alert_views.BulkAlertRouteTests` asserts each `api_bulk_*` name resolves to a distinct path and that a POST reaches the handler.
---

## SEC-18 — `Alert.EntityType` typo

**Severity:** LOW · **Instruction:** data-model hygiene (12.x) · **Fix:** `phase-1a-security-access`

**Evidence:** `account_master/models.py:895` → `REMEDIAl_STRATEGY = "REMEDIAl_STRATEGY"` (lowercase `l`). Stored values, if any, contain the typo.

**Impact:** Any comparison written against a corrected constant silently fails; a migration is needed to normalize existing rows.

**Verification of fix:** constant and any stored values normalized; a test asserts the choice value equals `REMEDIAL_STRATEGY`.

**Status: CLOSED (2026-12-02, `phase-1a-security-access`).** The choice value is `REMEDIAL_STRATEGY` (`account_master/models.py`), and `account_master/migrations/0012_normalize_alert_entity_type.py` rewrites stored rows from the old typo. `tests_models_basic.AlertEntityTypeTests` asserts the value, the read-back of a stored row, and the data migration itself.
---

## SEC-19 — Unused infrastructure dependencies

**Severity:** LOW · **Instruction:** 12.3 (introduce background workers only when demonstrated) · **Fix:** `phase-1b-operational-hardening`

**Evidence:** `pyproject.toml:16` (`celery`), `:37` (`djangorestframework`), `:32` (`django-extensions`); zero imports of any of them across `**/*.py`. The celery stack drags in `amqp`, `kombu`, and `billiard` (`pyproject.toml:11`-`:16`).

**Impact:** Unused broker client and API framework enlarge the attack surface and the dependency-audit burden for no delivered capability.

**Verification of fix:** dependencies removed; `uv sync` succeeds; `make audit` passes.

**Status: CLOSED (2026-12-03, `phase-1b-operational-hardening`).** `celery`, `djangorestframework`, and `django-extensions` are removed, together with the celery-only stack (`amqp`, `billiard`, `kombu`, `vine`, `click`/`click-*`, `prompt-toolkit`, `wcwidth`). `uv sync` succeeds, `uv tree` carries no broker stack, and `make audit` passes.
---

## SEC-20 — No lint or format gate in the delivery audit

**Severity:** LOW · **Instruction:** 14 ("Do not consider a feature complete merely because the code runs"), 15.13 · **Fix:** `phase-1b-operational-hardening`

**Evidence:** `Makefile:26`-`:34` defines `check`, `test`, and `audit` only. No `ruff`, `flake8`, `black`, or equivalent is configured or declared in `pyproject.toml`.

**Impact:** Unused imports, undefined names in unexecuted branches, and shadowed definitions reach the delivery gate unfiltered. The duplicate routes in `SEC-17` are the kind of defect a linter partially catches.

**Verification of fix:** a linter target is part of `make audit` and fails on a deliberately introduced undefined name.

**Status: CLOSED (2026-12-03, `phase-1b-operational-hardening`).** `ruff` with the `F` and `E9` rule sets is a dev dependency, `make lint` runs it, and `make audit` runs `check`, then `lint`, then the suite. A deliberately introduced undefined name fails the gate at the lint step. Adoption also fixed the defects it surfaced: a dead duplicated tail in `_arrangement_rescinded_after_closure` referencing an undefined `user`, three shadowed duplicate tests in `test_views_account.py`, and unused imports and bindings across the suite.
---

## SEC-21 — CSV exposure import requires a live iAccs database

**Severity:** HIGH · **Instruction:** 4.1 (standard edition must import CSV/Excel), 4.4 (do not hard-code iAccs assumptions), 11 · **Fix:** `payment-transaction-foundation`

**Evidence:** `account_master/services/csv_import.py:425`-`:428` raises `CommandError` whenever `conn is None`, with the message "Exposure imports require a live iAccs connection (MYSQL56_* env) to compute days past due". The connection is passed by `account_master/management/commands/import_exposures.py:16`, which imports `services.iaccs.connection` directly. The per-row call is at `csv_import.py:521` via the lazy import at `:444`. A secondary coupling refuses rows when an `IACCS`-sourced snapshot exists for the same account and date (`csv_import.py:505`-`:514`).

**Impact:** A bank with no iAccs install cannot import exposure data through CSV at all, even though CSV is specified as the standard-edition integration. The import path is also CBS-specific, contradicting Part 4.4's connector-agnostic requirement. The existing `csv-import` spec encodes the coupling ("as in the iaccs import"), so remediation requires a spec delta, not only code.

**Verification of fix:** `import_exposures_file` succeeds with no `conn` and no iAccs environment variables, deriving DPD from a documented file-supplied schedule or explicit DPD column per the revised spec; a test runs the importer with `IACCS_*` unset.

---

## SEC-22 — Dead duplicate module shadowed by a package

**Severity:** LOW · **Instruction:** 12.2 (no duplicated business logic) · **Fix:** `business-logic-service-extraction`

**Evidence:** `account_master/services.py` (286 lines) and `account_master/services/` both exist. `importlib.util.find_spec("account_master.services").origin` resolves to `account_master/services/__init__.py`, so the single-file module is unreachable. It defines `upsert_borrower` (:24), `upsert_loan_account` (:52), `upsert_exposure` (:81), `upsert_delinquency_status` (:140), `_derive_aging_bucket` (:176), `_derive_classification` (:198), `create_collection_activity` (:233), `create_remedial_strategy` (:253), `take_snapshot` (:268) — a near-copy of `services/main.py`.

**Impact:** A maintainer editing `services.py` sees no behavioral change and no test failure, because nothing imports it. Divergent fixes can be silently lost. It also doubles the surface a code reader must reconcile.

**Verification of fix:** file deleted; `make audit` passes; `grep -rn "account_master.services import" --include=*.py` shows no import resolving to the removed path.

---

## SEC-23 — Governance documents describe a framework the repo does not use

**Severity:** LOW · **Instruction:** 15 (rules for OpenSpec execution) · **Fix:** `phase-1b-operational-hardening`

**Evidence:** `AGENTS.md` mandates reading `.specs/project/STATE.md`, `MEMORY.md`, and `LEARNINGS.md`; editing specs under `.specs/features/[feature]/`; running `make sync`; and consulting `.agents/skills/`. None exist: `.specs/` is absent, `Makefile:26`-`:34` defines no `sync` target, skills live in `.pi/skills/`, and `.agents/` is git-ignored (`.gitignore:28`). The repository's actual workflow is OpenSpec (`openspec/`).

**Impact:** An agent following `AGENTS.md` writes governance artifacts in the wrong place or blocks on missing files. The document also contradicts itself: it declares the root `.specs/` the only allowed edit location while the project records specs in `openspec/`.

**Verification of fix:** `AGENTS.md` describes the OpenSpec workflow actually in use, or points to it explicitly; no instruction references a nonexistent path.

**Status: CLOSED (2026-12-03, `phase-1b-operational-hardening`).** `AGENTS.md` names `openspec/config.yaml`, `openspec/specs/`, and `openspec/changes/<change>/`; skills are at `.pi/skills/` with `.agents/` documented as a generated mirror; the nonexistent `make sync` target is gone; and no instruction references `.specs/`, `PROJECT-ONBOARDING.md`, `STATE.md`, `MEMORY.md`, or `LEARNINGS.md`.
---

## SEC-24 — Development-only tooling in the application package

**Severity:** LOW · **Instruction:** 12.4 (remove development-only tools from production) · **Fix:** `phase-1b-operational-hardening`

**Evidence:** `account_master/management/commands/` ships `load_dummy_data.py`, `load_dummy_collection_activities.py`, `load_dummy_delinquency.py`, `load_dummy_exposure.py`, `load_dummy_remedial_strategies.py`, `test_snapshot.py`, `find_duplicates.py`, `test_borrowers.csv`, and `sample_delinquency.csv`; `compromise_agreement/management/commands/load_dummy_compromise.py` is the same category.

**Impact:** Destructive or polluting commands are available in any deployment where the app runs, and `find_duplicates.py` reports on live data. `test_snapshot.py` writes snapshots through the real service path.

**Verification of fix:** demo commands gated behind an explicit environment flag or moved to a separate non-deployed package; `python manage.py help` on production settings does not list them.

**Status: CLOSED (2026-12-03, `phase-1b-operational-hardening`).** The five `load_dummy_*` commands, `test_snapshot`, `find_duplicates`, and the two sample CSVs moved to `account_master/management/dev/`; `load_dummy_compromise` moved to `compromise_agreement/management/dev/`. Django discovers only `management/commands/`, so `manage.py help` no longer lists them and they cannot be invoked by name; `seed_demo` calls the dev package explicitly and its tests pass.
---

## SEC-25 — Two implementations of the same portfolio KPIs

**Severity:** LOW · **Instruction:** 10 (consistent KPI definitions) · **Fix:** `reporting-kpi-standardization`

**Evidence:** `DashboardService.get_portfolio_kpis()` (`account_master/services/dashboard_service.py:32`) and `loan_portfolio_breakdown` (`reporting/views.py:14`) each compute total portfolio from the latest exposure, with different query shapes (`dashboard_service.py:19`-`:26` vs `reporting/views.py:26`-`:35`). No shared module defines the formulas.

**Impact:** The dashboard and the portfolio report can disagree for the same date, and neither states its formula. Part 10 requires one documented definition per KPI.

**Verification of fix:** a single KPI module is imported by both, and a test asserts the dashboard value equals the report value for a fixed fixture.

---

## Coverage gaps

These were not reviewed and are not implied clean: templates beyond role-control visibility, client-side JavaScript, migration contents beyond their existence, live iAccs access, individual test assertions, and production load behavior. See `README.md` section "Areas not inspected".

---

Snapshot: `ada4a046d3f06047b6b37935977ee0c1ea4fabe6` (application source identical to `0c324a17d70784ccf31af1a546fd604751d5d76b`).
