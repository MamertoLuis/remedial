"""
Reference data that arrives through migrations, not through a seeder.

The escalation ladder template and the strategy action catalogs are created by
``account_master/migrations/0003_seed_reference_data.py`` when the test database
is built. These tests therefore read rows they did not create: a future test
class that subclasses ``TransactionTestCase`` (or enables ``serialized_rollback``)
flushes the database between tests and must re-seed before asserting anything
here, otherwise the suite becomes order-dependent.
"""

import datetime
import importlib
from decimal import Decimal

import django
from django.test import TestCase

from account_master.models import (
    EscalationStage,
    Notice,
    StrategyAction,
    StrategyActionCatalogEntry,
)
from account_master.services import strategy_service
from account_master.tests.tests_strategy_framework import (
    make_account,
    make_strategy,
    make_users,
)
from compromise_agreement.models import CompromiseAgreement

MIGRATION = "account_master.migrations.0003_seed_reference_data"
CATALOG_ROWS = 36
RESCIND_CODES = ("CP-RESCIND", "RS-RESCIND")


def seed_migration():
    """Import the data migration module by name (its name starts with digits)."""
    return importlib.import_module(MIGRATION)


class StageSeedTests(TestCase):
    """The ladder template ships with the schema and never reverts a tuning."""

    def test_seed_is_idempotent(self):
        migration = seed_migration()
        migration.seed_stages(django.apps.apps, None)
        migration.seed_stages(django.apps.apps, None)
        self.assertEqual(EscalationStage.objects.count(), 3)

    def test_seed_preserves_an_edited_duration_and_fills_gaps(self):
        migration = seed_migration()

        tuned = EscalationStage.objects.get(stage_no=2)
        tuned.duration_days = 45
        tuned.save(update_fields=["duration_days"])

        EscalationStage.objects.filter(stage_no=3).delete()

        migration.seed_stages(django.apps.apps, None)

        tuned.refresh_from_db()
        self.assertEqual(tuned.duration_days, 45)
        self.assertTrue(
            EscalationStage.objects.filter(stage_no=3, is_terminal=True).exists()
        )
        self.assertEqual(EscalationStage.objects.count(), 3)


class CatalogSeedTests(TestCase):
    """The six catalogs ship with the schema and never revert a tuning."""

    def test_catalogs_cover_every_strategy_type(self):
        entries = StrategyActionCatalogEntry.objects.all()
        self.assertEqual(entries.count(), CATALOG_ROWS)
        self.assertEqual(
            set(entries.values_list("strategy_type", flat=True)),
            {
                "Intensive Collection",
                "Restructuring",
                "Compromise",
                "Foreclosure",
                "Legal Action",
                "Write-Off",
            },
        )
        for code in RESCIND_CODES:
            self.assertTrue(entries.filter(code=code).exists(), code)

    def test_seed_preserves_an_edited_entry_and_fills_gaps(self):
        migration = seed_migration()

        tuned = StrategyActionCatalogEntry.objects.get(code="CP-FULL")
        tuned.name = "Full Settlement (tuned)"
        tuned.requires_approval = False
        tuned.save(update_fields=["name", "requires_approval"])

        StrategyActionCatalogEntry.objects.filter(code="WO-AGENCY").delete()

        migration.seed_catalogs(django.apps.apps, None)

        tuned.refresh_from_db()
        self.assertEqual(tuned.name, "Full Settlement (tuned)")
        self.assertFalse(tuned.requires_approval)
        self.assertTrue(StrategyActionCatalogEntry.objects.filter(code="WO-AGENCY").exists())
        self.assertEqual(StrategyActionCatalogEntry.objects.count(), CATALOG_ROWS)


class RescindTemplateReachabilityTests(TestCase):
    """Declaring a failed arrangement opens the catalog's gated rescind action."""

    def setUp(self):
        self.account = make_account()
        self.officer, _, _ = make_users()

    def _arrangement(self, strategy_type):
        strategy = make_strategy(self.account, strategy_type=strategy_type)
        CompromiseAgreement.objects.create(
            strategy=strategy,
            account=self.account,
            original_total_exposure=Decimal("10000.00"),
            approved_compromise_amount=Decimal("5000.00"),
            approval_level="MANAGER",
            approval_date=strategy.strategy_start_date,
            status="ACTIVE",
        )
        return strategy

    def test_compromise_failure_opens_the_compromise_rescind_action(self):
        strategy = self._arrangement("Compromise")
        strategy_service.declare_failure(strategy=strategy, officer=self.officer)

        action = strategy.actions.first()
        self.assertIsNotNone(action)
        self.assertEqual(action.catalog_entry.code, "CP-RESCIND")
        self.assertEqual(action.status, StrategyAction.ActionStatus.PENDING_APPROVAL)

    def test_restructuring_failure_opens_the_restructuring_rescind_action(self):
        strategy = self._arrangement("Restructuring")
        strategy_service.declare_failure(strategy=strategy, officer=self.officer)

        action = strategy.actions.first()
        self.assertIsNotNone(action)
        self.assertEqual(action.catalog_entry.code, "RS-RESCIND")
        self.assertEqual(action.status, StrategyAction.ActionStatus.PENDING_APPROVAL)


class ReverseSeedTests(TestCase):
    """Reversing the seed removes only rows recorded history does not use."""

    def setUp(self):
        self.account = make_account()
        self.officer, _, _ = make_users()

    def test_reverse_keeps_referenced_rows_and_removes_the_rest(self):
        stage_two = EscalationStage.objects.get(stage_no=2)
        notice = Notice.objects.create(
            account=self.account,
            stage=stage_two,
            issued_on=datetime.date(2026, 12, 1),
            method="Letter",
        )

        strategy = make_strategy(self.account)
        action = strategy_service.select_action(
            strategy=strategy,
            catalog_entry=StrategyActionCatalogEntry.objects.get(code="IC-CALL"),
            officer=self.officer,
        )

        migration = seed_migration()
        # Neither call may raise ProtectedError, and neither may blank a
        # recorded reference (design D3).
        migration.unseed_catalogs(django.apps.apps, None)
        migration.unseed_stages(django.apps.apps, None)

        self.assertTrue(EscalationStage.objects.filter(pk=stage_two.pk).exists())
        self.assertTrue(StrategyActionCatalogEntry.objects.filter(code="IC-CALL").exists())

        self.assertFalse(EscalationStage.objects.filter(stage_no=1).exists())
        self.assertFalse(StrategyActionCatalogEntry.objects.filter(code="WO-APPROVAL").exists())

        notice.refresh_from_db()
        self.assertEqual(notice.stage_id, stage_two.pk)
        action.refresh_from_db()
        self.assertEqual(action.catalog_entry.code, "IC-CALL")

    def test_reverse_keeps_an_administrator_edited_row(self):
        tuned = EscalationStage.objects.get(stage_no=3)
        tuned.label = "Final Notice"
        tuned.save(update_fields=["label"])

        seed_migration().unseed_stages(django.apps.apps, None)

        self.assertTrue(EscalationStage.objects.filter(pk=tuned.pk).exists())


class FreshlyMigratedDatabaseTests(TestCase):
    """The rows are here because migrations ran; no test seeds them first."""

    def test_ladder_and_catalogs_exist_without_any_seeding_call(self):
        self.assertEqual(EscalationStage.objects.count(), 3)
        self.assertEqual(StrategyActionCatalogEntry.objects.count(), CATALOG_ROWS)
        self.assertEqual(EscalationStage.objects.filter(is_terminal=True).count(), 1)
