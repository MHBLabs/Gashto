"""All mutations use a single transaction and lock location, slot, then booking.

SQLite starts IMMEDIATE transactions in core.settings. PostgreSQL uses row
locks. The counter write also checks the limit and the database enforces it.
"""
from datetime import datetime, timedelta
from functools import wraps
import time

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import OperationalError, connection, transaction
from django.db.models import F, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import APIException, PermissionDenied, ValidationError

from businesses.models import Business
from events.models import Event
from notifications.services import notify
from search.models import Location
from .models import (
    Reservation, ReservationSettings, ReservationStatusHistory,
    ReservationTimeSlot, Status, TEHRAN,
)


class Conflict(APIException):
    status_code = 409
    default_detail = "این درخواست با اطلاعات ثبت‌شده سازگار نیست."


class Busy(APIException):
    status_code = 503
    default_detail = "سامانه در حال پردازش است. کمی بعد دوباره تلاش کنید."


def write_transaction(fn):
    @wraps(fn)
    def run(*args, **kwargs):
        # Shared-cache SQLite test databases may return SQLITE_LOCKED without
        # waiting for busy_timeout. Retry the whole transaction, never a step.
        nested = connection.in_atomic_block
        for delay in (0.01, 0.02, 0.04, 0.08, 0.16, 0.32, None):
            try:
                with transaction.atomic():
                    return fn(*args, **kwargs)
            except OperationalError as error:
                if nested or connection.vendor != "sqlite" or "locked" not in str(error).lower():
                    raise
                if delay is None:
                    raise Busy() from error
                time.sleep(delay)
    return run


def manager_locations(user):
    locations = Location.objects.filter(moderation_status="APPROVED")
    if user.is_staff:
        return locations
    approved = Business.objects.filter(user=user, status="APPROVED").values("user_id")
    return locations.filter(owner=user, owner_id__in=approved)


def authorized_reservations(user, *, managing=None):
    if managing is False:
        return Reservation.objects.filter(user=user)
    managed = Q(slot__location__in=manager_locations(user))
    if user.is_staff:
        # Keep access for staff resolving existing bookings after suspension.
        managed = Q(pk__isnull=False)
    return Reservation.objects.filter(managed if managing else managed | Q(user=user))


def settings_for(location):
    return getattr(location, "reservation_settings", None) or ReservationSettings(location=location)


def validate_day(policy, day):
    today = timezone.localdate(timezone=TEHRAN)
    if not today <= day <= today + timedelta(days=policy.advance_days):
        raise ValidationError("تاریخ خارج از بازهٔ مجاز رزرو است.")
    if day.weekday() in policy.closed_weekdays or day.isoformat() in policy.closed_dates:
        raise ValidationError("مکان در این تاریخ تعطیل است.")


def validate_slot(slot, policy):
    if not policy.enabled or slot.blocked or slot.location.moderation_status != "APPROVED":
        raise ValidationError("رزرو این بازه فعال نیست.")
    validate_day(policy, slot.date)
    if slot.starts_at <= timezone.now():
        raise ValidationError("زمان انتخابی گذشته است.")
    if not policy.open_time <= slot.start_time < slot.end_time <= policy.close_time:
        raise ValidationError("بازه خارج از ساعات کار است.")
    if slot.event_id and (slot.location_id, slot.date, slot.start_time) != (
            slot.event.location_id, slot.event.date, slot.event.time):
        raise ValidationError("مکان، تاریخ و شروع بازه باید با رویداد یکسان باشد.")


@write_transaction
def create_slot(user, *, location, date, start_time, capacity=None, event=None):
    target = get_object_or_404(manager_locations(user).select_for_update(), pk=location)
    policy = settings_for(target)
    validate_day(policy, date)
    begin = datetime.combine(date, start_time)
    end = begin + timedelta(minutes=policy.slot_minutes)
    if end.date() != date or start_time.second or start_time.microsecond:
        raise ValidationError("بازه باید از یک دقیقهٔ کامل آغاز شود و در همان روز پایان یابد.")
    if capacity is None:
        capacity = policy.capacity
    if not policy.min_guests <= capacity <= policy.capacity:
        raise ValidationError("ظرفیت بازه خارج از محدودهٔ تنظیمات است.")
    linked = get_object_or_404(Event.objects.select_for_update(), pk=event,
                               location=target) if event else None
    slot = ReservationTimeSlot(location=target, event=linked, date=date, start_time=start_time,
                               end_time=end.time(), capacity=capacity)
    validate_slot(slot, policy)
    if ReservationTimeSlot.objects.filter(location=target, date=date,
                                          start_time__lt=slot.end_time, end_time__gt=start_time).exists():
        raise Conflict("این بازه با بازهٔ دیگری در همین مکان هم‌پوشانی دارد.")
    slot.save()
    return slot


