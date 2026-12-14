"""Tests for ROPA account recognition and exclusion (change ropa-account-exclusion).

Covers the source status code, the security override, the derived closed
status, the NPL/provision exclusions, the ladder close reason, the litigation
guard, and the source-owned status action.
"""

from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import Client, TestCase
from django.urls import reverse

from account_master.admin import LoanAccountAdmin
from account_master.models import (
    Borrower,
    DelinquencyStatus,
    ECLProvisionHistory,
    EscalationStage,
    EscalationState,
    Exposure,
    LitigationEntry,
    LoanAccount,
)
from account_master.services.classification import derive_status
from account_master.services.dashboard_service import DashboardService
from account_master.services.escalation_service import (
    get_open_state,
    start_escalation,
    sync_escalation_on_snapshot,
)
from account_master.services.iaccs import mapper
from account_master.services.iaccs.loader import sync_from_iaccs
from account_master.services.litigation_service import (
    LitigationEntryError,
    approve_litigation_entry,
    raise_litigation_entries_bulk,
    raise_litigation_entry,
)
from account_master.services.main import upsert_delinquency_status, upsert_loan_account
from account_master.tests.tests_iaccs_sync import (
    CUTOFF,
    FakeConn,
    _agg,
    _master,
    _schedule_rows,
    patch_queries,
)
from users.tests.helpers import make_user

User = get_user_model()

TODAY = date(2025, 6, 30)


def _borrower(borrower_id="B-ROPA-001"):
    return Borrower.objects.create(
        borrower_id=borrower_id,
        borrower_type="PERSON",
        full_name=f"Borrower {borrower_id}",
        primary_address="1 Acquired St",
    )


def _account(
    loan_id="ROPA-001",
    *,
    status="CLOSED",
    security="SECURED",
    source_status="ROPA",
    source_status_code=18,
    officer="OFF-1",
):
    return LoanAccount.objects.create(
        loan_id=loan_id,
        borrower=_borrower(f"B-{loan_id}"),
        booking_date=date(2013, 1, 1),
        maturity_date=date(2027, 1, 1),
        original_principal=Decimal("600000.00"),
        interest_rate=Decimal("12.00"),
        loan_type="ROPA",
        loan_security=security,
        status=status,
        source_status=source_status,
        source_status_code=source_status_code,
        account_officer_id=officer,
    )


def _exposure(account, as_of=TODAY, outstanding=Decimal("600000.00")):
    return Exposure.objects.create(
        account=account,
        as_of_date=as_of,
        principal_outstanding=outstanding,
        accrued_interest=Decimal("0.00"),
        accrued_penalty=Decimal("0.00"),
        days_past_due=0,
        snapshot_type="EVENT",
        source="IACCS",
    )


def _delinquency(account, *, as_of=TODAY, dpd=4080, classification="L"):
    return DelinquencyStatus.objects.create(
        account=account,
        as_of_date=as_of,
        days_past_due=dpd,
        aging_bucket="Over 360",
        classification=classification,
        npl_flag=classification in ("SS", "D", "L"),
        snapshot_type="EVENT",
        source="IACCS",
    )


class RopaModelTests(TestCase):
    """Task 1.1 / 1.2: the code, the predicate, and the close reason."""

    def test_code_18_is_ropa(self):
        self.assertTrue(_account().is_ropa)

    def test_other_code_is_not_ropa(self):
        self.assertFalse(_account(source_status_code=11, status="PERFORMING").is_ropa)

    def test_null_code_is_not_ropa(self):
        self.assertFalse(_account(source_status_code=None, status="PERFORMING").is_ropa)

    def test_close_reason_ropa_can_be_saved(self):
        account = _account()
        state = EscalationState.objects.create(
            account=account,
            current_stage=EscalationStage.objects.order_by("stage_no").first(),
            stage_started_on=TODAY,
            status=EscalationState.Status.CLOSED,
            closed_reason=EscalationState.CloseReason.ROPA,
        )
        state.refresh_from_db()
        self.assertEqual(state.closed_reason, "ropa")


