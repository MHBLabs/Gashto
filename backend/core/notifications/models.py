from django.db import models
from django.conf import settings


class Notification(models.Model):
    """The committed row is the durable in-app outbox."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    kind = models.CharField(max_length=60)
    key = models.CharField(max_length=200)
    message = models.CharField(max_length=500)
    link = models.CharField(max_length=250, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    delivered = models.BooleanField(default=False)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ["-pk"]
        constraints = [models.UniqueConstraint(fields=["user", "key"], name="notification_once")]
        indexes = [models.Index(fields=["user", "delivered", "is_read"])]
