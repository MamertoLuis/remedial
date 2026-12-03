"""Business dates are Philippine calendar dates, not the server's date (SEC-11).

`USE_TZ = True` stores UTC instants, which are correct. What was wrong is
deriving a calendar date from them with ``timezone.now().date()``: that answers
in UTC, so for eight hours of every Philippine evening a record created "today"
in Manila is stored against yesterday's date. The derivation now uses
``timezone.localdate()``, which is ``Asia/Manila`` whatever the server's own
timezone is.

Both frozen instants below are chosen so the expectation is explicit: the first
is inside a Philippine day, the second crosses midnight in UTC.
"""

from datetime import date, datetime
from datetime import timezone as dt_timezone
from decimal import Decimal
from unittest import mock

from django.test import TestCase

from account_master.models import Borrower, LoanAccount
from account_master.services.escalation_service import start_escalation
from users.tests.helpers import make_user


class BankingDateTests(TestCase):
    """A stored business date follows the Manila calendar, not the server clock."""

    @classmethod
    def setUpTestData(cls):
        borrower = Borrower.objects.create(
            borrower_id="B-DATE-001",
            borrower_type="PERSON",
            full_name="Banco Date",
            primary_address="1 Manila Bay",
        )
        cls.account = LoanAccount.objects.create(
            loan_id="L-DATE-001",
            borrower=borrower,
            booking_date=date(2026, 1, 1),
            maturity_date=date(2027, 1, 1),
            original_principal=Decimal("100000.00"),
            interest_rate=Decimal("0.05"),
            loan_type="Personal",
        )
        cls.user = make_user(username="date-officer")

    def _escalate_at(self, instant):
        with mock.patch("django.utils.timezone.now", return_value=instant):
            state, created = start_escalation(self.account, user=self.user)
        self.assertTrue(created)
        return state

    def test_evening_philippine_record_stores_the_philippine_date(self):
        # 17:00 PHT is 09:00 UTC on the same calendar day.
        state = self._escalate_at(
            datetime(2026, 12, 3, 9, 0, tzinfo=dt_timezone.utc)
        )

        self.assertEqual(state.stage_started_on, date(2026, 12, 3))

    def test_record_across_a_utc_midnight_stores_the_philippine_date(self):
        # 07:00 PHT on 2026-12-04 is 23:00 UTC on 2026-12-03. Deriving from the
        # server's UTC date stored the 3rd - a day in the past - which is the
        # defect this pins.
        state = self._escalate_at(
            datetime(2026, 12, 3, 23, 0, tzinfo=dt_timezone.utc)
        )

        self.assertEqual(state.stage_started_on, date(2026, 12, 4))