class RopaUpsertTests(TestCase):
    """Task 1.3: the code is written only by callers that know it."""

    def _defaults(self, account, **overrides):
        defaults = {
            "borrower": account.borrower,
            "booking_date": account.booking_date,
            "maturity_date": account.maturity_date,
            "original_principal": account.original_principal,
            "interest_rate": account.interest_rate,
            "loan_type": account.loan_type,
            "loan_security": account.loan_security,
            "account_officer_id": account.account_officer_id,
            "status": account.status,
        }
        defaults.update(overrides)
        return defaults

    def test_upsert_records_the_code_when_supplied(self):
        account = _account(source_status_code=None)
        upsert_loan_account(
            loan_id=account.loan_id,
            defaults=self._defaults(account, source_status_code=18),
        )
        account.refresh_from_db()
        self.assertEqual(account.source_status_code, 18)
        self.assertTrue(account.is_ropa)

    def test_write_without_a_code_does_not_blank_it(self):
        account = _account()
        upsert_loan_account(
            loan_id=account.loan_id, defaults=self._defaults(account)
        )
        account.refresh_from_db()
        self.assertEqual(account.source_status_code, 18)


class RopaAdminTests(TestCase):
    """Task 1.4: the code is source-owned in administration."""

    def test_source_status_code_is_read_only(self):
        self.assertIn("source_status_code", LoanAccountAdmin.readonly_fields)


class RopaImporterTests(TestCase):
    """Tasks 2.1 - 2.3: the importer carries the code and applies the rules."""

    def _import(self, masters, *, schedules=None, dry_run=False):
        with patch_queries(
            masters=masters, aggregates=[_agg()], schedules=schedules or {}
        ):
            return sync_from_iaccs(FakeConn(), None, CUTOFF, dry_run=dry_run)

    def test_mapper_records_the_source_code(self):
        defaults = mapper.build_loan_defaults(
            _master(loan_status=18, status_desc="ROPA"), borrower=None
        )
        self.assertEqual(defaults["source_status_code"], 18)

    def test_import_records_the_code_and_marks_ropa(self):
        self._import([_master(loan_status=18, status_desc="ROPA")])
        account = LoanAccount.objects.get(loan_id="01-12-08-1428-1289")
        self.assertEqual(account.source_status_code, 18)
        self.assertTrue(account.is_ropa)

    def test_ropa_forces_secured_from_an_unsecured_flag(self):
        self._import(
            [_master(loan_status=18, status_desc="ROPA", security_type=2)]
        )
        account = LoanAccount.objects.get(loan_id="01-12-08-1428-1289")
        self.assertEqual(account.loan_security, "SECURED")

    def test_ropa_forces_secured_from_a_missing_flag(self):
        self._import(
            [_master(loan_status=18, status_desc="ROPA", security_type=None)]
        )
        account = LoanAccount.objects.get(loan_id="01-12-08-1428-1289")
        self.assertEqual(account.loan_security, "SECURED")

    def test_ropa_with_a_missing_flag_is_not_counted_unknown(self):
        summary = self._import(
            [_master(loan_status=18, status_desc="ROPA", security_type=None)]
        )
        self.assertEqual(summary["security_unknown"], 0)

    def test_non_ropa_missing_flag_is_still_counted(self):
        summary = self._import([_master(loan_status=11, security_type=None)])
        self.assertEqual(summary["security_unknown"], 1)

    def test_preview_and_write_agree_on_the_unknown_count(self):
        masters = [
            _master(loan_status=18, status_desc="ROPA", security_type=None),
            _master(ref=4002, client=9402, loan_status=11, security_type=None),
        ]
        preview = self._import(masters, dry_run=True)
        self.assertEqual(preview["security_unknown"], 1)
        self.assertEqual(LoanAccount.objects.count(), 0)
        written = self._import(masters)
        self.assertEqual(written["security_unknown"], preview["security_unknown"])

    def test_ropa_imports_as_closed(self):
        self._import([_master(loan_status=18, status_desc="ROPA")])
        account = LoanAccount.objects.get(loan_id="01-12-08-1428-1289")
        self.assertEqual(account.status, "CLOSED")

    def test_reimport_clears_ropa_and_restores_derived_status(self):
        schedule = {(1, 8, 1428, 1289): _schedule_rows()}
        self._import([_master(loan_status=18, status_desc="ROPA")])
        account = LoanAccount.objects.get(loan_id="01-12-08-1428-1289")
        self.assertEqual(account.status, "CLOSED")

        self._import(
            [_master(loan_status=11, status_desc="Current")], schedules=schedule
        )
        account.refresh_from_db()
        self.assertEqual(account.source_status_code, 11)
        self.assertFalse(account.is_ropa)
        self.assertEqual(account.status, "NPL")


