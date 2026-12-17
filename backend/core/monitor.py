"""Fail if periodic dispatch stops reaching workers."""
import os
import django
from django.core.cache import cache

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
django.setup()
for job in ("expire_reservations", "dispatch_notifications"):
    if not cache.get("job-" + job):
        raise SystemExit("Waiting for successful execution of " + job)
