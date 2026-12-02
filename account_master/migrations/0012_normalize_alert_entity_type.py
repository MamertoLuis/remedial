"""Normalize the stored ``Alert.entity_type`` typo ``REMEDIAl_STRATEGY``.

The choice value carried a lowercase ``l``, so it is user-visible in alert
filters. ``0011_alter_alert_entity_type`` fixes the choice; this migration
rewrites the rows that were stored under the old value so they keep matching.
"""

from django.db import migrations

OLD_VALUE = "REMEDIAl_STRATEGY"
NEW_VALUE = "REMEDIAL_STRATEGY"


def forwards(apps, schema_editor):
    Alert = apps.get_model("account_master", "Alert")
    Alert.objects.filter(entity_type=OLD_VALUE).update(entity_type=NEW_VALUE)


def backwards(apps, schema_editor):
    Alert = apps.get_model("account_master", "Alert")
    Alert.objects.filter(entity_type=NEW_VALUE).update(entity_type=OLD_VALUE)


class Migration(migrations.Migration):

    dependencies = [
        ("account_master", "0011_alter_alert_entity_type"),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
