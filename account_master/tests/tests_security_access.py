"""Authentication and CSRF enforcement for banking data (SEC-01, SEC-02, SEC-04, SEC-14).

The fixtures below exist so that an unguarded view renders real data instead of
failing on a missing object: a 404 caused by an absent fixture would let these
tests pass for the wrong reason. Every route is exercised with real records.
"""

from datetime import date, timedelta
from decimal import Decimal
from types import SimpleNamespace

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import Client, TestCase
from django.urls import Resolver404, resolve, reverse

from account_master.models import (
    Alert,
    Borrower,
    CollectionActivityLog,
    DelinquencyStatus,
    EscalationState,
    Exposure,
    LitigationEntry,
    LoanAccount,
    Notice,
    RemedialStrategy,
)
from compromise_agreement.models import CompromiseAgreement, CompromiseInstallment
from users.tests.helpers import make_user

User = get_user_model()

#: Values distinctive enough that finding one in a response body is proof the
#: route rendered banking data rather than a generic page.
BORROWER_NAME = "Zephyrine Quackenbush"
LOAN_ID = "LOAN-SECRET-0001"
BORROWER_ID = "BORROWER-SECRET-0001"


def create_banking_fixture():
    """Create the borrower -> loan -> compromise chain these tests need."""
    borrower = Borrower.objects.create(
        borrower_id=BORROWER_ID,
        full_name=BORROWER_NAME,
        borrower_type="PERSON",
        primary_address="1 Secret Street",
    )
    loan = LoanAccount.objects.create(
        loan_id=LOAN_ID,
        borrower=borrower,
        booking_date=date.today() - timedelta(days=365),
        maturity_date=date.today() + timedelta(days=365),
        original_principal=Decimal("1000000.00"),
        interest_rate=Decimal("0.05"),
        loan_type="Personal",
    )
    exposure = Exposure.objects.create(
        account=loan,
        as_of_date=date.today(),
        principal_outstanding=Decimal("900000.00"),
        accrued_interest=Decimal("1000.00"),
        accrued_penalty=Decimal("100.00"),
    )
    delinquency = DelinquencyStatus.objects.create(
        account=loan, as_of_date=date.today(), days_past_due=30, aging_bucket="30"
    )
    strategy = RemedialStrategy.objects.create(
        account=loan,
        strategy_type="Restructuring",
        strategy_start_date=date.today(),
    )
    agreement = CompromiseAgreement.objects.create(
        strategy=strategy,
        account=loan,
        original_total_exposure=Decimal("1000000.00"),
        approved_compromise_amount=Decimal("800000.00"),
        discount_amount=Decimal("200000.00"),
        discount_percentage=Decimal("20.00"),
        approval_level="MANAGER",
        approval_date=date.today(),
    )
    installment = CompromiseInstallment.objects.create(
        compromise_agreement=agreement,
        installment_number=1,
        due_date=date.today() + timedelta(days=30),
        amount_due=Decimal("100000.00"),
    )
    return SimpleNamespace(
        borrower=borrower,
        loan=loan,
        exposure=exposure,
        delinquency=delinquency,
        strategy=strategy,
        agreement=agreement,
        installment=installment,
    )


