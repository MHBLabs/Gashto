from django.db import models
from django.contrib.auth.models import User
from events.models import Event

class Rating(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    score = models.IntegerField(choices=[(i, i) for i in range(1, 6)])
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(score__range=(1, 5)), name="rating_score")]
        indexes = [models.Index(fields=["event", "user", "id"])]

    def __str__(self):
        return f"{self.event.title}: {self.score}"
