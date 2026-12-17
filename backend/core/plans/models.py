from django.conf import settings
from django.db import models
from django.db.models import Q


class Plan(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    description = models.TextField(max_length=4000, blank=True)
    date = models.DateField(null=True, blank=True)
    time = models.TimeField(null=True, blank=True)
    party_size = models.PositiveSmallIntegerField(default=1)
    target_budget = models.PositiveIntegerField(null=True, blank=True)
    is_public = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-pk"]
        constraints = [models.CheckConstraint(condition=Q(party_size__range=(1, 200)), name="plan_party")]


class PlanLocation(models.Model):
    plan = models.ForeignKey(Plan, on_delete=models.CASCADE, related_name="stops")
    location = models.ForeignKey("search.Location", on_delete=models.PROTECT)
    position = models.PositiveSmallIntegerField()
    duration_minutes = models.PositiveSmallIntegerField(default=60)
    time = models.TimeField(null=True, blank=True)

    class Meta:
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(fields=["plan", "position"], name="one_stop_per_position"),
            models.CheckConstraint(condition=Q(duration_minutes__range=(1, 1440)), name="stop_duration"),
        ]


def visible(user):
    qs = Plan.objects.exclude(stops__location__moderation_status__in=["DRAFT","PENDING","REJECTED","SUSPENDED"])
    return qs.filter(Q(is_public=True) | Q(owner_id=user.pk))
