from datetime import datetime, time

from django.db import migrations
from django.utils import timezone


def backfill_completed_at(apps, schema_editor):
    Booking = apps.get_model('website', 'Booking')
    database = schema_editor.connection.alias
    for booking in Booking.objects.using(database).filter(
        status='completed',
        completed_at__isnull=True,
    ).iterator():
        completed_at = timezone.make_aware(
            datetime.combine(booking.service_date, time.min),
            timezone.get_default_timezone(),
        )
        Booking.objects.using(database).filter(pk=booking.pk).update(completed_at=completed_at)


class Migration(migrations.Migration):

    dependencies = [
        ('website', '0006_booking_completed_at_warrantyclaim'),
    ]

    operations = [
        migrations.RunPython(backfill_completed_at, migrations.RunPython.noop),
    ]