@write_transaction
def edit_slot(user, pk, *, capacity=None, blocked=None):
    location_id = get_object_or_404(ReservationTimeSlot, pk=pk).location_id
    target = get_object_or_404(manager_locations(user).select_for_update(), pk=location_id)
    slot = get_object_or_404(ReservationTimeSlot.objects.select_for_update(), pk=pk, location=target)
    if capacity is not None:
        policy = settings_for(target)
        if not max(slot.occupied, policy.min_guests) <= capacity <= policy.capacity:
            raise ValidationError("ظرفیت جدید با مهمان‌های ثبت‌شده یا محدودیت مکان سازگار نیست.")
        slot.capacity = capacity
    if blocked is not None:
        slot.blocked = blocked
    slot.save(update_fields=["capacity", "blocked"])
    return slot


def responsible_manager(location):
    if (location.owner_id and location.moderation_status == "APPROVED" and
            Business.objects.filter(user_id=location.owner_id, status="APPROVED",
                                    user__is_active=True).exists()):
        return location.owner
    return None


def record(reservation, actor, reason=""):
    history = ReservationStatusHistory.objects.create(
        reservation=reservation, status=reservation.status, actor=actor, reason=reason)
    target = reservation.slot.location
    link = f"/reservations/{reservation.pk}"
    key = f"booking:{reservation.pk}:{history.pk}"
    message = f"وضعیت رزرو {reservation.tracking_code} «{reservation.get_status_display()}» است."
    notify(reservation.user, "reservation", message, link, key)
    manager = responsible_manager(target)
    if manager and manager.pk != reservation.user_id:
        notify(manager, "reservation", message, link, key)
    elif reservation.status == Status.PENDING:
        for staff in get_user_model().objects.filter(is_staff=True, is_active=True).exclude(
                pk=reservation.user_id):
            notify(staff, "reservation", message, link, key)


RELEASE = {Status.REJECTED, Status.CANCELLED, Status.EXPIRED}
TRANSITIONS = {
    Status.PENDING: {Status.CONFIRMED, Status.CANCELLED, Status.REJECTED, Status.EXPIRED},
    Status.CONFIRMED: {Status.COMPLETED, Status.NO_SHOW, Status.CANCELLED},
}


def _change(booking, actor, status, reason):
    if status not in TRANSITIONS.get(booking.status, set()):
        raise Conflict("تغییر وضعیت درخواست‌شده مجاز نیست.")
    # The predicate is a second line of defense against releasing a hold twice.
    if not Reservation.objects.filter(pk=booking.pk, status=booking.status).update(
            status=status, expires_at=None):
        raise Conflict()
    if status in RELEASE:
        if not ReservationTimeSlot.objects.filter(
                pk=booking.slot_id, occupied__gte=booking.guests).update(
                    occupied=F("occupied") - booking.guests):
            raise Conflict("ظرفیت بازه با سابقهٔ رزرو سازگار نیست.")
        booking.slot.occupied -= booking.guests
    booking.status, booking.expires_at = status, None
    record(booking, actor, reason)


def _expire_locked(slot, now):
    expired = Reservation.objects.select_for_update().filter(
        slot=slot, status=Status.PENDING, expires_at__lte=now).order_by("pk")
    count = 0
    for booking in expired:
        booking.slot = slot
        _change(booking, None, Status.EXPIRED, "مهلت تأیید پایان یافت.")
        count += 1
    return count


@write_transaction
def expire_slot(slot_id):
    slot = ReservationTimeSlot.objects.select_for_update().get(pk=slot_id)
    return _expire_locked(slot, timezone.now())


def expire_pending():
    slot_ids = Reservation.objects.filter(
        status=Status.PENDING, expires_at__lte=timezone.now()
    ).order_by("slot_id").values_list("slot_id", flat=True).distinct()
    # Do not keep a cursor open while updating the same SQLite tables.
    return sum(expire_slot(pk) for pk in list(slot_ids))


def target_matches(slot, location, event):
    if (location is None) == (event is None):
        return False
    return (event == slot.event_id and location is None if slot.event_id
            else event is None and location == slot.location_id)


