"""Exercise SQLite -> PostgreSQL and the full suite using only synthetic rows.

Requires Docker Desktop's local Linux context and an existing postgres:17-alpine
image. No host files are mounted. The disposable cluster runs entirely in RAM.
"""
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "backend/core"
DOCKER_BIN = shutil.which("docker")
DOCKER = [DOCKER_BIN, "--context", "desktop-linux"]
APPS = ["auth.group", "auth.user", "accounts.Profile", "accounts.VerifiedContact",
        "search", "events", "ratings", "plans", "travelogues", "businesses",
        "reservations", "saved", "notifications"]
FIXTURES = """
from datetime import time, timedelta
from django.contrib.auth.models import User
from django.utils import timezone
from search.models import Category, Location
from events.models import Event
from ratings.models import Rating
from businesses.models import Business
from reservations.models import ReservationSettings
from reservations.services import create_slot, reserve
from plans.models import Plan, PlanLocation
from saved.models import SavedItem
from travelogues.models import Travelogue
owner = User.objects.create_user(username="owner")
user = User.objects.create_user(username="customer")
business = Business.objects.create(name="sample", user=owner, status="APPROVED")
a, b = [Location.objects.create(name=name, owner=owner, city="Tehran", address="test",
                                category=Category.objects.first()) for name in ("alpha","beta")]
day = timezone.localdate() + timedelta(days=2)
event = Event.objects.create(location=a, title="visit", date=day, time=time(13), budget=0, creator=owner)
event.participants.add(user)
Rating.objects.create(user=user,event=event,score=4)
plan = Plan.objects.create(title="plan", owner=user)
PlanLocation.objects.create(plan=plan, location=b, position=0)
PlanLocation.objects.create(plan=plan, location=a, position=1)
Travelogue.objects.create(author=user, location=b, title="old", body="demo",
                          experience_date=timezone.localdate(), rating=5)
SavedItem.objects.create(user=user, plan=plan)
ReservationSettings.objects.create(location=a, enabled=True)
slot=create_slot(owner,location=a.pk,date=day,start_time=time(13),event=event.pk)
reserve(user,slot=slot.pk,event=event.pk,guests=3,key="sample")
"""


def run(*cmd, env):
    # Only this interpreter and the local Docker CLI receive fixed argument vectors.
    if cmd[0] not in {sys.executable, DOCKER_BIN} or not Path(cmd[0]).is_absolute():
        raise RuntimeError("Unexpected executable")
    return subprocess.run(cmd, shell=False, check=True, env=env, cwd=CORE, stdout=subprocess.PIPE,
                          text=True, encoding="utf-8").stdout.strip()


def manage(env, *args):
    return run(sys.executable, "manage.py", *args, env=env)


def snapshot(env):
    rows = json.loads(manage(env, "dumpdata", *APPS, "--natural-foreign", "--all", "--verbosity=0"))
    return rows


def rehearse(work):
    from psycopg import connect, OperationalError
    if not DOCKER_BIN:
        raise RuntimeError("Docker Desktop is required.")
    pw = secrets.token_urlsafe(36)
    env = dict(os.environ, POSTGRES_DB="gashto_trial", POSTGRES_PASSWORD=pw, PGDATABASE="",
               GASHTO_DB=str(work / "sample.sqlite3"), GASHTO_TEST_DB="", PYTHONUTF8="1",
               SECRET_KEY=secrets.token_urlsafe(64), OTP_SECRET=secrets.token_urlsafe(64),
               SMS_PROVIDER="", EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
               GASHTO_ENV="development", ALLOWED_HOSTS="localhost,127.0.0.1")
    manage(env, "migrate", "--noinput")
    manage(env, "shell", "-c", FIXTURES)
    original = snapshot(env)
    fixture = work / "synthetic.json"
    fixture.write_text(json.dumps(original), encoding="utf-8")
    container = run(*DOCKER, "run", "--pull=never", "--rm", "-d",
                    "--tmpfs", "/var/lib/postgresql/data:rw,nosuid,size=384m",
                    "-p", "127.0.0.1::5432", "-e", "POSTGRES_DB", "-e", "POSTGRES_PASSWORD",
                    "postgres:17-alpine", env=env)
    try:
        binding = run(*DOCKER, "port", container, "5432/tcp", env=env)
        if not binding.startswith("127.0.0.1:"):
            raise RuntimeError("Unexpected local bind address")
        port = int(binding.split(":")[1])
        pg = dict(env, PGHOST="127.0.0.1", PGPORT=str(port), PGDATABASE="gashto_trial",
                  PGUSER="postgres", PGPASSWORD=pw, PGSSLMODE="disable")
        for _ in range(60):
            try:
                with connect(host="127.0.0.1", port=port, dbname="gashto_trial", user="postgres",
                             password=pw, sslmode="disable", connect_timeout=3) as db:
                    print("PostgreSQL:", db.info.server_version, flush=True)
                break
            except OperationalError:
                time.sleep(1)
        else:
            raise RuntimeError("Temporary PostgreSQL did not become ready.")
        manage(pg, "migrate", "--noinput")
        manage(pg, "loaddata", str(fixture))
        if original != snapshot(pg):
            raise RuntimeError("Logical transfer changed fixture records.")
        print("Verified logical transfer of", len(original), "synthetic rows.", flush=True)
        manage(pg, "shell", "-c", "from django.contrib.auth.models import User; "
               "from django.db import connection; connection.check_constraints(); "
               "User.objects.create_user(username='after_transfer')")
        print("Foreign keys and user sequence verified.", flush=True)
        manage(pg, "test", "--noinput", "--verbosity=1")
    finally:
        run(*DOCKER, "stop", "--time", "5", container, env=env)
        print("Temporary cluster stopped.", flush=True)


if __name__ == "__main__":
    private = ROOT / ".private"
    private.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=private) as temp:
        rehearse(Path(temp))
