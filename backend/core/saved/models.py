from django.db import models
from django.conf import settings
from django.db.models import Q

KINDS = ("location", "event", "plan", "travelogue")


def one_target():
    condition = Q()
    for kind in KINDS:
        condition |= Q(**{name + "__isnull": name != kind for name in KINDS})
    return condition


class SavedItem(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    location = models.ForeignKey("search.Location", null=True, on_delete=models.CASCADE)
    event = models.ForeignKey("events.Event", null=True, on_delete=models.CASCADE)
    plan = models.ForeignKey("plans.Plan", null=True, on_delete=models.CASCADE)
    travelogue = models.ForeignKey("travelogues.Travelogue", null=True, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-pk"]
        constraints = [models.CheckConstraint(condition=one_target(), name="saved_single_target")] + [
            models.UniqueConstraint(fields=["user", kind], name=f"unique_save_{kind}") for kind in KINDS
        ]
