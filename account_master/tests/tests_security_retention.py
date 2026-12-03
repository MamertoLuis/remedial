"""Recovery history cannot be destroyed by deleting a parent record (SEC-06).

These records are the evidence a bank uses to justify its decisions: exposure
snapshots, delinquency history, strategies and approvals, compromises and
installments, notices, litigation. Deleting a borrower or an account must fail
while such history exists, and must be refused by the database rather than by a
convention a view or a shell can bypass.

The fixture chain lives in ``tests_security_access.create_banking_fixture``; it
builds borrower -> loan -> exposure/delinquency/strategy -> compromise ->
installment, so each case has real dependants rather than an empty parent.
"""

from django.apps import apps
from django.contrib.auth import get_user_model
from django.db import models
from django.utils import timezone
from django.db.models import ProtectedError
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from account_master.models import Borrower, LoanAccount, RemedialStrategy

User = get_user_model()
from account_master.tests.tests_security_access import create_banking_fixture
from users.tests.helpers import make_user


class ProtectedDeletionTests(TestCase):
    """A parent with history is refused; a parent without history may go."""

    @classmethod
    def setUpTestData(cls):
        cls.fixture = create_banking_fixture()

    def test_borrower_with_accounts_cannot_be_deleted(self):
        borrower = self.fixture.borrower

        with self.assertRaises(
            ProtectedError,
            msg="deleting a borrower cascaded away its loan accounts",
        ):
            borrower.delete()

        self.assertTrue(Borrower.objects.filter(pk=borrower.pk).exists())
        self.assertTrue(
            LoanAccount.objects.filter(pk=self.fixture.loan.pk).exists()
        )

    def test_loan_with_exposures_cannot_be_deleted(self):
        loan = self.fixture.loan

        with self.assertRaises(
            ProtectedError,
            msg="deleting a loan account cascaded away its exposure snapshots",
        ):
            loan.delete()

        self.assertTrue(LoanAccount.objects.filter(pk=loan.pk).exists())

    def test_strategy_with_compromise_cannot_be_deleted(self):
        strategy = self.fixture.strategy

        with self.assertRaises(
            ProtectedError,
            msg="deleting a strategy cascaded away its compromise agreement",
        ):
            strategy.delete()

        self.assertTrue(RemedialStrategy.objects.filter(pk=strategy.pk).exists())

    def test_record_without_history_can_still_be_deleted(self):
        """``PROTECT`` refuses dependants, not deletion itself."""
        orphan = Borrower.objects.create(
            borrower_id="B-ORPHAN-001",
            borrower_type="PERSON",
            full_name="No History",
            primary_address="1 Empty Street",
        )

        orphan.delete()

        self.assertFalse(Borrower.objects.filter(pk=orphan.pk).exists())


