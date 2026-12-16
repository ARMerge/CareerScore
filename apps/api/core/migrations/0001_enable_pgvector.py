"""Enable PostgreSQL pgvector extension when running on PostgreSQL (ADR 0008)."""

from __future__ import annotations

from django.db import migrations


def _enable_pgvector(apps, schema_editor) -> None:
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute("CREATE EXTENSION IF NOT EXISTS vector;")


def _disable_pgvector(apps, schema_editor) -> None:
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute("DROP EXTENSION IF EXISTS vector;")


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.RunPython(_enable_pgvector, reverse_code=_disable_pgvector),
    ]
