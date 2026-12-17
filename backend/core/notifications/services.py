from django.db import transaction
from .models import Notification


def dispatch(ids):
    # Additional delivery channels should use independent, idempotent receipts.
    return Notification.objects.filter(pk__in=ids, delivered=False).update(delivered=True)


def notify(user, kind, message, link, key):
    if user is None:
        return
    row, _ = Notification.objects.get_or_create(
        user=user, key=key, defaults={"kind": kind, "message": message, "link": link})
    if not row.delivered:
        transaction.on_commit(lambda: dispatch([row.pk]), robust=True)
    return row
