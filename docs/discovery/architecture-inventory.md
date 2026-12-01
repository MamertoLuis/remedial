# Architecture Inventory

Covers `docs/instructions.md` Phase 0 items 1, 2, 5, 6. Evidence cites the source snapshot recorded in `README.md`.

## 1. Runtime shape

| Aspect | Current state | Evidence |
|---|---|---|
| Framework | Django 6.0.2 on Python 3.12.12 | `pyproject.toml:9`, `pyproject.toml:27` |
| Architecture | Single modular monolith, no microservices, no message broker in use | `remedial/settings/base.py:38` |
| WSGI/ASGI | `remedial.wsgi` / `remedial.asgi` | `remedial/settings/base.py:95` |
| Production server | gunicorn declared as a dependency | `pyproject.toml:39` |
| Production database | `DATABASE_URL` via `django-environ`, Postgres expected | `remedial/settings/production.py:21` |
| Development database | SQLite at `remedial/db.sqlite3` | `remedial/settings/base.py:102`-`107` |
| Static files | WhiteNoise, `STATIC_ROOT = BASE_DIR / "staticfiles"` | `remedial/settings/base.py:148` |
| Container | Dockerfile + `compose.yaml` set `DJANGO_SETTINGS_MODULE=remedial.settings.production` | `Dockerfile:15`, `compose.yaml:27` |

`BASE_DIR` is the inner Django package directory, not the repository root; `PROJECT_ROOT` is defined separately and used only for `.env` discovery (`remedial/settings/base.py:5`, `:15`, `remedial/settings/production.py:8`). This is documented as a deliberate deferral in the source comments and is not a defect.

## 2. Settings modules

Three modules, selected by `DJANGO_SETTINGS_MODULE`.

| Module | Defines | Key values | Evidence |
|---|---|---|---|
| `base` | Everything not environment-specific | `DEBUG` env-driven, `ALLOWED_HOSTS` empty unless debug, `INSTALLED_APPS`, `MIDDLEWARE` | `remedial/settings/base.py:28`, `:33`, `:38`, `:59` |
| `development` | `DEBUG`, console email, adapter | `DEBUG = True` | `remedial/settings/development.py:4`, `:9`, `:22` |
| `production` | Fail-fast secrets, Postgres, TLS/HSTS, `MIDDLEWARE` re-declaration | `SECRET_KEY = env.str("SECRET_KEY")` with no fallback | `remedial/settings/production.py:15`, `:21`, `:26`-`:49`, `:66` |

Default selection is **development**, not production, in all three entry points:

- `manage.py:10` → `remedial.settings.development`
- `remedial/wsgi.py:14` → `remedial.settings.development`
- `remedial/asgi.py:14` → `remedial.settings.development`

Production is therefore opt-in via environment. Containers set it explicitly (`Dockerfile:15`, `compose.yaml:27`); a bare `gunicorn remedial.wsgi` outside the container would boot development settings with `DEBUG` at its env default of `False` but with the insecure secret-key fallback (`remedial/settings/base.py:22`).

### 2.1 `INSTALLED_APPS` is not re-declared in production

`base.py:38` installs `debug_toolbar` (`base.py:51`) and `production.py` never overrides `INSTALLED_APPS`. Production therefore loads the debug-toolbar app, and its re-declared `MIDDLEWARE` explicitly appends `debug_toolbar.middleware.DebugToolbarMiddleware` (`production.py:76`). No `INTERNAL_IPS` or `DEBUG_TOOLBAR_CONFIG` exists anywhere in the settings, so the toolbar's default localhost callback is the only gate. This is recorded as `SEC-05` in `security-findings.md`.

## 3. Applications

| App | Purpose | Models | Views | URLs | Templates | Evidence |
|---|---|---|---|---|---|---|
| `users` | Custom user + role field, profile view | 1 (`User`) | 1 function | none (mounted at `/profile/` from root) | 0 | `users/models.py:6`, `users/views.py:9`, `remedial/urls.py:12` |
| `account_master` | Core domain: borrowers, loans, exposure, delinquency, strategies, approvals, alerts, escalation, litigation, notices, CSV/iAccs import services | 22 | 11 modules | 42 routes | 70 | `account_master/models.py:31`-`1413`, `account_master/views/`, `account_master/urls.py` |
| `compromise_agreement` | Compromise agreements and installment schedules | 2 | 1 module (5 CBVs + 2 functions) | 8 routes | 11 | `compromise_agreement/models.py:10`, `:119`, `compromise_agreement/urls.py` |
| `reporting` | Management reports | 0 (empty `models.py`) | 6 functions | 6 routes | 8 | `reporting/models.py`, `reporting/views.py:14`-`:419` |

Total: 25 model classes (24 concrete plus the abstract `AuditableModel`), 56 app routes plus 4 root mounts, 89 templates.

