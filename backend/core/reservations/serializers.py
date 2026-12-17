from datetime import datetime
import re

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from .models import (
    Reservation, ReservationMessage, ReservationSettings, ReservationStatusHistory,
    ReservationTimeSlot, Status,
)
from .services import customer_can_cancel


class StrictInput:
    def to_internal_value(self, data):
        if hasattr(data, "keys"):
            extras = set(data.keys()) - set(self.fields)
            if extras:
                raise serializers.ValidationError({"detail": "درخواست شامل فیلدهای غیرمجاز است."})
        return super().to_internal_value(data)


class SettingsSerializer(StrictInput, serializers.ModelSerializer):
    closed_weekdays = serializers.ListField(
        child=serializers.IntegerField(min_value=0, max_value=6), max_length=7, required=False)
    closed_dates = serializers.ListField(child=serializers.DateField(), max_length=366, required=False)
    capacity = serializers.IntegerField(min_value=1, max_value=100000, required=False)
    slot_minutes = serializers.IntegerField(min_value=5, max_value=1440, required=False)
    min_guests = serializers.IntegerField(min_value=1, max_value=100000, required=False)
    max_guests = serializers.IntegerField(min_value=1, max_value=100000, required=False)
    advance_days = serializers.IntegerField(min_value=0, max_value=365, required=False)
    cancel_hours = serializers.IntegerField(min_value=0, max_value=8760, required=False)

    class Meta:
        model = ReservationSettings
        fields = ["location", "enabled", "capacity", "slot_minutes", "open_time", "close_time",
                  "closed_weekdays", "closed_dates", "min_guests", "max_guests", "advance_days",
                  "cancel_hours", "auto_confirm", "rules"]
        read_only_fields = ["location"]

    def validate_closed_dates(self, value):
        return sorted({day.isoformat() for day in value})

    def validate(self, attrs):
        def field(name):
            return attrs.get(name, getattr(self.instance, name))

        if "location" in self.initial_data and str(self.initial_data["location"]) != str(self.instance.location_id):
            raise serializers.ValidationError("مکان قابل تغییر نیست.")
        if not field("min_guests") <= field("max_guests") <= field("capacity"):
            raise serializers.ValidationError("حداقل، حداکثر و ظرفیت را به ترتیب وارد کنید.")
        today = datetime.now().date()
        duration = datetime.combine(today, field("close_time")) - datetime.combine(today, field("open_time"))
        if duration.total_seconds() < field("slot_minutes") * 60:
            raise serializers.ValidationError("ساعات کار باید حداقل یک بازهٔ کامل را پوشش دهد.")
        return attrs


class Identifier(serializers.IntegerField):
    def __init__(self, **kwargs):
        super().__init__(min_value=1, max_value=2**63 - 1, **kwargs)


class SlotCreate(StrictInput, serializers.Serializer):
    location = Identifier()
    event = Identifier(required=False, allow_null=True)
    date = serializers.DateField()
    start_time = serializers.TimeField()
    capacity = serializers.IntegerField(min_value=1, max_value=100000, required=False)


class SlotUpdate(StrictInput, serializers.Serializer):
    capacity = serializers.IntegerField(min_value=1, max_value=100000, required=False)
    blocked = serializers.BooleanField(required=False)


class SlotSerializer(serializers.ModelSerializer):
    location_name = serializers.CharField(source="location.name", read_only=True)
    event_title = serializers.CharField(source="event.title", read_only=True, default=None)
    remaining = serializers.IntegerField(read_only=True)
    rules = serializers.CharField(source="location.reservation_settings.rules", read_only=True)
    min_guests = serializers.IntegerField(source="location.reservation_settings.min_guests", read_only=True)
    max_guests = serializers.IntegerField(source="location.reservation_settings.max_guests", read_only=True)
    cancel_hours = serializers.IntegerField(source="location.reservation_settings.cancel_hours", read_only=True)
    auto_confirm = serializers.BooleanField(source="location.reservation_settings.auto_confirm", read_only=True)

    class Meta:
        model = ReservationTimeSlot
        fields = ["id", "location", "location_name", "event", "event_title", "date", "start_time",
                  "end_time", "capacity", "remaining", "blocked", "rules", "min_guests", "max_guests",
                  "cancel_hours", "auto_confirm"]
        read_only_fields = fields

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if instance.location.moderation_status != "APPROVED":
            # Private booking history must not reveal a pending revision.
            data.update(location=None, location_name="مکان غیرفعال", event=None, event_title=None,
                        rules="", blocked=True)
        return data


class ReservationCreate(StrictInput, serializers.Serializer):
    slot = Identifier()
    location = Identifier(required=False, allow_null=True)
    event = Identifier(required=False, allow_null=True)
    guests = serializers.IntegerField(min_value=1, max_value=100000)
    notes = serializers.CharField(max_length=1000, required=False, allow_blank=True)

    def validate(self, attrs):
        if (attrs.get("location") is None) == (attrs.get("event") is None):
            raise serializers.ValidationError("فقط یک مقصد رزرو انتخاب کنید.")
        return attrs


def retry_key(request, *, required):
    value = request.headers.get("Idempotency-Key")
    if not required and value is None:
        return None
    if not value or not re.fullmatch(r"[a-zA-Z0-9._:-]{1,128}", value):
        raise serializers.ValidationError("کلید معتبر Idempotency-Key لازم است.")
    return value


class TransitionInput(StrictInput, serializers.Serializer):
    status = serializers.ChoiceField(choices=[Status.CONFIRMED, Status.CANCELLED, Status.REJECTED,
                                              Status.COMPLETED, Status.NO_SHOW])
    reason = serializers.CharField(max_length=500, allow_blank=True, required=False)


class HistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ReservationStatusHistory
        fields = ["status", "reason", "created_at"]


class ReservationSerializer(serializers.ModelSerializer):
    history = HistorySerializer(many=True, read_only=True)
    slot = SlotSerializer(read_only=True)
    can_manage = serializers.SerializerMethodField()
    can_cancel = serializers.SerializerMethodField()
    customer_name = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = Reservation
        fields = ["id", "tracking_code", "status", "slot", "guests", "notes", "created_at",
                  "expires_at", "cancel_until", "can_manage", "can_cancel", "history", "customer_name"]
        read_only_fields = fields

    @extend_schema_field(bool)
    def get_can_manage(self, obj):
        # The view only returns objects shared with their customer or manager.
        return obj.user_id != self.context["request"].user.pk

    @extend_schema_field(bool)
    def get_can_cancel(self, obj):
        if self.get_can_manage(obj):
            return obj.status in (Status.PENDING, Status.CONFIRMED)
        return customer_can_cancel(obj)


class MessageInput(StrictInput, serializers.Serializer):
    content = serializers.CharField(max_length=2000)


class MessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.CharField(source="sender.username", read_only=True)

    class Meta:
        model = ReservationMessage
        fields = ["id", "sender_name", "content", "created_at"]
        read_only_fields = fields


class SlotFilters(serializers.Serializer):
    location = Identifier(required=False)
    event = Identifier(required=False)
    date = serializers.DateField(required=False)
    manage = serializers.BooleanField(required=False, default=False)


class ReservationFilters(serializers.Serializer):
    location = Identifier(required=False)
    date = serializers.DateField(required=False)
    status = serializers.ChoiceField(choices=Status.choices, required=False)
    manage = serializers.BooleanField(required=False, default=False)