class CascadeInventoryTests(SimpleTestCase):
    """The project keeps exactly three ``CASCADE`` relations, and they are named.

    A clean ``makemigrations`` proves nothing on its own: a relation someone
    forgets to convert simply stays ``CASCADE`` and produces no migration to
    review. This introspects the real model fields instead of grepping the
    source, so it cannot be fooled by formatting.
    """

    PROJECT_APPS = {"account_master", "compromise_agreement"}

    #: Operational routing and log data with no recovery-history value.
    RETAINED = {
        ("AlertLog", "alert"),
        ("AlertRuleRecipient", "alert_rule"),
        ("AlertRuleRecipient", "user"),
    }

    def test_project_cascade_relations_are_only_the_retained_three(self):
        found = {
            (model.__name__, field.name)
            for model in apps.get_models()
            if model._meta.app_label in self.PROJECT_APPS
            for field in model._meta.get_fields()
            if isinstance(field, (models.ForeignKey, models.OneToOneField))
            and field.remote_field.on_delete is models.CASCADE
        }

        self.assertEqual(
            found,
            self.RETAINED,
            msg=(
                "project CASCADE relations changed; every recovery-plane "
                "relation must be PROTECT and only the retained three may "
                "remain CASCADE"
            ),
        )
        self.assertEqual(len(found), 3)

    def test_recovery_plane_relations_are_protected(self):
        protected = {
            (model.__name__, field.name)
            for model in apps.get_models()
            if model._meta.app_label in self.PROJECT_APPS
            for field in model._meta.get_fields()
            if isinstance(field, (models.ForeignKey, models.OneToOneField))
            and field.remote_field.on_delete is models.PROTECT
        }

        required = {
            ("LoanAccount", "borrower"),
            ("Guarantor", "account"),
            ("Collateral", "account"),
            ("Exposure", "account"),
            ("ECLProvisionHistory", "exposure"),
            ("DelinquencyStatus", "account"),
            ("RemedialStrategy", "account"),
            ("StrategyAssessment", "strategy"),
            ("StrategyAction", "strategy"),
            ("StrategyApproval", "action"),
            ("LitigationEntry", "account"),
            ("CollectionActivityLog", "account"),
            ("EscalationState", "account"),
            ("Notice", "account"),
            ("CompromiseAgreement", "strategy"),
            ("CompromiseAgreement", "account"),
            ("CompromiseInstallment", "compromise_agreement"),
        }

        self.assertTrue(
            required.issubset(protected),
            msg=f"not protected: {sorted(required - protected)}",
        )
        self.assertEqual(len(required), 17)

class ArchivalTests(TestCase):
    """Removal from active servicing is archival: history and attribution stay."""

    @classmethod
    def setUpTestData(cls):
        cls.fixture = create_banking_fixture()
        cls.user = make_user(
            username="retention-admin", role=User.Role.SYSTEM_ADMINISTRATOR
        )

    def setUp(self):
        self.client.force_login(self.user)

    def test_archived_borrower_leaves_active_lists(self):
        borrower = self.fixture.borrower

        borrower.archive()

        self.assertFalse(
            Borrower.objects.filter(pk=borrower.pk).exists(),
            msg="an archived borrower still appears in the default manager",
        )
        self.assertTrue(Borrower.all_objects.filter(pk=borrower.pk).exists())
        response = self.client.get(reverse("borrower_list"))
        self.assertNotContains(response, borrower.full_name)

    def test_archived_borrower_history_and_attribution_remain_readable(self):
        borrower = self.fixture.borrower
        borrower.created_by = self.user
        borrower.save()
        created_at = borrower.created_at

        borrower.archive()
        stored = Borrower.all_objects.get(pk=borrower.pk)

        self.assertIsNotNone(stored.archived_at)
        self.assertEqual(stored.created_at, created_at)
        self.assertEqual(stored.created_by, self.user)
        self.assertTrue(
            LoanAccount.objects.filter(borrower=stored).exists(),
            msg="archiving removed the borrower's loan history",
        )
        response = self.client.get(
            reverse("borrower_detail", args=[stored.borrower_id])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, stored.full_name)

    def test_delete_borrower_route_archives_instead_of_deleting(self):
        borrower = Borrower.objects.create(
            borrower_id="B-ARCHIVE-001",
            borrower_type="PERSON",
            full_name="Archived By Route",
            primary_address="1 Archive Street",
        )
        url = reverse("delete_borrower", args=[borrower.borrower_id])

        response = self.client.post(url)

        self.assertRedirects(response, reverse("borrower_list"))
        self.assertFalse(Borrower.objects.filter(pk=borrower.pk).exists())
        stored = Borrower.all_objects.get(pk=borrower.pk)
        self.assertIsNotNone(stored.archived_at)

    def test_archived_loan_account_stays_readable(self):
        loan = self.fixture.loan
        loan.archived_at = timezone.now()
        loan.save()

        self.assertFalse(LoanAccount.objects.filter(pk=loan.pk).exists())
        response = self.client.get(reverse("account_detail", args=[loan.loan_id]))

        self.assertEqual(response.status_code, 200)
