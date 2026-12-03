"""Role presence is required before an authenticated account may use the workspace.

`phase-1a-security-access` made authentication global and removed the default
from ``User.role``, so an account can now be authenticated and hold no role at
all. These tests pin both directions of the gate that follows:

* a role-less account is refused with 403 on every banking route family, and
* the self-service surface stays reachable, so the gate does not overreach.

The data would be visible if the gate were missing, so the fixtures are real
records and each refusal asserts the record data is absent from the body. The
self-service cases (sign-out, static assets) pass before the gate exists; they
are the guard against a middleware that is too broad.
"""

from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from account_master.middleware import ALLOWED_URL_NAMES
from account_master.models import Borrower, LitigationEntry
from account_master.tests.tests_security_access import (
    BORROWER_NAME,
    LOAN_ID,
    create_banking_fixture,
)

User = get_user_model()


class RoleLessDenialTests(TestCase):
    """An authenticated account with no role is refused on every data surface."""

    @classmethod
    def setUpTestData(cls):
        cls.fixture = create_banking_fixture()
        LitigationEntry.objects.create(
            account=cls.fixture.loan,
            strategy_type="Legal Action",
            start_date=date.today(),
        )
        cls.user = User.objects.create_user(
            username="role-less", password="role-less-password"
        )
        cls.routes = [
            # Management reports
            ("reporting:reports_index", {}),
            ("reporting:loan_portfolio_breakdown", {}),
            ("reporting:past_due_aging_summary", {}),
            ("reporting:npl_portfolio_analysis", {}),
            ("reporting:top_20_npl_accounts", {}),
            ("reporting:loan_officer_performance_summary", {}),
            # Portfolio, dashboard, and account surfaces
            ("dashboard", {}),
            ("portfolio_summary", {}),
            ("account_list", {}),
            ("account_detail", {"loan_id": LOAN_ID}),
            ("borrower_list", {}),
            ("borrower_detail", {"borrower_id": cls.fixture.borrower.borrower_id}),
            # Compromise agreements
            ("compromise_agreement_list", {}),
            ("compromise_agreement_detail", {"pk": cls.fixture.agreement.pk}),
            # Search, alerts, queues
            ("search", {}),
            ("alert_list", {}),
            ("litigation_entry_queue", {}),
            ("approval_queue", {}),
        ]

    def _url(self, name, kwargs):
        return reverse(name, kwargs=kwargs) if kwargs else reverse(name)

    def test_role_less_account_is_refused_on_every_family(self):
        self.client.force_login(self.user)

        for name, kwargs in self.routes:
            with self.subTest(route=name):
                response = self.client.get(self._url(name, kwargs))

                self.assertEqual(
                    response.status_code,
                    403,
                    msg=(
                        f"{name} served a role-less authenticated account with "
                        f"status {response.status_code}; it must return 403"
                    ),
                )
                self.assertTemplateUsed(response, "account_master/403.html")

                body = response.content.decode("utf-8", "replace")
                self.assertNotIn(
                    BORROWER_NAME, body, msg=f"{name} rendered the borrower name"
                )
                self.assertNotIn(
                    LOAN_ID, body, msg=f"{name} rendered the loan id"
                )

    def test_role_less_account_cannot_create_records(self):
        """A state-changing route is refused before the view runs."""
        self.client.force_login(self.user)
        before = Borrower.objects.count()

        response = self.client.post(
            reverse("create_borrower"),
            {
                "borrower_id": "B-NEW-001",
                "borrower_type": "PERSON",
                "full_name": "Should Not Exist",
                "primary_address": "1 Refused Street",
            },
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(Borrower.objects.count(), before)
        self.assertFalse(Borrower.objects.filter(borrower_id="B-NEW-001").exists())

    def test_role_less_account_cannot_write_through_an_api(self):
        """A JSON write endpoint is refused on the same gate as a form."""
        self.client.force_login(self.user)

        response = self.client.post(
            reverse("generate_ecl_provision", kwargs={"loan_id": LOAN_ID})
        )

        self.assertEqual(response.status_code, 403)


class SelfServiceSurfaceTests(TestCase):
    """A role-less account can still identify itself, change its password, and leave."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="role-less", password="role-less-password"
        )
        self.client.force_login(self.user)

    def test_profile_page_renders_and_states_that_no_role_is_assigned(self):
        response = self.client.get(reverse("profile"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No role is assigned")

    def test_sign_out_ends_the_session(self):
        response = self.client.post(reverse("account_logout"))

        self.assertEqual(response.status_code, 302)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_static_asset_is_served(self):
        """WhiteNoise sits above the auth stack and answers before the gate.

        The asset is read from ``STATIC_ROOT`` by ``WhiteNoiseMiddleware``, which
        is what a production request hits. ``css/app.css`` is the file the
        profile page links, but it is a build artifact and is not collected into
        ``STATIC_ROOT`` in the test environment, so this asserts on a stylesheet
        that is.
        """
        response = self.client.get("/static/css/bank-theme.css")

        self.assertEqual(response.status_code, 200)


class AllowlistTests(TestCase):
    """The exemption set is small, and every entry stays reachable by design.

    Each name below is a hole in the gate that a role-less account is meant to
    pass through. A failure here means the gate closed the self-service surface,
    which strands the account with no way to learn what is wrong.
    """

    @classmethod
    def setUpTestData(cls):
        cls.role_less = User.objects.create_user(
            username="role-less", password="role-less-password"
        )

    def test_every_allowlisted_url_name_resolves_and_is_reachable(self):
        self.client.force_login(self.role_less)

        for name in ALLOWED_URL_NAMES:
            with self.subTest(url_name=name):
                response = self.client.get(reverse(name))

                self.assertEqual(
                    response.status_code,
                    200,
                    msg=(
                        f"allowlisted route {name} answered with "
                        f"{response.status_code}; a role-less account must be "
                        f"able to reach it"
                    ),
                )

    def test_package_exemptions_are_not_refused(self):
        """allauth and the admin site are exempted by package, not by name."""
        self.client.force_login(self.role_less)

        for name in ("account_login", "account_signup", "admin:login"):
            with self.subTest(url_name=name):
                response = self.client.get(reverse(name))

                self.assertNotEqual(
                    response.status_code,
                    403,
                    msg=f"{name} was refused to a role-less account",
                )


class RoleHolderAccessTests(TestCase):
    """Every account holding a role keeps the access it had before the gate."""

    @classmethod
    def setUpTestData(cls):
        cls.fixture = create_banking_fixture()
        cls.officer = User.objects.create_user(
            username="officer",
            password="officer-password",
            role=User.Role.ACCOUNT_OFFICER,
        )
        cls.board = User.objects.create_user(
            username="board",
            password="board-password",
            role=User.Role.BOARD_MEMBER,
        )

    def test_account_officer_reads_a_management_report(self):
        self.client.force_login(self.officer)

        response = self.client.get(reverse("reporting:loan_portfolio_breakdown"))

        self.assertEqual(response.status_code, 200)

    def test_board_member_reads_strategies_without_write_controls(self):
        self.client.force_login(self.board)

        account_response = self.client.get(
            reverse("account_detail", kwargs={"loan_id": LOAN_ID})
        )
        strategy_response = self.client.get(
            reverse(
                "remedial_strategy_detail",
                kwargs={
                    "loan_id": LOAN_ID,
                    "strategy_id": self.fixture.strategy.strategy_id,
                },
            )
        )

        self.assertEqual(account_response.status_code, 200)
        self.assertEqual(strategy_response.status_code, 200)
        self.assertNotContains(strategy_response, "Officer Actions")


class ForbiddenPageTests(TestCase):
    """The refusal names the missing requirement and offers no dead end.

    The workspace shell still renders around the message, so the sidebar keeps
    its navigation links; what this class pins is the page's return action,
    which is the link the refusal owns.
    """

    def setUp(self):
        self.role_less = User.objects.create_user(
            username="role-less", password="role-less-password"
        )
        self.manager = User.objects.create_user(
            username="manager",
            password="manager-password",
            role=User.Role.MANAGER,
        )

    def test_role_less_refusal_points_at_the_profile(self):
        self.client.force_login(self.role_less)

        response = self.client.get(reverse("reporting:reports_index"))

        self.assertEqual(response.status_code, 403)
        self.assertContains(response, "an assigned role", status_code=403)
        self.assertContains(response, reverse("profile"), status_code=403)
        self.assertNotContains(response, "Back to Dashboard", status_code=403)

    def test_role_holding_refusal_keeps_the_dashboard_link(self):
        self.client.force_login(self.manager)

        response = self.client.get(reverse("create_borrower"))

        self.assertEqual(response.status_code, 403)
        self.assertContains(response, "Back to Dashboard", status_code=403)
        self.assertContains(response, reverse("dashboard"), status_code=403)