class AnonymousAccessTests(TestCase):
    """Every route family must refuse an unauthenticated GET."""

    @classmethod
    def setUpTestData(cls):
        cls.fixture = create_banking_fixture()
        loan = cls.fixture.loan
        CollectionActivityLog.objects.create(
            account=loan,
            activity_date=date.today(),
            activity_type="Call",
            remarks="Called the borrower about the arrears.",
            staff_assigned="security-fixture",
        )
        LitigationEntry.objects.create(
            account=loan, strategy_type="Legal Action", start_date=date.today()
        )
        EscalationState.objects.create(account=loan, stage_started_on=date.today())
        Notice.objects.create(account=loan, issued_on=date.today(), method="Letter")
        Alert.objects.create(
            title="Arrears alert",
            message="Account is past due.",
            entity_type="ACCOUNT",
        )

        cls.routes = [
            # Management reports (SEC-01)
            ("reporting:reports_index", {}),
            ("reporting:loan_portfolio_breakdown", {}),
            ("reporting:past_due_aging_summary", {}),
            ("reporting:npl_portfolio_analysis", {}),
            ("reporting:top_20_npl_accounts", {}),
            ("reporting:loan_officer_performance_summary", {}),
            # Portfolio and account surfaces (SEC-02)
            ("dashboard", {}),
            ("portfolio_summary", {}),
            ("account_list", {}),
            ("account_detail", {"loan_id": LOAN_ID}),
            ("borrower_list", {}),
            ("borrower_detail", {"borrower_id": BORROWER_ID}),
            # Remedial plane
            ("collection_activity_list", {"loan_id": LOAN_ID}),
            (
                "remedial_strategy_detail",
                {"loan_id": LOAN_ID, "strategy_id": cls.fixture.strategy.pk},
            ),
            ("escalation_ladder_detail", {"loan_id": LOAN_ID}),
            ("approval_queue", {}),
            ("litigation_entry_queue", {}),
            # Alerts and search
            ("alert_list", {}),
            ("search", {}),
            # Compromise agreements (SEC-02)
            ("compromise_agreement_list", {}),
            ("compromise_agreement_detail", {"pk": cls.fixture.agreement.pk}),
            ("generate_term_sheet_pdf", {"pk": cls.fixture.agreement.pk}),
        ]

    def _url(self, name, kwargs):
        return reverse(name, kwargs=kwargs) if kwargs else reverse(name)

    def test_anonymous_get_never_renders_data(self):
        for name, kwargs in self.routes:
            with self.subTest(route=name):
                response = self.client.get(self._url(name, kwargs))

                self.assertIn(
                    response.status_code,
                    (302, 403, 404),
                    msg=(
                        f"{name} served an anonymous GET with status "
                        f"{response.status_code}; it must redirect to login or "
                        f"return 403/404"
                    ),
                )

                if response.status_code == 302:
                    self.assertTrue(
                        response.url.startswith(settings.LOGIN_URL),
                        msg=f"{name} redirected to {response.url}, not to login",
                    )

                # A rendered body is checked on 200/403 only: Django's debug 404
                # page echoes the request path, which contains the fixture ids.
                if response.status_code in (200, 403):
                    body = response.content.decode("utf-8", "replace")
                    self.assertNotIn(
                        BORROWER_NAME,
                        body,
                        msg=f"{name} rendered the borrower name to an anonymous client",
                    )
                    self.assertNotIn(
                        LOAN_ID,
                        body,
                        msg=f"{name} rendered the loan id to an anonymous client",
                    )


class PublicSurfaceTests(TestCase):
    """The routes an anonymous visitor legitimately needs stay reachable."""

    def test_admin_login_is_reachable_anonymously(self):
        response = self.client.get(reverse("admin:login"))
        self.assertEqual(response.status_code, 200)

    def test_sign_in_page_is_reachable_anonymously(self):
        response = self.client.get(reverse("account_login"))
        self.assertEqual(response.status_code, 200)

    def test_static_files_are_not_routed_through_the_urlconf(self):
        """Static files bypass the middleware, so no exemption is needed.

        WhiteNoise serves them from middleware placed above the auth stack, and
        runserver's static handler serves them before the view layer. Adding a
        static() pattern to the URLconf would put them behind
        LoginRequiredMiddleware; this test fails if that ever happens.
        """
        with self.assertRaises(Resolver404):
            resolve(settings.STATIC_URL + "css/app.css")


