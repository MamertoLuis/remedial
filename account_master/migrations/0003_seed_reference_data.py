"""
Restore the reference data that the migration squash in ``74c8ad3`` dropped.

The squash regenerated ``0001_initial``/``0002_initial`` from the models and
deleted the intervening files. Schema survived; these two ``RunPython`` data
seeds did not, so a freshly migrated database holds no escalation ladder and no
strategy action catalog, and ``start_escalation`` raises before it can open a
position.

The values are the ones deleted ``0004_seed_escalation_stages`` and
``0006_seed_strategy_action_catalogs`` wrote, kept inline because a migration
must be self-contained: importing the rows from a live module would let a later
edit rewrite what this migration historically did.

Two deliberate differences from the deleted files:

* Stages are matched with ``get_or_create`` (the deleted ``0004`` used
  ``update_or_create``). Durations are documented as tunable in Django admin, so
  re-running this seed fills gaps and never reverts an administrator's edit.
  Existing deployments already hold these rows, and every ``migrate`` after this
  change re-runs the operation against them.
* The reverse is selective. ``EscalationState.current_stage`` and
  ``Notice.stage`` are ``SET_NULL``, and ``StrategyAction.catalog_entry`` is
  ``PROTECT``: a blind delete would blank the stage a recorded notice pointed at
  or raise ``ProtectedError``. Only unreferenced rows whose values still match
  the seed are removed, so history keeps its meaning and an edited row is left
  alone.

Squash rule (see ``docs/TECHNICAL-MANUAL.md``): a hand-rolled squash must
preserve or re-home every ``RunPython`` operation. ``makemigrations --check``
compares model state only and cannot detect a dropped data operation; the
enforcement is ``account_master/tests/tests_reference_data.py``.
"""

from django.db import migrations

# The fixed escalation ladder template (First Demand -> Warning -> Legal Intent).
STAGES = [
    {
        "stage_no": 1,
        "label": "First Demand",
        "duration_days": 30,
        "is_terminal": False,
    },
    {
        "stage_no": 2,
        "label": "Warning",
        "duration_days": 30,
        "is_terminal": False,
    },
    {
        "stage_no": 3,
        "label": "Legal Intent",
        "duration_days": 30,
        "is_terminal": True,
    },
]

# (strategy_type, code, name, requires_approval, ordering)
#
# Base action lists mirror the spec scenarios for ``strategy-actions``; every
# approval-gated classification follows design D3: financial, legal and
# contractual commitments are gated; communication/field actions are not.
# RESCIND templates live in the Compromise / Restructuring catalogs so the
# officer-declared-failure flow reuses the catalog template/instance pattern.
CATALOG = [
    # Intensive Collection - communication/field actions, agency is a contract
    ("Intensive Collection", "IC-CALL", "Call", False, 10),
    ("Intensive Collection", "IC-SMS", "SMS and Reminder", False, 20),
    ("Intensive Collection", "IC-LETTER", "Collection Letter / Demand Notice", False, 30),
    ("Intensive Collection", "IC-VISIT", "Personal Visit", False, 40),
    ("Intensive Collection", "IC-FIELD", "Field Collection", False, 50),
    ("Intensive Collection", "IC-GUARANTOR", "Guarantor Collection", False, 60),
    ("Intensive Collection", "IC-AGENCY", "Agency Engagement", True, 70),
    # Restructuring - every term change commits the bank contractually
    ("Restructuring", "RS-EXTENSION", "Term Extension", True, 10),
    ("Restructuring", "RS-AMORTIZATION", "Amortization Revision", True, 20),
    ("Restructuring", "RS-FREQUENCY", "Payment Frequency Change", True, 30),
    ("Restructuring", "RS-MORATORIUM", "Moratorium", True, 40),
    ("Restructuring", "RS-REVISION", "Interest / Penalty Revision", True, 50),
    ("Restructuring", "RS-SECURITY", "Additional Security", True, 60),
    ("Restructuring", "RS-CONSOLIDATION", "Consolidation", True, 70),
    ("Restructuring", "RS-RESCIND", "Rescind Arrangement", True, 80),
    # Compromise - settlements commit bank funds; rescind closes a failed one
    ("Compromise", "CP-FULL", "Full Settlement", True, 10),
    ("Compromise", "CP-PARTIAL-CONDONATION", "Partial Settlement with Condonation", True, 20),
    ("Compromise", "CP-INSTALLMENT", "Installment Settlement", True, 30),
    ("Compromise", "CP-DISCOUNTED", "Discounted Settlement", True, 40),
    ("Compromise", "CP-ASSET-PROCEEDS", "Settlement via Asset Sale Proceeds", True, 50),
    ("Compromise", "CP-RESCIND", "Rescind Agreement", True, 60),
    # Collateral Recovery (Foreclosure) - legal/settlement procedures
    ("Foreclosure", "CR-SURRENDER", "Voluntary Surrender", False, 10),
    ("Foreclosure", "CR-EXTRAJUDICIAL", "Extrajudicial Foreclosure", True, 20),
    ("Foreclosure", "CR-JUDICIAL", "Judicial Foreclosure", True, 30),
    ("Foreclosure", "CR-REPOSSESSION", "Repossession", True, 40),
    ("Foreclosure", "CR-DISPOSAL", "Acquisition and Disposal", True, 50),
    # Legal Action - legal procedures; final demand is a communication
    ("Legal Action", "LA-FINAL-DEMAND", "Final Demand", False, 10),
    ("Legal Action", "LA-COUNSEL", "Counsel Referral", True, 20),
    ("Legal Action", "LA-FILING", "Case Filing", True, 30),
    ("Legal Action", "LA-FORECLOSURE-PROCEEDINGS", "Foreclosure Proceedings", True, 40),
    ("Legal Action", "LA-JUDGMENT-ENFORCEMENT", "Judgment Enforcement", True, 50),
    ("Legal Action", "LA-ASSET-EXECUTION", "Asset Execution", True, 60),
    # Write-Off - booking/write-off approvals and post-write-off recovery
    ("Write-Off", "WO-APPROVAL", "Write-Off Approval", True, 10),
    ("Write-Off", "WO-AGENCY", "Agency Endorsement", True, 20),
    ("Write-Off", "WO-CONTINUED-COLLECTION", "Continued Collection", False, 30),
    ("Write-Off", "WO-RECOVERY-MONITORING", "Recovery Monitoring", False, 40),
]


