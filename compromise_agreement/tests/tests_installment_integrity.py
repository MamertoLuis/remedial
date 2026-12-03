"""Paid state is derived from recorded data, never asserted through a form.

See openspec capability ``installment-integrity``.
"""

from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from account_master.models import Borrower, LoanAccount, RemedialStrategy
from compromise_agreement.forms import CompromiseInstallmentForm
from compromise_agreement.models import CompromiseAgreement, CompromiseInstallment
from users.tests.helpers import make_user

User = get_user_model()


class InstallmentIntegrityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = make_user(
            username="installment-tester", password="installment-tester-password"
        )
        borrower = Borrower.objects.create(
            borrower_id="B-INST",
            full_name="Installment Borrower",
            borrower_type="PERSON",
            primary_address="1 Test Street",
        )
        cls.loan = LoanAccount.objects.create(
            loan_id="ACC-INST",
            borrower=borrower,
            booking_date=date.today() - timedelta(days=365),
            maturity_date=date.today() + timedelta(days=365),
            original_principal=Decimal("1000000.00"),
            interest_rate=Decimal("0.05"),
            loan_type="Personal",
        )
        strategy = RemedialStrategy.objects.create(
            account=cls.loan,
            strategy_type="Restructuring",
            strategy_start_date=date.today(),
        )
        cls.agreement = CompromiseAgreement.objects.create(
            strategy=strategy,
            account=cls.loan,
            original_total_exposure=Decimal("1000000.00"),
            approved_compromise_amount=Decimal("800000.00"),
            discount_amount=Decimal("200000.00"),
            discount_percentage=Decimal("20.00"),
            approval_level="MANAGER",
            approval_date=date.today(),
        )
        cls.installment = CompromiseInstallment.objects.create(
            compromise_agreement=cls.agreement,
            installment_number=1,
            due_date=date.today() + timedelta(days=30),
            amount_due=Decimal("100000.00"),
        )

    def test_form_excludes_financial_fields(self):
        form = CompromiseInstallmentForm()

        for name in ("amount_paid", "payment_date", "status"):
            self.assertNotIn(
                name, form.fields, msg=f"{name} is still editable through the form"
            )

    def test_update_form_renders_financial_fields_read_only(self):
        self.client.force_login(self.user)
        url = reverse("compromise_installment_update", kwargs={"pk": self.installment.pk})

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Payment state")
        self.assertNotContains(response, 'name="amount_paid"')
        self.assertNotContains(response, 'name="payment_date"')
        self.assertNotContains(response, 'name="status"')

    def test_post_cannot_change_financial_fields(self):
        self.client.force_login(self.user)
        url = reverse("compromise_installment_update", kwargs={"pk": self.installment.pk})

        self.client.post(
            url,
            {
                "compromise_agreement": self.agreement.pk,
                "installment_number": 1,
                "due_date": (date.today() + timedelta(days=45)).isoformat(),
                "amount_due": "100000.00",
                # Financial fields submitted by a hand-crafted request:
                "amount_paid": "999.00",
                "payment_date": "2020-01-01",
                "status": "PAID",
            },
        )

        self.installment.refresh_from_db()
        self.assertIsNone(
            self.installment.amount_paid, msg="a form POST wrote a paid amount"
        )
        self.assertIsNone(
            self.installment.payment_date, msg="a form POST wrote a payment date"
        )
        self.assertEqual(
            self.installment.status,
            CompromiseInstallment.InstallmentStatus.UNPAID,
            msg="a form POST changed the paid status",
        )
        # The non-financial field the form does own still updates.
        self.assertEqual(
            self.installment.due_date, date.today() + timedelta(days=45)
        )
