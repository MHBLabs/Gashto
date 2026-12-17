from django.db import models
from django.db.models import Q
from django.conf import settings


class Travelogue(models.Model):
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    location = models.ForeignKey("search.Location", null=True, blank=True, on_delete=models.PROTECT)
    event = models.ForeignKey("events.Event", null=True, blank=True, on_delete=models.PROTECT)
    title = models.CharField(max_length=200)
    body = models.TextField(max_length=5000)
    rating = models.PositiveSmallIntegerField()
    experience_date = models.DateField()
    hidden = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-pk"]
        constraints = [
            models.CheckConstraint(condition=Q(rating__range=(1, 5)), name="travelogue_rating"),
            models.CheckConstraint(condition=(Q(location=None, event__isnull=False) |
                                   Q(event=None, location__isnull=False)), name="travelogue_single_target"),
        ]


class TraveloguePhoto(models.Model):
    travelogue = models.ForeignKey(Travelogue, on_delete=models.CASCADE, related_name="photos")
    image = models.ImageField(upload_to="travelogues/")


class TravelogueReport(models.Model):
    travelogue = models.ForeignKey(Travelogue, on_delete=models.CASCADE, related_name="reports")
    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    reason = models.TextField(max_length=1000)
    reviewed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["travelogue", "reporter"], name="one_report")]


def visible():
    return Travelogue.objects.filter(hidden=False).filter(
        Q(location__moderation_status="APPROVED") | Q(event__location__moderation_status="APPROVED"))
