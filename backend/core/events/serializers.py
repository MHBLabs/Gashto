from rest_framework import serializers
from .models import Event
from search.serializers import LocationSerializer

class EventSerializer(serializers.ModelSerializer):
    location = LocationSerializer(read_only=True)
    creator = serializers.StringRelatedField()
    participants = serializers.StringRelatedField(many=True)

    class Meta:
        model = Event
        fields = ['id', 'title', 'location', 'date', 'time', 'budget', 'creator', 'participants', 'created_at']
        read_only_fields = ['creator', 'created_at']

class EventCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Event
        fields = ['title', 'location', 'date', 'time', 'budget']