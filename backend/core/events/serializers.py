from rest_framework import serializers
from common.fields import SavedField
from search.models import Location
from search.serializers import LocationSerializer
from .models import Event


class EventSerializer(serializers.ModelSerializer):
    location = LocationSerializer(read_only=True)
    creator = serializers.CharField(source="creator.username", read_only=True)
    participants = serializers.StringRelatedField(many=True)
    joined = serializers.SerializerMethodField()
    is_saved = SavedField("event")
    average_rating = serializers.FloatField(read_only=True, allow_null=True)

    class Meta:
        model = Event
        fields = ["id", "title", "location", "date", "time", "budget", "creator", "creator_id",
                  "participants", "joined", "average_rating", "is_saved", "created_at"]
        read_only_fields = fields

    def get_joined(self, obj) -> bool:
        return any(person.pk == self.context["request"].user.pk for person in obj.participants.all())


class EventCreateSerializer(serializers.ModelSerializer):
    location = serializers.PrimaryKeyRelatedField(queryset=Location.objects.filter(moderation_status="APPROVED"))
    budget = serializers.IntegerField(min_value=0, max_value=2147483647)

    class Meta:
        model = Event
        fields = ["id", "title", "location", "date", "time", "budget"]

    def validate(self, attrs):
        obj = self.instance
        if obj and obj.reservation_slots.exists() and any(
                k in attrs and attrs[k] != getattr(obj, k) for k in ("location", "date", "time")):
            raise serializers.ValidationError("زمان و مکان رویداد دارای سانس قابل تغییر نیست.")
        return attrs

    def to_representation(self, instance):
        return EventSerializer(instance, context=self.context).data
