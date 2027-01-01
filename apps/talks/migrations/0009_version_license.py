from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('talks', '0008_speakers'),
    ]

    operations = [
        migrations.AddField(
            model_name='version',
            name='license',
            field=models.CharField(blank=True, db_default='', default='', max_length=16),
        ),
    ]
