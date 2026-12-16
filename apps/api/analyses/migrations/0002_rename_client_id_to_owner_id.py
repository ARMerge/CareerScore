# Generated for ADR 0004/0011 per-user ownership isolation

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("analyses", "0001_initial"),
    ]

    operations = [
        migrations.RenameField(
            model_name="careeranalysis",
            old_name="client_id",
            new_name="owner_id",
        ),
        migrations.AlterField(
            model_name="careeranalysis",
            name="owner_id",
            field=models.CharField(db_index=True, max_length=128),
        ),
    ]