class RopaDerivedStatusTests(TestCase):
    """Task 3.1: the closed override is derived and reversible."""

    def test_ropa_with_a_balance_is_closed(self):
        self.assertEqual(
            derive_status("L", Decimal("600000.00"), is_ropa=True), "CLOSED"
        )

    def test_ropa_with_zero_balance_is_closed(self):
        self.assertEqual(derive_status("C", Decimal("0.00"), is_ropa=True), "CLOSED")

    def test_non_ropa_keeps_the_classification_mapping(self):
        self.assertEqual(derive_status("L", Decimal("600000.00")), "NPL")
        self.assertEqual(derive_status("SM", Decimal("600000.00")), "PAST_DUE")

    def test_snapshot_path_closes_a_ropa_account(self):
        account = _account(status="NPL", source_status_code=18)
        _exposure(account)
        upsert_delinquency_status(
            account=account,
            as_of_date=TODAY,
            defaults={
                "days_past_due": 4080,
                "classification": "L",
                "npl_flag": True,
            },
        )
        account.refresh_from_db()
        self.assertEqual(account.status, "CLOSED")


class RopaMetricTests(TestCase):
    """Tasks 3.2 - 3.3: ROPA leaves NPL, ratios, and the portfolio."""

    def setUp(self):
        cache.clear()
        self.ropa = _account(status="CLOSED")
        _exposure(self.ropa, outstanding=Decimal("600000.00"))
        _delinquency(self.ropa)

        self.npl = _account(
            loan_id="NPL-001",
            status="NPL",
            security="UNSECURED",
            source_status="Past Due Non Performing",
            source_status_code=21,
        )
        _exposure(self.npl, outstanding=Decimal("1000.00"))
        _delinquency(self.npl, dpd=120, classification="SS")

        self.client = Client()
        self.user = make_user(username="metric-user")
        self.client.force_login(self.user)

    def tearDown(self):
        cache.clear()

    def test_past_due_ratio_excludes_ropa(self):
        # One NPL of one active account; counting ROPA would halve the ratio.
        self.assertEqual(DashboardService.get_past_due_ratio(), 100.0)

    def test_npl_ratio_excludes_ropa(self):
        self.assertEqual(DashboardService.get_npl_ratio(), 100.0)

    def test_active_portfolio_excludes_ropa(self):
        self.assertEqual(DashboardService.get_active_portfolio_count(), 1)

    def test_npl_report_excludes_ropa(self):
        response = self.client.get(reverse("reporting:npl_portfolio_analysis"))
        self.assertEqual(response.status_code, 200)
        loan_ids = [row["loan_id"] for row in response.context["report_data"]]
        self.assertIn("NPL-001", loan_ids)
        self.assertNotIn("ROPA-001", loan_ids)

    def test_top_20_npl_report_excludes_ropa(self):
        response = self.client.get(reverse("reporting:top_20_npl_accounts"))
        self.assertEqual(response.status_code, 200)
        loan_ids = [row["loan_id"] for row in response.context["report_data"]]
        self.assertIn("NPL-001", loan_ids)
        self.assertNotIn("ROPA-001", loan_ids)

    def test_past_due_aging_report_excludes_ropa(self):
        response = self.client.get(reverse("reporting:past_due_aging_summary"))
        self.assertEqual(response.status_code, 200)
        totals = sum(
            row["officer_total_accounts"] for row in response.context["report_data"]
        )
        self.assertEqual(totals, 1)


