"""Close ladders that predate the litigation closure.

Entries approved before ``approve_litigation_entry`` started closing the ladder
left the account escalating while in litigation. This backfills the closure so
the invariant holds on existing databases too; it is a no-op where no such
account exists.

Reverse is deliberately a no-op: reopening a ladder that history has already
closed would contradict the "approval ends the ladder" rule.
"""

from django.db import migrations


def close_ladders_for_approved_litigation(apps, schema_editor):
    LitigationEntry = apps.get_model("account_master", "LitigationEntry")
    EscalationState = apps.get_model("account_master", "EscalationState")

    approved_account_ids = (
        LitigationEntry.objects.filter(status="APPROVED")
        .values_list("account_id", flat=True)
        .distinct()
    )
    for account_id in approved_account_ids:
        EscalationState.objects.filter(
            account_id=account_id,
            status__in=["PENDING", "ACTIVE", "PAUSED"],
        ).update(
            status="CLOSED",
            closed_reason="litigation",
            next_notice_due=None,
        )


class Migration(migrations.Migration):

    dependencies = [
        ("account_master", "0005_alter_escalationstate_closed_reason"),
    ]

    operations = [
        migrations.RunPython(
            close_ladders_for_approved_litigation, migrations.RunPython.noop
        ),
    ]
