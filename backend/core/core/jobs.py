import os
from celery import Celery
from django.core.management import call_command
from django.core.cache import cache

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
app = Celery("gashto", broker=f"redis://:{os.environ['REDIS_KEY']}@redis:6379/0")
intervals = {"expire_reservations": 60, "dispatch_notifications": 60,
             "purge_auth": 3600, "clearsessions": 86400}
app.conf.update(task_ignore_result=True, accept_content=["json"], beat_schedule={
    name: {"task": "maintenance", "args": [name], "schedule": seconds,
           "options": {"expires": seconds}} for name, seconds in intervals.items()
})


@app.task(name="maintenance")
def maintenance(name):
    if name not in intervals:
        raise ValueError("Invalid maintenance job")
    call_command(name)
    cache.set("job-" + name, True, timeout=intervals[name] * 3)
