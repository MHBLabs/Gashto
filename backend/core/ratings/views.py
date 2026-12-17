from django.db import transaction
from rest_framework import viewsets, serializers
from common.permissions import AuthorOrReadOnly, positive_id
from events.models import Event
from .models import Rating
from .serializers import RatingSerializer


class RatingViewSet(viewsets.ModelViewSet):
    queryset = Rating.objects.filter(event__location__moderation_status="APPROVED").order_by("-pk")
    serializer_class = RatingSerializer
    permission_classes = [AuthorOrReadOnly]
    author_field = "user"

    def get_queryset(self):
        if event := self.request.query_params.get("event"):
            return self.queryset.filter(event_id=positive_id(event))
        return self.queryset.all()

    @transaction.atomic
    def perform_create(self, serializer):
        event = Event.objects.select_for_update().get(pk=serializer.validated_data["event"].pk)
        if Rating.objects.filter(event=event, user=self.request.user).exists():
            raise serializers.ValidationError("برای این رویداد قبلاً امتیاز داده‌اید.")
        serializer.save(user=self.request.user)
