from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [("talks", "0001_initial")]
    operations = [
        migrations.RunSQL(
            "CREATE VIRTUAL TABLE slide_fts USING fts5("
            "talk_id UNINDEXED, slide_id UNINDEXED, title, body, tokenize='unicode61 remove_diacritics 2')",
            "DROP TABLE slide_fts",
        )
    ]
