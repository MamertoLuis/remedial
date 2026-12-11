"""Tests for the source-flagged litigation queue and bulk raise."""

import datetime
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from account_master import services as escalation_service
from account_master.models import (
    Borrower,
    EscalationState,
    LitigationEntry,
    LoanAccount,
)
from account_master.services import litigation_service
from account_master.services.litigation_service import (
    LitigationEntryError,
    get_source_flagged_accounts,
    get_source_status_counts,
    raise_litigation_entries_bulk,
)

User = get_user_model()


def _today():
    return timezone.now().date()


def _account(loan_id, *, status="NPL", security="SECURED", source_status="In Litgtn"):
    borrower = Borrower.objects.create(
        borrower_id=f"B-{loan_id}",
        borrower_type="PERSON",
        full_name=f"Borrower {loan_id}",
        primary_address="1 Court Rd",
    )
    return LoanAccount.objects.create(
        loan_id=loan_id,
        borrower=borrower,
        booking_date=datetime.date(2023, 1, 1),
        maturity_date=datetime.date(2026, 1, 1),
        original_principal=Decimal("10000.00"),
        interest_rate=Decimal("12.00"),
        loan_type="Personal",
        loan_security=security,
        status=status,
        source_status=source_status,
    )


def _officer(username="src-officer"):
    return User.objects.create_user(
        username=username, password="pw", role=User.Role.ACCOUNT_OFFICER
    )


class SourceEligibilityTests(TestCase):
    """Only flagged accounts without an active entry are candidates."""

    def test_flagged_account_without_entry_is_eligible(self):
        account = _account("L-SRC-001")
        self.assertIn(account, list(get_source_flagged_accounts()))

    def test_accounts_with_other_source_status_are_not_eligible(self):
        _account("L-SRC-002", source_status="ROPA")
        _account("L-SRC-003", source_status="Current")
        self.assertEqual(list(get_source_flagged_accounts()), [])

    def test_label_match_ignores_case_and_whitespace(self):
        account = _account("L-SRC-004", source_status=" in litgtn ")
        self.assertIn(account, list(get_source_flagged_accounts()))

    def test_account_with_active_entry_is_excluded(self):
        account = _account("L-SRC-005")
        LitigationEntry.objects.create(
            account=account,
            strategy_type="Legal Action",
            start_date=_today(),
            rationale="Already pending.",
            status=LitigationEntry.Status.PENDING_APPROVAL,
            raised_by=_officer(),
        )
        self.assertNotIn(account, list(get_source_flagged_accounts()))

    def test_archived_account_is_excluded(self):
        account = _account("L-SRC-006")
        account.archived_at = timezone.now()
        account.save(update_fields=["archived_at"])
        self.assertNotIn(account, list(get_source_flagged_accounts()))

    def test_status_counts_list_every_recorded_label(self):
        _account("L-SRC-007", source_status="In Litgtn")
        _account("L-SRC-008", source_status="ROPA")
        counts = {row["source_status"]: row["count"] for row in get_source_status_counts()}
        self.assertEqual(counts, {"In Litgtn": 1, "ROPA": 1})


class BulkRaiseTests(TestCase):
    """Batch raise: one pending entry per eligible account, skips reported."""

    def setUp(self):
        self.officer = _officer()
        self.account = _account("L-SRC-010")

    def _batch(self, accounts=None, strategy_type="Legal Action"):
        return raise_litigation_entries_bulk(
            accounts=accounts if accounts is not None else list(get_source_flagged_accounts()),
            strategy_type=strategy_type,
            start_date=_today(),
            officer=self.officer,
        )

    def test_batch_creates_one_pending_entry_per_account(self):
        result = self._batch()
        self.assertEqual(len(result["created"]), 1)
        entry = LitigationEntry.objects.get()
        self.assertEqual(entry.status, LitigationEntry.Status.PENDING_APPROVAL)
        self.assertEqual(entry.raised_by, self.officer)
        self.assertEqual(entry.strategy_type, "Legal Action")
        self.assertIn("In Litgtn", entry.rationale)

    def test_batch_skips_account_that_already_has_an_active_entry(self):
        first = self._batch()
        self.assertEqual(len(first["created"]), 1)
        # A re-submitted (stale) batch still reports the skip by reason...
        second = self._batch(accounts=[self.account])
        self.assertEqual(second["created"], [])
        self.assertEqual(second["skipped_active"], [self.account.loan_id])
        # ...and the queue itself no longer offers the account.
        self.assertEqual(list(get_source_flagged_accounts()), [])
        self.assertEqual(LitigationEntry.objects.count(), 1)

    def test_foreclosure_skips_unsecured_account(self):
        unsecured = _account("L-SRC-011", security="UNSECURED")
        result = self._batch(accounts=[self.account, unsecured], strategy_type="Foreclosure")
        self.assertEqual(len(result["created"]), 1)
        self.assertEqual(result["skipped_security"], [unsecured.loan_id])

    def test_account_not_flagged_is_skipped(self):
        ropa = _account("L-SRC-012", source_status="ROPA")
        result = self._batch(accounts=[self.account, ropa])
        self.assertEqual(result["skipped_not_flagged"], [ropa.loan_id])
        self.assertEqual(LitigationEntry.objects.count(), 1)

    def test_non_officer_cannot_batch_raise(self):
        manager = User.objects.create_user(
            username="src-manager", password="pw", role=User.Role.MANAGER
        )
        with self.assertRaises(LitigationEntryError):
            raise_litigation_entries_bulk(
                accounts=[self.account],
                strategy_type="Legal Action",
                start_date=_today(),
                officer=manager,
            )
        self.assertEqual(LitigationEntry.objects.count(), 0)


