"""Start a disposable test instance. This entry point never uses the working database."""
import os
import secrets
import sys
import tempfile
from pathlib import Path
from datetime import time, timedelta

root = Path(__file__).resolve().parents[1]
private = root / ".private"
private.mkdir(exist_ok=True)
sys.path.insert(0, str(root / "backend/core"))
os.environ.update(DJANGO_SETTINGS_MODULE="core.settings", GASHTO_ENV="development",
                  SECRET_KEY=secrets.token_urlsafe(64), OTP_SECRET=secrets.token_urlsafe(64),
                  EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend", SMS_PROVIDER="",
                  WEB_ORIGINS="http://127.0.0.1:5187", PGDATABASE="",
                  ALLOWED_HOSTS="localhost,127.0.0.1")
folder = Path(tempfile.mkdtemp(prefix="e2e-", dir=private))
os.environ["GASHTO_DB"] = str(folder / "fixtures.sqlite3")

import django
django.setup()
from django.conf import settings
from django.contrib.auth.models import User
from django.core.management import call_command
from django.utils import timezone
from businesses.models import Business
from search.models import Category, Location
from reservations.models import ReservationSettings
from reservations.services import create_slot
from events.models import Event

if (settings.DATABASES["default"]["ENGINE"] != "django.db.backends.sqlite3" or
        Path(settings.DATABASES["default"]["NAME"]).resolve() != folder / "fixtures.sqlite3"):
    raise RuntimeError("The browser test requires a fresh, isolated SQLite database.")
settings.MEDIA_ROOT = folder / "media"
call_command("migrate", interactive=False, verbosity=0)
owner = User.objects.create_user(username="venue")
Business.objects.create(user=owner, name="گردش", status="APPROVED")
password = os.environ.pop("E2E_PASSWORD")
User.objects.create_user(username="tester", password=password)
User.objects.create_user(username="manager", password=password)
Business.objects.create(user=User.objects.get(username="manager"), name="سفر", status="APPROVED")
category = Category.objects.first()
for index, name in enumerate(("باغ نارنج", "خانهٔ هنر", "کافه آبان", "باغ کتاب")):
    place = Location.objects.create(name=name, category=category, city="تهران", address="خیابان بهار",
                                    owner=owner, price_range_min=10000, price_range_max=50000,
                                    open_time=time(9), close_time=time(21))
    ReservationSettings.objects.create(location=place, enabled=True)
    day = timezone.localdate() + timedelta(days=3)
    create_slot(owner, location=place.pk, date=day, start_time=time(13))
    Event.objects.create(location=place, title="پیاده‌روی " + name, creator=owner, budget=25000,
                         date=day, time=time(15))
call_command("runserver", "127.0.0.1:8097", use_reloader=False, use_threading=True, insecure_serving=True)