@write_transaction
def reserve(user, *, slot, guests, key, location=None, event=None, notes=""):
    # Serialize retries for the same customer even if they specify different slots.
    get_user_model().objects.select_for_update().only("id").get(pk=user.pk)
    previous = Reservation.objects.filter(user=user, idempotency_key=key).select_related("slot").first()
    if previous:
        if ((previous.slot_id, previous.guests, previous.notes) != (slot, guests, notes)
                or not target_matches(previous.slot, location, event)):
            raise Conflict("این کلید قبلاً با اطلاعات دیگری ثبت شده است.")
        return previous, False
    location_id = get_object_or_404(ReservationTimeSlot, pk=slot).location_id
    venue = get_object_or_404(Location.objects.select_for_update(),
                              pk=location_id, moderation_status="APPROVED")
    selected = get_object_or_404(ReservationTimeSlot.objects.select_for_update(), pk=slot, location=venue)
    selected.location = venue
    policy = settings_for(venue)
    if not target_matches(selected, location, event):
        raise ValidationError("بازه با مقصد انتخاب‌شده مطابقت ندارد.")
    validate_slot(selected, policy)
    if not policy.min_guests <= guests <= policy.max_guests:
        raise ValidationError("تعداد مهمان‌ها مجاز نیست.")
    now = timezone.now()
    _expire_locked(selected, now)
    updated = ReservationTimeSlot.objects.filter(
        pk=slot, blocked=False, occupied__lte=F("capacity") - guests,
    ).update(occupied=F("occupied") + guests)
    if not updated:
        raise Conflict("ظرفیت کافی برای این تعداد مهمان وجود ندارد.")
    selected.occupied += guests
    hold = timedelta(minutes=getattr(settings, "RESERVATION_HOLD_MINUTES", 15))
    booking = Reservation.objects.create(
        user=user, slot=selected, guests=guests, notes=notes, idempotency_key=key,
        status=Status.CONFIRMED if policy.auto_confirm else Status.PENDING,
        expires_at=None if policy.auto_confirm else min(now + hold, selected.starts_at),
        cancel_until=selected.starts_at - timedelta(hours=policy.cancel_hours),
    )
    record(booking, None if policy.auto_confirm else user, "تأیید خودکار" if policy.auto_confirm else "")
    return booking, True


def customer_can_cancel(booking):
    now = timezone.now()
    return (booking.status in (Status.PENDING, Status.CONFIRMED)
            and booking.cancel_until > now and (not booking.expires_at or booking.expires_at > now))


def _locked_reservation(user, pk):
    visible = authorized_reservations(user)
    reference = get_object_or_404(visible.select_related("slot"), pk=pk)
    Location.objects.select_for_update().get(pk=reference.slot.location_id)
    slot = ReservationTimeSlot.objects.select_for_update().get(pk=reference.slot_id)
    booking = get_object_or_404(visible.select_for_update(), pk=pk)
    booking.slot = slot
    return booking


@write_transaction
def transition(user, pk, status, reason=""):
    booking = _locked_reservation(user, pk)
    customer = booking.user_id == user.pk
    if status == Status.EXPIRED or customer and status != Status.CANCELLED:
        raise PermissionDenied("اجازهٔ تغییر وضعیت را ندارید.")
    if booking.status == status:
        return booking
    if customer and not customer_can_cancel(booking):
        raise Conflict("مهلت لغو پایان یافته است.")
    if not customer and status in (Status.REJECTED, Status.CANCELLED) and not reason.strip():
        raise ValidationError("دلیل رد یا لغو را وارد کنید.")
    now = timezone.now()
    if booking.expires_at and booking.expires_at <= now:
        raise Conflict("مهلت تأیید این رزرو پایان یافته است.")
    if status == Status.CONFIRMED:
        validate_slot(booking.slot, settings_for(booking.slot.location))
    if status in (Status.COMPLETED, Status.NO_SHOW) and now < booking.slot.starts_at:
        raise ValidationError("زمان رزرو هنوز فرا نرسیده است.")
    _change(booking, user, status, reason)
    return booking


@write_transaction
def send_message(user, pk, content, key=None):
    booking = _locked_reservation(user, pk)
    if key:
        existing = booking.messages.filter(sender=user, idempotency_key=key).first()
        if existing:
            if existing.content != content:
                raise Conflict()
            return existing, False
    message = booking.messages.create(sender=user, content=content, idempotency_key=key)
    recipient = responsible_manager(booking.slot.location) if user.pk == booking.user_id else booking.user
    if recipient and recipient.pk != user.pk:
        notify(recipient, "message", "پیام جدیدی برای رزرو شما ثبت شد.",
               f"/reservations/{pk}", f"booking-message:{message.pk}")
    else:
        for staff in get_user_model().objects.filter(is_staff=True, is_active=True).exclude(pk=user.pk):
            notify(staff, "message", "پیام جدیدی برای رزرو ثبت شد.",
                   f"/reservations/{pk}", f"booking-message:{message.pk}")
    return message, True
