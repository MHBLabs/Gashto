from rest_framework import serializers
from events.models import Event
from .models import Rating


class RatingSerializer(serializers.ModelSerializer):
    event = serializers.PrimaryKeyRelatedField(queryset=Event.objects.filter(location__moderation_status="APPROVED"))
    comment = serializers.CharField(max_length=2000, allow_blank=True, required=False)

    class Meta:
        model = Rating
        fields = ["id", "event", "user", "score", "comment", "created_at"]
        read_only_fields = ["user", "created_at"]

    def validate_event(self, event):
        if self.instance and self.instance.event_id != event.pk:
            raise serializers.ValidationError("رویداد امتیاز قابل تغییر نیست.")
        return event
