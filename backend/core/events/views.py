from django.db import transaction
from django.db.models import Avg, Max, Prefetch, Q
from ratings.models import Rating
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from common.fields import with_saved
from common.permissions import AuthorOrReadOnly, positive_id
from notifications.services import notify
from search.models import Location
from search.views import filters
from .models import Event
from .serializers import EventSerializer, EventCreateSerializer


class EventViewSet(viewsets.ModelViewSet):
    queryset = Event.objects.filter(location__moderation_status="APPROVED")
    permission_classes = [AuthorOrReadOnly]
    author_field = "creator"
    member_actions = ("join",)

    def get_queryset(self):
        user = self.request.user
        places = Location.objects.select_related("category", "subcategory").prefetch_related("photos")
        latest = Rating.objects.values("event_id", "user_id").annotate(last=Max("pk")).values("last")
        qs = self.queryset.select_related("creator").prefetch_related(
            "participants", Prefetch("location", queryset=with_saved(places, user, "location"))
        ).annotate(average_rating=Avg("rating__score", filter=Q(rating__pk__in=latest))).order_by("-date", "-time", "-pk")
        if self.action == "list":
            p = filters(self.request)
            if q := p.get("q"):
                qs = qs.filter(Q(title__icontains=q) | Q(location__name__icontains=q))
            if p.get("city"):
                qs = qs.filter(location__city__icontains=p["city"])
            if "budget" in p:
                qs = qs.filter(budget__lte=p["budget"])
            for field in ("category", "subcategory", "date", "time"):
                if field in p:
                    qs = qs.filter(**{("location__" if "category" in field else "") + field: p[field]})
            if location := self.request.query_params.get("location"):
                qs = qs.filter(location_id=positive_id(location))
            if self.request.query_params.get("mine") == "1":
                qs = qs.filter(creator_id=user.pk)
        return with_saved(qs, user, "event")

    def get_serializer_class(self):
        if self.action in ("create", "create_from_location", "update", "partial_update"):
            return EventCreateSerializer
        return EventSerializer

    def perform_create(self, serializer):
        serializer.save(creator=self.request.user)

    @transaction.atomic
    def perform_update(self, serializer):
        serializer.instance = Event.objects.select_for_update().get(pk=serializer.instance.pk)
        serializer.validate(serializer.validated_data)
        serializer.save()

    def perform_destroy(self, instance):
        if instance.reservation_slots.exists():
            raise serializers.ValidationError("این رویداد سانس رزرو دارد.")
        instance.delete()

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def join(self, request, pk=None):
        event = self.get_object()
        event.participants.add(request.user)
        if event.creator_id != request.user.pk:
            notify(event.creator, "event", "یک نفر به رویداد شما پیوست.",
                   f"/events/{event.pk}", f"join-{event.pk}-{request.user.pk}")
        return Response({"status": "joined"})

    @action(detail=False, methods=["post"])
    def create_from_location(self, request):
        return self.create(request)