class SignupClosedTests(TestCase):
    """SEC-16: self-registration is closed; accounts are provisioned by an admin."""

    def test_registration_route_creates_no_account(self):
        before = User.objects.count()

        response = self.client.get(reverse("account_signup"))

        self.assertEqual(User.objects.count(), before)
        self.assertContains(response, "Sign-up is closed")
        self.assertNotContains(response, 'name="password1"')

    def test_registration_post_creates_no_account(self):
        before = User.objects.count()

        self.client.post(
            reverse("account_signup"),
            {
                "username": "sneaky",
                "email": "sneaky@example.com",
                "password1": "Sup3r-secret-pw",
                "password2": "Sup3r-secret-pw",
            },
        )

        self.assertEqual(User.objects.count(), before)
        self.assertFalse(User.objects.filter(username="sneaky").exists())

    def test_sign_in_page_offers_no_registration_link(self):
        response = self.client.get(reverse("account_login"))

        self.assertNotContains(response, reverse("account_signup"))


class ProvisioningTests(TestCase):
    """SEC-16: an account holds no role until an administrator assigns one."""

    def test_account_created_without_role_holds_no_role(self):
        user = User.objects.create_user(
            username="fresh", password="fresh-password"
        )

        self.assertEqual(user.role, "")

    def test_blank_role_passes_validation(self):
        """Provisioning may legitimately leave the role empty."""
        user = User.objects.create_user(username="fresh", password="fresh-password")

        user.full_clean()

    def test_unknown_role_is_rejected(self):
        """The choices list is what the provisioning form validates against."""
        user = User.objects.create_user(username="wizard", password="fresh-password")
        user.role = "WIZARD"

        with self.assertRaises(ValidationError):
            user.full_clean()

    def test_administrator_can_assign_a_role_afterwards(self):
        user = User.objects.create_user(
            username="fresh", password="fresh-password"
        )

        user.role = User.Role.MANAGER
        user.save()

        user.refresh_from_db()
        self.assertEqual(user.role, User.Role.MANAGER)


class ForgedRequestTests(TestCase):
    """A request header must not stand in for a session or a CSRF token."""

    @classmethod
    def setUpTestData(cls):
        cls.fixture = create_banking_fixture()
        cls.user = make_user(
            username="security-fixture", password="security-fixture-password"
        )

    def test_former_paid_route_is_gone(self):
        """SEC-04: the paid endpoint is deleted, so no header can reach it."""
        installment = self.fixture.installment
        url = f"/compromise/installments/{installment.pk}/paid/"

        response = self.client.post(url, HTTP_HX_REQUEST="true")

        self.assertEqual(response.status_code, 404)

        installment.refresh_from_db()
        self.assertEqual(
            installment.status,
            CompromiseInstallment.InstallmentStatus.UNPAID,
            msg="a forged HX-Request header marked the installment paid",
        )
        self.assertIsNone(
            installment.amount_paid,
            msg="a forged HX-Request header wrote a paid amount",
        )
        self.assertIsNone(
            installment.payment_date,
            msg="a forged HX-Request header wrote a payment date",
        )
        self.assertIn(
            response.status_code,
            (302, 403, 404),
            msg=(
                "the paid route answered an anonymous forged-header POST with "
                f"status {response.status_code}"
            ),
        )

    def test_ecl_provision_requires_csrf_token(self):
        """SEC-14: the ECL endpoint was CSRF-exempt and required no session."""
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        url = reverse("generate_ecl_provision", kwargs={"loan_id": LOAN_ID})

        response = client.post(url)

        self.assertEqual(
            response.status_code,
            403,
            msg=(
                "a POST without a CSRF token reached the ECL provision endpoint "
                f"(status {response.status_code})"
            ),
        )

    def test_ecl_provision_succeeds_with_session_and_token(self):
        """The endpoint keeps working for a legitimate authenticated caller."""
        client = Client(enforce_csrf_checks=True)
        # Fetch the sign-in page while anonymous: it renders {% csrf_token %},
        # which sets the cookie the header below must match. Signed-in requests
        # are redirected away from it, so the order matters.
        client.get(reverse("account_login"))
        token = client.cookies[settings.CSRF_COOKIE_NAME].value
        client.force_login(self.user)
        url = reverse("generate_ecl_provision", kwargs={"loan_id": LOAN_ID})

        response = client.post(url, HTTP_X_CSRFTOKEN=token)

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["success"], msg=response.content.decode())
