from datetime import timedelta

from django.db import transaction
from django.db.models import F, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotAuthenticated, ValidationError
from rest_framework.generics import GenericAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from events.models import Event
from search.models import Location

from . import services
from .models import Reservation, ReservationTimeSlot, TEHRAN
from .serializers import (
    MessageInput, MessageSerializer, ReservationCreate, ReservationFilters,
    ReservationSerializer, SettingsSerializer, SlotCreate, SlotFilters,
    SlotSerializer, SlotUpdate, TransitionInput, retry_key,
)


def validated(serializer, data):
    value = serializer(data=data)
    value.is_valid(raise_exception=True)
    return value.validated_data


class SettingsView(GenericAPIView):
    serializer_class = SettingsSerializer
    permission_classes = [IsAuthenticated]

    def get(self, request, location_id):
        location = get_object_or_404(services.manager_locations(request.user), pk=location_id)
        return Response(self.get_serializer(services.settings_for(location)).data)

    @transaction.atomic
    def put(self, request, location_id):
        location = get_object_or_404(
            services.manager_locations(request.user).select_for_update(), pk=location_id)
        policy = services.settings_for(location)
        serializer = self.get_serializer(policy, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        capacity = serializer.validated_data.get("capacity", policy.capacity)
        if capacity < policy.capacity and location.reservation_slots.filter(
                date__gte=timezone.localdate(timezone=TEHRAN), capacity__gt=capacity).exists():
            raise ValidationError("ابتدا ظرفیت بازه‌های آینده را کاهش دهید.")
        serializer.save()
        return Response(serializer.data)


def open_slots(query, filters):
    # A single location's policy applies to the whole page, including event slots.
    event_id = filters.get("event")
    location_id = filters.get("location")
    if event_id:
        event = get_object_or_404(Event.objects.filter(location__moderation_status="APPROVED"),
                                  pk=event_id)
        if location_id and event.location_id != location_id:
            raise ValidationError("مکان با رویداد مطابقت ندارد.")
        location_id = event.location_id
    if not location_id:
        raise ValidationError("مکان یا رویداد را انتخاب کنید.")
    location = get_object_or_404(Location.objects.select_related("reservation_settings"),
                                 pk=location_id, moderation_status="APPROVED")
    policy = services.settings_for(location)
    if not policy.enabled:
        return query.none()
    now = timezone.localtime(timezone=TEHRAN)
    today = now.date()
    query = query.filter(
        Q(date__gt=today) | Q(date=today, start_time__gt=now.time()),
        location_id=location_id, event_id=event_id, blocked=False,
        start_time__gte=policy.open_time, end_time__lte=policy.close_time,
        date__lte=today + timedelta(days=policy.advance_days),
        occupied__lte=F("capacity") - policy.min_guests,
    ).exclude(date__in=policy.closed_dates).exclude(
        date__iso_week_day__in=[day + 1 for day in policy.closed_weekdays])
    if event_id:
        query = query.filter(date=event.date, start_time=event.time)
    return query


class SlotViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    serializer_class = SlotSerializer
    queryset = ReservationTimeSlot.objects.select_related("location__reservation_settings", "event")
    permission_classes = [IsAuthenticated]
    lookup_value_regex = "[0-9]{1,18}"

    def get_permissions(self):
        return [AllowAny()] if self.action == "list" else super().get_permissions()

    def get_queryset(self):
        query = super().get_queryset()
        if getattr(self, "swagger_fake_view", False):
            return query.none()
        filters = validated(SlotFilters, self.request.query_params)
        if filters.pop("manage"):
            if not self.request.user.is_authenticated:
                raise NotAuthenticated()
            return query.filter(location__in=services.manager_locations(self.request.user), **filters)
        if "date" in filters:
            query = query.filter(date=filters["date"])
        return open_slots(query, filters)

    @extend_schema(parameters=[SlotFilters])
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @extend_schema(request=SlotCreate, responses={201: SlotSerializer})
    def create(self, request):
        slot = services.create_slot(request.user, **validated(SlotCreate, request.data))
        return Response(self.get_serializer(slot).data, status=201)

    @extend_schema(request=SlotUpdate, responses=SlotSerializer)
    def partial_update(self, request, pk=None):
        slot = services.edit_slot(request.user, pk, **validated(SlotUpdate, request.data))
        return Response(self.get_serializer(slot).data)


class ReservationViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [IsAuthenticated]
    queryset = Reservation.objects.all()
    serializer_class = ReservationSerializer
    lookup_value_regex = "[0-9]{1,18}"

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Reservation.objects.none()
        filters = validated(ReservationFilters, self.request.query_params) if self.action == "list" else {}
        query = services.authorized_reservations(self.request.user, managing=filters.pop("manage", None))
        if "status" in filters:
            query = query.filter(status=filters.pop("status"))
        for key, value in filters.items():
            query = query.filter(**{f"slot__{key}": value})
        return query.select_related(
            "user", "slot__location__reservation_settings", "slot__event").prefetch_related("history")

    @extend_schema(parameters=[ReservationFilters])
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @extend_schema(request=ReservationCreate,
                   parameters=[OpenApiParameter("Idempotency-Key", str, OpenApiParameter.HEADER, required=True)],
                   responses={200: ReservationSerializer, 201: ReservationSerializer})
    def create(self, request):
        booking, created = services.reserve(request.user, key=retry_key(request, required=True),
                                             **validated(ReservationCreate, request.data))
        return Response(self.get_serializer(booking).data, status=201 if created else 200)

    @extend_schema(request=TransitionInput, responses=ReservationSerializer)
    @action(detail=True, methods=["post"])
    def transition(self, request, pk=None):
        booking = services.transition(request.user, pk, **validated(TransitionInput, request.data))
        return Response(self.get_serializer(booking).data)

    @extend_schema(methods=["GET"], responses=MessageSerializer(many=True))
    @extend_schema(methods=["POST"], request=MessageInput,
                   parameters=[OpenApiParameter("Idempotency-Key", str, OpenApiParameter.HEADER)],
                   responses={200: MessageSerializer, 201: MessageSerializer})
    @action(detail=True, methods=["get", "post"])
    def messages(self, request, pk=None):
        if request.method == "POST":
            message, created = services.send_message(
                request.user, pk, key=retry_key(request, required=False),
                **validated(MessageInput, request.data))
            return Response(MessageSerializer(message).data, status=201 if created else 200)
        messages = self.get_object().messages.select_related("sender")
        page = self.paginate_queryset(messages)
        return self.get_paginated_response(MessageSerializer(page, many=True).data)
