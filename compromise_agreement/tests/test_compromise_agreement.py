from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from account_master.models import Borrower, LoanAccount, RemedialStrategy
from compromise_agreement.models import CompromiseAgreement, CompromiseInstallment
from decimal import Decimal
from datetime import date, timedelta
from users.tests.helpers import make_user

User = get_user_model()


class CompromiseAgreementTests(TestCase):
    def setUp(self):
        self.user = make_user(
            username="testuser", email="testuser@example.com", password="testpassword"
        )
        self.borrower = Borrower.objects.create(
            borrower_id=f"B001_{self._testMethodName}",
            full_name="John Doe",
            primary_address="123 Main St",
        )
        self.loan_account = LoanAccount.objects.create(
            loan_id="LA001",
            borrower=self.borrower,
            booking_date=date.today() - timedelta(days=365),
            maturity_date=date.today() + timedelta(days=365),
            original_principal=Decimal("100000.00"),
            interest_rate=Decimal("0.05"),
            loan_type="Personal",
        )
        self.strategy = RemedialStrategy.objects.create(
            account=self.loan_account,
            strategy_type="Compromise",
            strategy_start_date=date.today(),
            strategy_status="ACTIVE",
        )
        self.compromise_agreement = CompromiseAgreement.objects.create(
            strategy=self.strategy,
            account=self.loan_account,
            original_total_exposure=Decimal("10000.00"),
            approved_compromise_amount=Decimal("5000.00"),
            approval_level="AO",
            approval_date=date.today(),
            installment_flag=False,
            rescission_clause_flag=False,
            status="ACTIVE",
            created_by=self.user,
            updated_by=self.user,
        )
        self.compromise_installment = CompromiseInstallment.objects.create(
            compromise_agreement=self.compromise_agreement,
            installment_number=1,
            due_date=date.today() + timedelta(days=30),
            amount_due=Decimal("1000.00"),
            status="UNPAID",
        )

    def test_compromise_agreement_list_view(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("compromise_agreement_list"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response, "compromise_agreement/compromise_agreement_list.html"
        )
        self.assertContains(response, "Compromise Agreements")

    def test_compromise_agreement_list_view_no_auth(self):
        """SEC-02: the compromise list is not readable without a session."""
        response = self.client.get(reverse("compromise_agreement_list"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    def test_compromise_agreement_create_view(self):
        self.client.force_login(self.user)
        create_url = reverse(
            "compromise_agreement_create",
            kwargs={"strategy_id": self.strategy.strategy_id},
        )
        response = self.client.get(create_url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response, "compromise_agreement/compromise_agreement_form.html"
        )

        initial_count = CompromiseAgreement.objects.count()
        post_data = {
            "strategy": self.strategy.pk,
            "account": self.loan_account.pk,
            "original_total_exposure": Decimal("10000.00"),
            "approved_compromise_amount": Decimal("5000.00"),
            "approval_level": "AO",
            "approval_date": date.today(),
            "installment_flag": False,
            "rescission_clause_flag": False,
            "status": "ACTIVE",
        }
        response = self.client.post(create_url, post_data)
        self.assertEqual(
            response.status_code, 302
        )  # Should redirect to account detail view
        self.assertEqual(CompromiseAgreement.objects.count(), initial_count + 1)
        new_agreement = CompromiseAgreement.objects.last()
        self.assertEqual(new_agreement.strategy, self.strategy)
        self.assertEqual(new_agreement.approved_compromise_amount, Decimal("5000.00"))

    def test_compromise_agreement_detail_view(self):
        self.client.force_login(self.user)
        response = self.client.get(
            reverse(
                "compromise_agreement_detail",
                kwargs={"pk": self.compromise_agreement.pk},
            )
        )
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response, "compromise_agreement/compromise_agreement_detail.html"
        )
        self.assertContains(response, str(self.compromise_agreement.compromise_id))
        self.assertContains(response, "5,000.00")

    def test_compromise_agreement_detail_view_no_auth(self):
        """SEC-02: compromise data is not readable without a session."""
        response = self.client.get(
            reverse(
                "compromise_agreement_detail",
                kwargs={"pk": self.compromise_agreement.pk},
            )
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    def test_compromise_agreement_update_view(self):
        self.client.force_login(self.user)
        update_url = reverse(
            "compromise_agreement_update", kwargs={"pk": self.compromise_agreement.pk}
        )
        response = self.client.get(update_url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response, "compromise_agreement/compromise_agreement_form.html"
        )

        updated_amount = Decimal("6000.00")
        post_data = {
            "strategy": self.strategy.pk,
            "account": self.loan_account.pk,
            "original_total_exposure": self.compromise_agreement.original_total_exposure,
            "approved_compromise_amount": updated_amount,
            "approval_level": "MANAGER",
            "approval_date": date.today(),
            "installment_flag": True,
            "rescission_clause_flag": False,
            "status": "COMPLETED",
        }
        response = self.client.post(update_url, post_data)
        self.assertEqual(
            response.status_code, 302
        )  # Should redirect to account detail view
        self.compromise_agreement.refresh_from_db()
        self.assertEqual(
            self.compromise_agreement.approved_compromise_amount, updated_amount
        )
        self.assertEqual(self.compromise_agreement.status, "COMPLETED")

    def test_compromise_agreement_update_view_no_auth(self):
        client = Client()
        update_url = reverse(
            "compromise_agreement_update", kwargs={"pk": self.compromise_agreement.pk}
        )
        response = client.get(update_url)
        self.assertEqual(response.status_code, 302)  # Redirect to login

    def test_compromise_installment_create_view(self):
        self.client.force_login(self.user)
        create_url = reverse(
            "compromise_installment_create",
            kwargs={"agreement_pk": self.compromise_agreement.pk},
        )
        response = self.client.get(create_url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response, "compromise_agreement/compromise_installment_form.html"
        )

        initial_count = CompromiseInstallment.objects.count()
        post_data = {
            "compromise_agreement": self.compromise_agreement.pk,
            "installment_number": 1,
            "due_date": date.today() + timedelta(days=30),
            "amount_due": Decimal("1000.00"),
            "amount_paid": Decimal("0.00"),
            "payment_date": "",  # Can be empty
            "status": "UNPAID",
        }
        response = self.client.post(create_url, post_data)
        self.assertEqual(response.status_code, 302)  # Should redirect to detail view
        self.assertEqual(CompromiseInstallment.objects.count(), initial_count + 1)
        new_installment = CompromiseInstallment.objects.last()
        self.assertEqual(
            new_installment.compromise_agreement, self.compromise_agreement
        )
        self.assertEqual(new_installment.installment_number, 1)
        self.assertEqual(new_installment.amount_due, Decimal("1000.00"))

    def test_compromise_installment_create_view_no_auth(self):
        client = Client()
        create_url = reverse(
            "compromise_installment_create",
            kwargs={"agreement_pk": self.compromise_agreement.pk},
        )
        response = client.get(create_url)
        self.assertEqual(response.status_code, 302)  # Redirect to login

    def test_compromise_installment_update_view(self):
        self.client.force_login(self.user)
        update_url = reverse(
            "compromise_installment_update",
            kwargs={"pk": self.compromise_installment.pk},
        )
        response = self.client.get(update_url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response, "compromise_agreement/compromise_installment_form.html"
        )

        updated_due_date = date.today() + timedelta(days=60)
        post_data = {
            "compromise_agreement": self.compromise_agreement.pk,
            "installment_number": 1,
            "due_date": updated_due_date,
            "amount_due": Decimal("1000.00"),
            # Financial fields a hand-crafted request might carry: the form
            # excludes them, so they must not reach the stored record.
            "amount_paid": Decimal("500.00"),
            "payment_date": date.today(),
            "status": "PAID",
        }
        response = self.client.post(update_url, post_data)
        self.assertEqual(response.status_code, 302)  # Should redirect to detail view
        self.compromise_installment.refresh_from_db()
        self.assertIsNone(self.compromise_installment.amount_paid)
        self.assertIsNone(self.compromise_installment.payment_date)
        self.assertEqual(self.compromise_installment.status, "UNPAID")
        self.assertEqual(self.compromise_installment.due_date, updated_due_date)

    def test_compromise_installment_update_view_no_auth(self):
        client = Client()
        update_url = reverse(
            "compromise_installment_update",
            kwargs={"pk": self.compromise_installment.pk},
        )
        response = client.get(update_url)
        self.assertEqual(response.status_code, 302)  # Redirect to login

    def test_installment_regeneration_skipped_when_paid(self):
        """Test that installment regeneration is skipped when installments have been paid."""
        self.client.force_login(self.user)

        paid_installment = CompromiseInstallment.objects.create(
            compromise_agreement=self.compromise_agreement,
            installment_number=1,
            due_date=date.today() + timedelta(days=30),
            amount_due=Decimal("1000.00"),
            amount_paid=Decimal("1000.00"),
            payment_date=date.today(),
            status="PAID",
        )

        CompromiseInstallment.objects.count()

        update_url = reverse(
            "compromise_agreement_update", kwargs={"pk": self.compromise_agreement.pk}
        )
        post_data = {
            "strategy": self.strategy.pk,
            "account": self.loan_account.pk,
            "original_total_exposure": self.compromise_agreement.original_total_exposure,
            "approved_compromise_amount": Decimal("6000.00"),
            "approval_level": "MANAGER",
            "approval_date": date.today(),
            "installment_flag": True,
            "number_of_installments": 6,
            "payment_frequency": "MONTHLY",
            "first_payment_date": date.today() + timedelta(days=30),
            "rescission_clause_flag": False,
            "status": "ACTIVE",
        }
        initial_installment_count = CompromiseInstallment.objects.count()
        response = self.client.post(update_url, post_data)

        self.assertEqual(response.status_code, 302)
        self.compromise_agreement.refresh_from_db()

        self.assertEqual(
            CompromiseInstallment.objects.count(), initial_installment_count
        )

        paid_installment.refresh_from_db()
        self.assertEqual(paid_installment.amount_paid, Decimal("1000.00"))
        self.assertEqual(paid_installment.status, "PAID")

        messages = list(response.wsgi_request._messages)
        self.assertTrue(any("not regenerated" in str(m) for m in messages))

    def test_installment_regeneration_works_when_no_payments(self):
        """Test that installment regeneration works when no installments have been paid."""
        self.client.force_login(self.user)

        CompromiseInstallment.objects.count()

        update_url = reverse(
            "compromise_agreement_update", kwargs={"pk": self.compromise_agreement.pk}
        )
        post_data = {
            "strategy": self.strategy.pk,
            "account": self.loan_account.pk,
            "original_total_exposure": self.compromise_agreement.original_total_exposure,
            "approved_compromise_amount": Decimal("6000.00"),
            "approval_level": "MANAGER",
            "approval_date": date.today(),
            "installment_flag": True,
            "number_of_installments": 3,
            "payment_frequency": "MONTHLY",
            "first_payment_date": date.today() + timedelta(days=30),
            "rescission_clause_flag": False,
            "status": "ACTIVE",
        }
        response = self.client.post(update_url, post_data)

        self.assertEqual(response.status_code, 302)
        self.compromise_agreement.refresh_from_db()

        self.assertEqual(
            CompromiseInstallment.objects.count(),
            3,
        )
