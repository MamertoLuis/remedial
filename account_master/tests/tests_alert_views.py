from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from account_master.models import Alert, Borrower, LoanAccount
from datetime import date, timedelta
from decimal import Decimal
from users.tests.helpers import make_user

User = get_user_model()


class AlertListViewTests(TestCase):
    """Test cases for alert list view."""

    def setUp(self):
        self.client = Client()
        self.user = make_user(
            username="testuser", email="testuser@example.com", password="testpassword"
        )

        # Create test borrower
        self.borrower = Borrower.objects.create(
            borrower_id="B001",
            full_name="John Doe",
            borrower_type="PERSON",
            primary_address="123 Main St",
        )

        # Create test loan account
        self.loan_account = LoanAccount.objects.create(
            loan_id="LA001",
            borrower=self.borrower,
            booking_date=date.today() - timedelta(days=365),
            maturity_date=date.today() + timedelta(days=300),
            original_principal=Decimal("100000.00"),
            interest_rate=Decimal("0.05"),
            loan_type="Personal",
            status="PERFORMING",
        )

        # Create test alerts
        self.alert1 = Alert.objects.create(
            alert_type=Alert.AlertType.CRITICAL,
            title="Critical Alert",
            message="This is critical",
            entity_type=Alert.EntityType.ACCOUNT,
            entity_id=self.loan_account.loan_id,
            severity=Alert.Severity.HIGH,
            status=Alert.Status.NEW,
            assigned_to=self.user,
            created_by=self.user,
        )

        self.alert2 = Alert.objects.create(
            alert_type=Alert.AlertType.WARNING,
            title="Warning Alert",
            message="This is a warning",
            entity_type=Alert.EntityType.ACCOUNT,
            entity_id=self.loan_account.loan_id,
            severity=Alert.Severity.MEDIUM,
            status=Alert.Status.ACKNOWLEDGED,
            assigned_to=self.user,
            created_by=self.user,
        )

    def test_alert_list_page_loads(self):
        """Test that the alert list page loads successfully."""
        # Login user
        self.client.force_login(self.user)

        # Get alert list page
        response = self.client.get(reverse("alert_list"))

        # Check response
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, ">Alerts</h1>")
        self.assertContains(response, "Critical Alert")
        self.assertContains(response, "Warning Alert")

    def test_alert_list_filtering(self):
        """Test that alert filtering works."""
        # Login user
        self.client.force_login(self.user)

        # Filter by critical alerts only
        response = self.client.get(reverse("alert_list") + "?alert_type=CRITICAL")

        # Check response
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Critical Alert")
        self.assertNotContains(response, "Warning Alert")

    def test_alert_list_unauthenticated(self):
        """Test that unauthenticated users are redirected to login."""
        # Get alert list page without login
        response = self.client.get(reverse("alert_list"))

        # Should be redirected to login
        self.assertEqual(response.status_code, 302)


class BulkAlertRouteTests(TestCase):
    """SEC-17: each bulk alert action has exactly one reachable path."""

    def setUp(self):
        self.client = Client()
        self.user = make_user(
            username="bulk-tester", password="bulk-tester-password"
        )
        self.client.force_login(self.user)
        self.alert = Alert.objects.create(
            title="Bulk alert",
            message="Needs a bulk action.",
            entity_type="ACCOUNT",
        )

    def test_bulk_names_resolve_to_distinct_paths(self):
        paths = {
            reverse("api_bulk_acknowledge"): "api_bulk_acknowledge",
            reverse("api_bulk_resolve"): "api_bulk_resolve",
            reverse("api_bulk_dismiss"): "api_bulk_dismiss",
        }

        self.assertEqual(len(paths), 3, msg="bulk alert paths are not distinct")
        for path in paths:
            self.assertTrue(path.startswith("/api/alerts/bulk/"), msg=path)

    def test_bulk_names_do_not_shadow_single_alert_routes(self):
        self.assertNotEqual(
            reverse("api_bulk_acknowledge"), reverse("api_acknowledge_alert")
        )
        self.assertNotEqual(reverse("api_bulk_resolve"), reverse("api_resolve_alert"))
        self.assertNotEqual(reverse("api_bulk_dismiss"), reverse("api_dismiss_alert"))

    def test_post_reaches_the_bulk_handler(self):
        for index, name in enumerate(
            ("api_bulk_acknowledge", "api_bulk_resolve", "api_bulk_dismiss")
        ):
            with self.subTest(route=name):
                # A fresh alert per action: each action consumes the alert.
                alert = Alert.objects.create(
                    title=f"Bulk alert {index}",
                    message="Needs a bulk action.",
                    entity_type="ACCOUNT",
                )
                response = self.client.post(
                    reverse(name), {"alert_ids[]": [alert.pk], "reason": "bulk"}
                )

                self.assertEqual(response.status_code, 200)
                self.assertIn("success", response.json())
