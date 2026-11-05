from django.db import migrations


SERVICE_CATALOG = {
    'Car': [
        ('Periodic service', '1999.00'),
        ('AC service and repair', '1499.00'),
        ('Denting and painting', '2999.00'),
        ('Car spa and cleaning', '799.00'),
        ('Tyres and wheel care', '699.00'),
        ('Battery', '2499.00'),
        ('Vehicle inspection', '499.00'),
    ],
    'Bike': [
        ('Periodic service', '599.00'),
        ('Oil change', '349.00'),
        ('Brake service', '499.00'),
        ('Chain and sprocket', '399.00'),
        ('Tyres and wheel care', '349.00'),
        ('Battery', '1199.00'),
        ('Wash and polish', '299.00'),
        ('Engine diagnostics', '499.00'),
    ],
    'Truck': [
        ('Periodic service', '3499.00'),
        ('Air brake service', '2499.00'),
        ('Clutch and gearbox', '4999.00'),
        ('Tyres and alignment', '1999.00'),
        ('Battery', '3999.00'),
        ('Breakdown assistance', '1500.00'),
        ('Pre-trip inspection', '799.00'),
    ],
    'Auto Rickshaw': [
        ('Periodic service', '799.00'),
        ('Engine tune-up', '999.00'),
        ('Brake service', '399.00'),
        ('Clutch and gearbox', '599.00'),
        ('Battery', '1999.00'),
        ('Tyres', '499.00'),
        ('Electrical and lights', '399.00'),
        ('Body repair and paint', '999.00'),
    ],
}


def seed_service_catalog(apps, schema_editor):
    VehicleType = apps.get_model('website', 'VehicleType')
    Service = apps.get_model('website', 'Service')
    database = schema_editor.connection.alias

    for vehicle_name, services in SERVICE_CATALOG.items():
        vehicle_type, _ = VehicleType.objects.using(database).get_or_create(
            name=vehicle_name,
        )
        for service_name, starting_price in services:
            Service.objects.using(database).get_or_create(
                vehicle_type=vehicle_type,
                name=service_name,
                defaults={'starting_price': starting_price},
            )


class Migration(migrations.Migration):

    dependencies = [
        ('website', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(seed_service_catalog, migrations.RunPython.noop),
    ]