`account_master` carries the entire business domain; `compromise_agreement` is the only domain split. `reporting` has no persistence and computes from `account_master` at request time (`reporting/views.py:1`-`:8`).

## 4. Middleware stack

Identical in both modules except ordering of `SecurityMiddleware`/`WhiteNoise` and the trailing debug-toolbar entry.

```
SecurityMiddleware
WhiteNoiseMiddleware
SessionMiddleware
CommonMiddleware
CsrfMiddleware
AuthenticationMiddleware
MessageMiddleware
XFrameOptionsMiddleware
AccountMiddleware            (allauth)
DebugToolbarMiddleware       <-- present in base.py:69 and production.py:76
```

Relevant absences, not defects in themselves:

- No `LoginRequiredMiddleware`; authentication is per-view, which is why the unauthenticated routes in `SEC-01`/`SEC-02` are possible.
- No custom authorization or object-scoping middleware; there is no row-level account filtering at any layer.
- No `SecurityMiddleware` sub-settings for `SECURE_REFERRER_POLICY`; the rest of the TLS set is configured in `production.py:29`-`:46`.

## 5. URL topology

Root mounts (`remedial/urls.py`):

| Path | Target | Evidence |
|---|---|---|
| `/admin/` | Django admin | `remedial/urls.py:6` |
| `/` | `account_master.urls` (42 routes) | `remedial/urls.py:7` |
| `/__debug__/` | `debug_toolbar.urls` — mounted unconditionally | `remedial/urls.py:8` |
| `/accounts/` | allauth (login, logout, signup, password) | `remedial/urls.py:9` |
| `/compromise/` | `compromise_agreement.urls` (8 routes) | `remedial/urls.py:10` |
| `/reports/` | `reporting.urls` (6 routes) | `remedial/urls.py:11` |
| `/profile/` | `users.views.profile` | `remedial/urls.py:12` |

Route families under `account_master.urls` (42 total):

| Family | Routes | Guard status |
|---|---|---|
| Dashboard / portfolio | 2 | `dashboard` login-required; `portfolio_summary` **unguarded** |
| Accounts | 6 | list **unguarded**; detail login-required; create/update/status admin-gated |
| Borrowers | 6 | list/detail login-required; create/update/delete admin-gated |
| Collection activity | 3 | list **unguarded**; create/update login-required |
| Exposure | 3 | list login-required; create/update admin-gated |
| Delinquency | 3 | all login-required |
| Strategy | 4 | all login-required, board-mutation guard inside handlers |
| Approvals | 1 | manager-gated |
| Alerts | 1 page + 8 API routes | all login-required |
| Search | 1 | `LoginRequiredMixin` |
| ECL provision | 1 | **`@csrf_exempt`, no auth** |
| Escalation | 2 | login-required |
| Litigation | 3 | officer/manager-gated |
| Debug meta | 1 | **no auth** |

Two routing defects are visible here: `__debug__/` and `debug-meta/` are mounted in every environment (`SEC-05`), and the alert API registers the same path three times — `api/alerts/acknowledge/` (`account_master/urls.py:99` and `:116`), `api/alerts/resolve/` (`:103` and `:121`), and `api/alerts/dismiss/` (`:104` and `:126`). Django resolves the first match, so the three `bulk_alert_action` routes at `:116`-`:127` are unreachable.

## 6. Service layer

`account_master/services/` is the only service layer. `compromise_agreement` and `reporting` have none.

| Module | Shape | Role |
|---|---|---|
| `main.py` | 9 functions | Upsert pipeline: `upsert_borrower`, `upsert_loan_account`, `upsert_exposure`, `upsert_delinquency_status`, plus `create_collection_activity`, `create_remedial_strategy`, `take_snapshot` |
| `csv_import.py` | 6 helpers + 3 importers + `ImportSummary` dataclass | Whole-file-validated CSV import for borrowers, accounts, exposures |
| `iaccs/connection.py` | 5 functions | Read-only MSSQL connection and query guard |
| `iaccs/loader.py` | 13 functions | Fetches masters, aggregates, schedules, repayments; builds and imports records |
| `iaccs/mapper.py` | 8 functions | Loan/borrower id rendering, schedule DPD, defaults builders |
| `iaccs/dpd.py` | 1 function | Per-loan days-past-due computation |
| `classification.py` | 3 functions | Aging bucket, classification, account status derivation from DPD |
| `ecl_service.py` | 3 functions | Simplified DPD-percentage provision |
| `provision_service.py` | 2 functions | Provision amount computation and entry creation |
| `strategy_service.py` | 12 functions | Strategy recommendation, action catalog, actions, approval gates |
| `escalation_service.py` | 11 functions + `EscalationError` | Ladder start/close/pause, notice issuance, terminal recommendation |
| `litigation_service.py` | 9 functions + `LitigationEntryError` | Raise/approve/reject with role checks |
| `alert_service.py` | 1 class | Alert evaluation and lifecycle |
| `activity_service.py` | 1 class | Collection activity recording |
| `dashboard_service.py` | 1 class | Portfolio KPIs |
| `demo_seed.py` | 9 functions | Demo timeline and seeds (not a production path) |