class RopaLadderTests(TestCase):
    """Tasks 4.1 - 4.2: close with ropa, no reopen, and reversibility."""

    def _open_ladder(self, account):
        state, created = start_escalation(account)
        self.assertTrue(created)
        return state

    def test_designation_closes_the_open_ladder_with_ropa(self):
        account = _account(status="NPL", source_status_code=None)
        self._open_ladder(account)
        account.source_status_code = 18
        account.status = "CLOSED"
        account.save()

        sync_escalation_on_snapshot(account, "CLOSED")

        state = EscalationState.objects.filter(account=account).latest(
            "stage_started_on"
        )
        self.assertEqual(state.status, EscalationState.Status.CLOSED)
        self.assertEqual(state.closed_reason, EscalationState.CloseReason.ROPA)
        self.assertIsNone(state.next_notice_due)

    def test_later_delinquent_snapshot_does_not_reopen(self):
        account = _account(status="CLOSED")
        self._open_ladder_account = None
        # An earlier ladder is closed, then a delinquent snapshot arrives.
        state = EscalationState.objects.create(
            account=account,
            current_stage=EscalationStage.objects.order_by("stage_no").first(),
            stage_started_on=TODAY,
            status=EscalationState.Status.CLOSED,
            closed_reason=EscalationState.CloseReason.ROPA,
        )
        sync_escalation_on_snapshot(account, "NPL")
        self.assertIsNone(get_open_state(account))
        self.assertEqual(
            EscalationState.objects.filter(account=account).count(), 1
        )
        self.assertEqual(state.closed_reason, "ropa")

    def test_start_escalation_refuses_while_ropa(self):
        account = _account(status="CLOSED")
        state, created = start_escalation(account)
        self.assertIsNone(state)
        self.assertFalse(created)

    def test_ladder_starts_after_ropa_ends(self):
        account = _account(status="CLOSED")
        account.source_status_code = None
        account.status = "NPL"
        account.save()
        sync_escalation_on_snapshot(account, "NPL")
        self.assertIsNotNone(get_open_state(account))

    def test_repeated_snapshots_are_idempotent(self):
        account = _account(status="CLOSED")
        EscalationState.objects.create(
            account=account,
            current_stage=EscalationStage.objects.order_by("stage_no").first(),
            stage_started_on=TODAY,
            status=EscalationState.Status.ACTIVE,
        )
        sync_escalation_on_snapshot(account, "CLOSED")
        sync_escalation_on_snapshot(account, "CLOSED")
        states = EscalationState.objects.filter(account=account)
        self.assertEqual(states.count(), 1)
        self.assertEqual(states.first().closed_reason, "ropa")

    def test_ropa_reason_wins_over_an_active_arrangement(self):
        account = _account(status="CLOSED")
        EscalationState.objects.create(
            account=account,
            current_stage=EscalationStage.objects.order_by("stage_no").first(),
            stage_started_on=TODAY,
            status=EscalationState.Status.ACTIVE,
        )
        with patch(
            "account_master.services.escalation_service._has_active_arrangement",
            return_value=True,
        ):
            sync_escalation_on_snapshot(account, "CLOSED")
        state = EscalationState.objects.filter(account=account).latest(
            "stage_started_on"
        )
        self.assertEqual(state.closed_reason, "ropa")


class RopaProvisionTests(TestCase):
    """Tasks 5.1 - 5.2: no loan-loss provision while ROPA."""

    def _current(self, exposure):
        return ECLProvisionHistory.objects.get(exposure=exposure, is_current=True)

    def test_ropa_provision_is_zero(self):
        account = _account(status="CLOSED")
        exposure = _exposure(account)
        _delinquency(account)
        provision = self._current(exposure)
        self.assertEqual(provision.provision_rate, Decimal("0.00"))
        self.assertEqual(provision.provision_amount, Decimal("0.00"))
        self.assertIn("ROPA", provision.remarks)

    def test_ropa_supersedes_a_class_l_provision(self):
        account = _account(status="NPL", source_status_code=None)
        exposure = _exposure(account)
        delinquency = _delinquency(account)
        self.assertEqual(self._current(exposure).provision_rate, Decimal("1.0000"))

        account.source_status_code = 18
        account.status = "CLOSED"
        account.save()
        delinquency.save()

        self.assertEqual(self._current(exposure).provision_rate, Decimal("0.00"))
        self.assertEqual(
            ECLProvisionHistory.objects.filter(exposure=exposure).count(), 2
        )

    def test_provisioning_resumes_after_ropa_ends(self):
        account = _account(status="CLOSED")
        _exposure(account)
        _delinquency(account)

        account.source_status_code = None
        account.status = "NPL"
        account.save()
        later = TODAY + timedelta(days=1)
        exposure = _exposure(account, as_of=later)
        _delinquency(account, as_of=later)

        self.assertEqual(self._current(exposure).provision_rate, Decimal("1.0000"))

    def test_provision_coverage_ignores_ropa_exposure(self):
        cache.clear()
        account = _account(status="CLOSED")
        _exposure(account)
        _delinquency(account)
        self.assertEqual(DashboardService.get_provision_coverage(), 0.0)
        cache.clear()