class SourceQueueViewTests(TestCase):
    """Officer-only queue: board and role-less accounts are refused."""

    def setUp(self):
        self.client = Client()
        self.url = reverse("source_litigation_queue")
        _account("L-SRC-020")
        self.officer = _officer()

    def test_officer_sees_the_queue_and_submits_a_batch(self):
        self.client.force_login(self.officer)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "L-SRC-020")
        self.assertContains(response, "In Litgtn")

        response = self.client.post(
            self.url,
            {"strategy_type": "Legal Action", "start_date": str(_today())},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(LitigationEntry.objects.count(), 1)
        self.assertEqual(LitigationEntry.objects.get().raised_by, self.officer)

    def test_board_member_is_refused(self):
        board = User.objects.create_user(
            username="src-board", password="pw", role=User.Role.BOARD_MEMBER
        )
        self.client.force_login(board)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.client.post(
            self.url,
            {"strategy_type": "Legal Action", "start_date": str(_today())},
        )
        self.assertEqual(LitigationEntry.objects.count(), 0)

    def test_role_less_account_is_refused_by_the_role_gate(self):
        role_less = User.objects.create_user(username="src-none", password="pw")
        self.client.force_login(role_less)
        self.assertEqual(self.client.get(self.url).status_code, 403)


class LitigationClosesLadderTests(TestCase):
    """An approved entry ends the ladder and keeps it closed."""

    def setUp(self):
        self.account = _account("L-SRC-030")
        self.officer = _officer("src-officer-2")
        self.manager = User.objects.create_user(
            username="src-manager-2", password="pw", role=User.Role.MANAGER
        )

    def _approved_entry(self):
        entry = litigation_service.raise_litigation_entry(
            account=self.account,
            strategy_type="Legal Action",
            start_date=_today(),
            rationale="Account is in court.",
            officer=self.officer,
        )
        return litigation_service.approve_litigation_entry(
            entry, approver=self.manager
        )

    def test_approval_closes_the_open_ladder(self):
        state, created = escalation_service.start_escalation(self.account)
        self.assertTrue(created)

        self._approved_entry()

        state.refresh_from_db()
        self.assertEqual(state.status, EscalationState.Status.CLOSED)
        self.assertEqual(state.closed_reason, EscalationState.CloseReason.LITIGATION)
        self.assertIsNone(state.next_notice_due)

    def test_later_delinquency_does_not_reopen_the_ladder(self):
        escalation_service.start_escalation(self.account)
        self._approved_entry()

        escalation_service.sync_escalation_on_snapshot(self.account, "NPL")

        self.assertEqual(
            self.account.escalation_states.filter(
                status__in=[
                    EscalationState.Status.PENDING,
                    EscalationState.Status.ACTIVE,
                    EscalationState.Status.PAUSED,
                ]
            ).count(),
            0,
        )

    def test_ladder_starts_normally_without_an_approved_entry(self):
        escalation_service.sync_escalation_on_snapshot(self.account, "NPL")
        self.assertEqual(
            self.account.escalation_states.filter(
                status=EscalationState.Status.PENDING
            ).count(),
            1,
        )

    def test_approval_without_an_open_ladder_is_accepted(self):
        entry = self._approved_entry()
        self.assertEqual(entry.status, LitigationEntry.Status.APPROVED)
        self.assertEqual(self.account.escalation_states.count(), 0)




