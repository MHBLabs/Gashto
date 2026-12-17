from datetime import datetime, time
from zoneinfo import ZoneInfo
import secrets

from django.conf import settings
from django.db import models
from django.db.models import F, Q

TEHRAN = ZoneInfo("Asia/Tehran")


def tracking_code():
    return secrets.token_hex(10).upper()


class ReservationSettings(models.Model):
    location = models.OneToOneField("search.Location", on_delete=models.CASCADE,
                                    related_name="reservation_settings")
    enabled = models.BooleanField(default=False)
    capacity = models.PositiveIntegerField(default=20)
    slot_minutes = models.PositiveSmallIntegerField(default=60)
    open_time = models.TimeField(default=time(9))
    close_time = models.TimeField(default=time(22))
    closed_weekdays = models.JSONField(default=list, blank=True)
    closed_dates = models.JSONField(default=list, blank=True)
    min_guests = models.PositiveIntegerField(default=1)
    max_guests = models.PositiveIntegerField(default=10)
    advance_days = models.PositiveSmallIntegerField(default=30)
    cancel_hours = models.PositiveSmallIntegerField(default=2)
    auto_confirm = models.BooleanField(default=False)
    rules = models.TextField(max_length=2000, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(min_guests__gt=0, max_guests__gte=F("min_guests"),
                            capacity__gte=F("max_guests"), open_time__lt=F("close_time"),
                            slot_minutes__gte=5, slot_minutes__lte=1440, advance_days__lte=365),
                name="reservation_valid_settings"),
        ]


class ReservationTimeSlot(models.Model):
    # The location is always the capacity pool. Optional event makes this an
    # event-only slot. The reservation references this slot as its sole target.
    location = models.ForeignKey("search.Location", on_delete=models.PROTECT,
                                 related_name="reservation_slots")
    event = models.ForeignKey("events.Event", on_delete=models.PROTECT,
                              related_name="reservation_slots", null=True, blank=True)
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    capacity = models.PositiveIntegerField()
    occupied = models.PositiveIntegerField(default=0, editable=False)
    blocked = models.BooleanField(default=False)

    class Meta:
        ordering = ["date", "start_time", "pk"]
        constraints = [
            models.UniqueConstraint(fields=["location", "date", "start_time"],
                                    name="reservation_unique_slot"),
            models.CheckConstraint(
                condition=Q(start_time__lt=F("end_time"), capacity__gt=0,
                            occupied__gte=0, occupied__lte=F("capacity")),
                name="reservation_valid_slot"),
        ]
        indexes = [models.Index(fields=["event", "date"])]

    @property
    def remaining(self) -> int:
        return self.capacity - self.occupied

    @property
    def starts_at(self):
        return datetime.combine(self.date, self.start_time, tzinfo=TEHRAN)


class Status(models.TextChoices):
    PENDING = "PENDING", "در انتظار تأیید"
    CONFIRMED = "CONFIRMED", "تأیید شده"
    REJECTED = "REJECTED", "رد شده"
    CANCELLED = "CANCELLED", "لغو شده"
    COMPLETED = "COMPLETED", "انجام شده"
    EXPIRED = "EXPIRED", "منقضی شده"
    NO_SHOW = "NO_SHOW", "عدم حضور"


class Reservation(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                             related_name="reservations")
    slot = models.ForeignKey(ReservationTimeSlot, on_delete=models.PROTECT,
                             related_name="reservations")
    guests = models.PositiveIntegerField()
    notes = models.TextField(max_length=1000, blank=True)
    tracking_code = models.CharField(max_length=20, unique=True, default=tracking_code, editable=False)
    idempotency_key = models.CharField(max_length=128, editable=False)
    status = models.CharField(max_length=12, choices=Status.choices, editable=False)
    expires_at = models.DateTimeField(null=True, editable=False)
    cancel_until = models.DateTimeField(editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        constraints = [
            models.UniqueConstraint(fields=["user", "idempotency_key"], name="reservation_retry"),
            models.CheckConstraint(condition=Q(guests__gt=0, status__in=Status.values),
                                   name="reservation_valid_booking"),
            models.CheckConstraint(
                condition=(Q(status=Status.PENDING, expires_at__isnull=False)
                           | (~Q(status=Status.PENDING) & Q(expires_at__isnull=True))),
                name="reservation_pending_hold"),
        ]
        indexes = [
            models.Index(fields=["status", "expires_at"]),
            models.Index(fields=["user", "-created_at"]),
            models.Index(fields=["slot", "status"]),
        ]


class ReservationStatusHistory(models.Model):
    reservation = models.ForeignKey(Reservation, on_delete=models.CASCADE, related_name="history")
    status = models.CharField(max_length=12, choices=Status.choices)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    reason = models.TextField(blank=True, max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "pk"]
        constraints = [
            models.UniqueConstraint(fields=["reservation", "status"],
                                    name="reservation_one_visit_per_state"),
        ]


class ReservationMessage(models.Model):
    reservation = models.ForeignKey(Reservation, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    content = models.TextField(max_length=2000)
    idempotency_key = models.CharField(max_length=128, null=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "pk"]
        constraints = [
            models.UniqueConstraint(fields=["reservation", "sender", "idempotency_key"],
                                    name="reservation_unique_message"),
        ]