class RopaLitigationTests(TestCase):
    """Tasks 6.1 - 6.2: ROPA accounts cannot take a new entry."""

    def setUp(self):
        self.officer = User.objects.create_user(
            username="ropa-officer",
            password="pw",
            role=User.Role.ACCOUNT_OFFICER,
        )
        self.manager = User.objects.create_user(
            username="ropa-manager", password="pw", role=User.Role.MANAGER
        )

    def test_single_raise_is_declined(self):
        account = _account()
        with self.assertRaises(LitigationEntryError):
            raise_litigation_entry(
                account=account,
                strategy_type="Legal Action",
                start_date=TODAY,
                rationale="ROPAs should not be raised",
                officer=self.officer,
            )
        self.assertEqual(LitigationEntry.objects.count(), 0)

    def test_bulk_raise_skips_and_reports_ropa(self):
        account = _account()
        result = raise_litigation_entries_bulk(
            accounts=[account],
            strategy_type="Foreclosure",
            start_date=TODAY,
            officer=self.officer,
        )
        self.assertEqual(result["created"], [])
        self.assertEqual(result["skipped_ropa"], [account.loan_id])

    def test_existing_entry_survives_the_designation(self):
        account = _account(source_status_code=None, source_status="In Litgtn")
        entry = raise_litigation_entry(
            account=account,
            strategy_type="Legal Action",
            start_date=TODAY,
            rationale="Already in litigation",
            officer=self.officer,
        )
        approve_litigation_entry(entry, approver=self.manager)

        account.source_status_code = 18
        account.status = "CLOSED"
        account.save()

        entry.refresh_from_db()
        self.assertEqual(entry.status, LitigationEntry.Status.APPROVED)

    def test_queue_view_reports_the_ropa_skip(self):
        account = _account()
        client = Client()
        client.force_login(self.officer)
        with patch(
            "account_master.views.litigation.litigation_service.get_source_flagged_accounts",
            return_value=LoanAccount.objects.filter(pk=account.pk),
        ):
            response = client.post(
                reverse("source_litigation_queue"),
                {"strategy_type": "Legal Action", "start_date": TODAY.isoformat()},
                follow=True,
            )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "designated ROPA")


class RopaViewTests(TestCase):
    """Tasks 1.4 and 7.1: presentation and the source-owned status action."""

    def setUp(self):
        self.client = Client()
        self.admin = make_user(
            username="ropa-admin", role=User.Role.SYSTEM_ADMINISTRATOR
        )
        self.client.force_login(self.admin)

    def test_detail_page_annotates_a_ropa_account(self):
        account = _account()
        response = self.client.get(reverse("account_detail", args=[account.loan_id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Real and Other Properties Acquired")

    def test_status_action_is_hidden_for_a_ropa_account(self):
        account = _account()
        response = self.client.get(reverse("account_detail", args=[account.loan_id]))
        self.assertNotContains(response, "Change status")

    def test_status_action_still_shows_for_a_normal_account(self):
        account = _account(
            loan_id="NORMAL-001",
            status="NPL",
            source_status="Past Due Non Performing",
            source_status_code=21,
        )
        response = self.client.get(reverse("account_detail", args=[account.loan_id]))
        self.assertContains(response, "Change status")

    def test_status_cycle_is_a_no_op_for_a_ropa_account(self):
        account = _account()
        response = self.client.post(
            reverse("update_account_status", args=[account.loan_id])
        )
        self.assertEqual(response.status_code, 200)
        account.refresh_from_db()
        self.assertEqual(account.status, "CLOSED")

    def test_status_cycle_still_works_for_a_normal_account(self):
        account = _account(
            loan_id="NORMAL-002",
            status="CLOSED",
            source_status="Current",
            source_status_code=11,
        )
        self.client.post(reverse("update_account_status", args=[account.loan_id]))
        account.refresh_from_db()
        self.assertEqual(account.status, "PERFORMING")
