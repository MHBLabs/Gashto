"""One-time verified load into a freshly migrated private Postgres database."""
import os
import sys
from pathlib import Path

import django
from django.conf import settings
from django.core.management.color import no_style
from django.db import connections, transaction
from django.apps import apps
from psycopg import sql

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
source = Path("/source.sqlite3")
if not source.is_file() or sys.argv[1:] not in (["--verify"], ["--import-fresh"]):
    raise SystemExit("Mount the checked snapshot and choose --verify or --import-fresh.")
settings.DATABASES["source"] = {"ENGINE": "django.db.backends.sqlite3",
    "NAME": "file:/source.sqlite3?mode=ro&immutable=1", "OPTIONS": {"uri": True}}
django.setup()
db = connections["default"]
if db.vendor != "postgresql":
    raise SystemExit("PostgreSQL required.")
models = list(apps.get_models(include_auto_created=True))
tables = {m._meta.db_table for m in models}
for alias in ("default", "source"):
    if set(connections[alias].introspection.table_names()) != tables | {"django_migrations"}:
        raise SystemExit("Unexpected table set.")


def records(model, alias):
    return list(model._base_manager.using(alias).order_by("pk").values_list(
        *(f.attname for f in model._meta.local_concrete_fields)))


def execute():
    total = 0
    with transaction.atomic(), db.cursor() as cur:
        if sys.argv[1] == "--import-fresh":
            names = sql.SQL(",").join(map(sql.Identifier, sorted(tables)))
            cur.execute(sql.SQL("LOCK TABLE {} IN ACCESS EXCLUSIVE MODE").format(names))
            for model in models:
                if model._meta.label not in {"auth.Permission", "contenttypes.ContentType",
                                              "search.Category", "search.Subcategory"}:
                    if model._base_manager.exists():
                        raise SystemExit("Target contains data. Refusing import.")
            cur.execute(sql.SQL("TRUNCATE {}").format(names))
            for model in models:
                fields = model._meta.local_concrete_fields
                query = sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(
                    sql.Identifier(model._meta.db_table),
                    sql.SQL(",").join(sql.Identifier(f.column) for f in fields),
                    sql.SQL(",").join(sql.Placeholder() for f in fields))
                rows = records(model, "source")
                if rows:
                    cur.executemany(query, [
                        [f.get_db_prep_save(value, db) for f, value in zip(fields, row)]
                        for row in rows])
            cur.execute("SET CONSTRAINTS ALL IMMEDIATE")
        for model in models:
            before = records(model, "source")
            if before != records(model, "default"):
                raise SystemExit("Mismatch: " + model._meta.label)
            total += len(before)
        if sys.argv[1] == "--import-fresh":
            for query in db.ops.sequence_reset_sql(no_style(), models):
                cur.execute(query)
    print("Verified", len(models), "tables and", total, "rows including relationships.")


try:
    execute()
except Exception as exc:
    raise SystemExit("Transfer failed: " + type(exc).__name__ + " " +
                     str(getattr(exc.__cause__, "sqlstate", ""))) from None