Service-layer coverage is uneven rather than absent: `main.py`, `csv_import`, `iaccs`, and the strategy/escalation/litigation chains are service-backed, while compromise agreement schedule generation lives in `CompromiseAgreement.save()` (`compromise_agreement/models.py:74`-`117`) and report computation lives in view functions (`reporting/views.py:14`+). That split is recorded as a Phase 3 roadmap item, not a defect.

## 7. Dependency footprint

Declared in `pyproject.toml`. Three are declared but never imported:

| Dependency | Declared | Imported anywhere | Evidence |
|---|---|---|---|
| `celery` 5.6.2 (+ `amqp`, `kombu`, `billiard`) | `pyproject.toml:16` | No | `grep -rn "celery" --include=*.py` → 0 hits |
| `djangorestframework` 3.14.0 | `pyproject.toml:37` | No | `grep -rn "rest_framework" --include=*.py` → 0 hits |
| `django-extensions` 4.1 | `pyproject.toml:32` | No | `grep -rn "django_extensions" --include=*.py` → 0 hits |
| `django-debug-toolbar` 6.2.0 | `pyproject.toml:30` | Yes, in settings only | `remedial/settings/base.py:51`, `:69` |

`celery` matters more than the other two: `docs/instructions.md` Part 12.3 says to introduce background workers only when demonstrated by need, and the broker stack is already in the dependency tree without any worker module. Recorded as `SEC-14` (LOW).

## 8. Configuration and timezone

| Item | Current | Instruction | Evidence |
|---|---|---|---|
| `TIME_ZONE` | `UTC` | Part 12.4 requires `Asia/Manila` for banking dates and reporting cut-offs | `remedial/settings/base.py:134` |
| `USE_TZ` | `True` | — | `remedial/settings/base.py:138` |
| `LANGUAGE_CODE` | `en-us` | — | `remedial/settings/base.py:132` |
| Institution identity | Not configurable; no settings block | Part 11 requires configuration where institution-specific | `remedial/settings/base.py:38`-`:167` |
| Secrets | `.env` via `django-environ`, `.gitignore`d | Part 12.4 | `.gitignore:7`, `remedial/settings/production.py:8` |
| Leaked credential | Gmail app password in a comment; removed in `ef8f1ad`, revoked 2026-12-02 | Part 12.4 | `remedial/settings/development.py:20` (as measured) → `SEC-03` |

`TIME_ZONE` at UTC is the only one of these with an immediate correctness impact: every `date.today()`, `timezone.now().date()`, and report cut-off shifts up to 8 hours relative to Asia/Manila, so a payment posted after 16:00 PHT can land on the previous Philippine banking date. Recorded as `SEC-11`.

## 9. Test and delivery tooling

| Concern | State | Evidence |
|---|---|---|
| Test runner | `manage.py test` | `Makefile:31` |
| Delivery gate | `make audit` = `check` + `test` | `Makefile:33` |
| Test count | 447 test functions across 30 modules | `grep -rh "def test_" ... \| wc -l` |
| Security suite | `tests_views_gating.py` — role gating for borrower/account/exposure only | `account_master/tests/tests_views_gating.py:26`, `:166`, `:254` |
| Live integration | `tests_iaccs_live.py` skips unless `IACCS_LIVE=1` | `Makefile:5` |
| Lint/format | No linter or formatter configured | `Makefile` targets only `css`, `check`, `test`, `audit` |

`make audit` therefore proves system checks and tests pass, not that the security posture matches `docs/instructions.md` Part 14. Additions to the suite are specified per change in `refactoring-roadmap.md`.

## 10. Observations handed to other documents

| Observation | Destination |
|---|---|
| Unguarded views and CSRF-exempt write endpoints | `security-findings.md` `SEC-01`, `SEC-02`, `SEC-04` |
| Debug routes and toolbar in production | `security-findings.md` `SEC-05` |
| Leaked Gmail app password | `security-findings.md` `SEC-03` (closed 2026-12-02) |
| UTC timezone | `security-findings.md` `SEC-11` |
| Duplicate alert-API routes | `security-findings.md` `SEC-13` |
| Unused broker/DRF/extension deps | `security-findings.md` `SEC-14` |
| Missing service layer for compromise and reporting | `refactoring-roadmap.md` change 4 and 6 |
| Role-only authorization, no object scoping | `security-findings.md` `SEC-08` |
| No institution configuration block | `refactoring-roadmap.md` change 6 |

---

Snapshot: `ada4a046d3f06047b6b37935977ee0c1ea4fabe6` (application source identical to `0c324a17d70784ccf31af1a546fd604751d5d76b`).
