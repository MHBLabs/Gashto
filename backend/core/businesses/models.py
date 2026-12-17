from django.conf import settings
from django.db import models
from search.models import Location

MODERATION_CHOICES = Location.Status.choices


class Business(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    name = models.CharField(max_length=180)
    description = models.TextField(max_length=3000)
    status = models.CharField(max_length=12, choices=Location.Status.choices, default="PENDING", db_index=True)
    reason = models.TextField(blank=True)

    def __str__(self):
        return self.name


class Claim(models.Model):
    business = models.ForeignKey(Business, on_delete=models.PROTECT)
    location = models.ForeignKey(Location, on_delete=models.PROTECT)
    reason = models.TextField(max_length=1500)
    status = models.CharField(max_length=12, choices=Location.Status.choices, default="PENDING", db_index=True)
    review_reason = models.TextField(blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["business", "location"],
                       condition=models.Q(status="PENDING"), name="unique_pending_claim")]


class ReviewHistory(models.Model):
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    subject = models.CharField(max_length=24)
    object_id = models.PositiveBigIntegerField()
    status = models.CharField(max_length=12)
    reason = models.TextField(blank=True)
    changed_at = models.DateTimeField(auto_now_add=True)
    owner_id = models.PositiveBigIntegerField(null=True)

    class Meta:
        indexes = [models.Index(fields=["subject", "object_id", "changed_at"])]