def seed_stages(apps, schema_editor):
    """Provision the ladder template, filling only the stages that are missing."""
    EscalationStage = apps.get_model("account_master", "EscalationStage")
    for stage in STAGES:
        EscalationStage.objects.get_or_create(
            stage_no=stage["stage_no"],
            defaults={
                "label": stage["label"],
                "duration_days": stage["duration_days"],
                "is_terminal": stage["is_terminal"],
            },
        )


def unseed_stages(apps, schema_editor):
    """Remove seeded stages that no escalation state or notice references."""
    EscalationStage = apps.get_model("account_master", "EscalationStage")
    EscalationState = apps.get_model("account_master", "EscalationState")
    Notice = apps.get_model("account_master", "Notice")

    for stage in STAGES:
        row = EscalationStage.objects.filter(
            stage_no=stage["stage_no"],
            label=stage["label"],
            duration_days=stage["duration_days"],
            is_terminal=stage["is_terminal"],
        ).first()
        if row is None:
            continue
        if EscalationState.objects.filter(current_stage=row).exists():
            continue
        if Notice.objects.filter(stage=row).exists():
            continue
        row.delete()


def seed_catalogs(apps, schema_editor):
    """Provision the six action catalogs, filling only the entries that are missing."""
    StrategyActionCatalogEntry = apps.get_model(
        "account_master", "StrategyActionCatalogEntry"
    )
    for strategy_type, code, name, requires_approval, ordering in CATALOG:
        StrategyActionCatalogEntry.objects.get_or_create(
            strategy_type=strategy_type,
            code=code,
            defaults={
                "name": name,
                "requires_approval": requires_approval,
                "ordering": ordering,
            },
        )


def unseed_catalogs(apps, schema_editor):
    """Remove seeded catalog entries that no strategy action references."""
    StrategyActionCatalogEntry = apps.get_model(
        "account_master", "StrategyActionCatalogEntry"
    )
    StrategyAction = apps.get_model("account_master", "StrategyAction")

    for strategy_type, code, name, requires_approval, ordering in CATALOG:
        row = StrategyActionCatalogEntry.objects.filter(
            strategy_type=strategy_type,
            code=code,
            name=name,
            requires_approval=requires_approval,
            ordering=ordering,
        ).first()
        if row is None:
            continue
        if StrategyAction.objects.filter(catalog_entry=row).exists():
            continue
        row.delete()


class Migration(migrations.Migration):

    dependencies = [
        ("account_master", "0002_initial"),
    ]

    operations = [
        migrations.RunPython(seed_stages, unseed_stages),
        migrations.RunPython(seed_catalogs, unseed_catalogs),
    ]
