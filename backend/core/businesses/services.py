from django.contrib.auth.models import User
from django.db import transaction
from rest_framework.exceptions import PermissionDenied, ValidationError
from notifications.services import notify
from search.models import Location
from .models import Business, Claim, ReviewHistory

TRANSITIONS = {
    "DRAFT": {"PENDING"}, "PENDING": {"APPROVED", "REJECTED", "DRAFT", "SUSPENDED"},
    "APPROVED": {"SUSPENDED", "PENDING"}, "SUSPENDED": {"PENDING", "APPROVED"},
    "REJECTED": {"PENDING"},
}


def approved(user):
    try:
        return Business.objects.get(user=user, status="APPROVED")
    except Business.DoesNotExist:
        raise PermissionDenied("ابتدا باید کسب‌وکار شما تأیید شود.") from None


def record(obj, actor, reason=""):
    if isinstance(obj, Location):
        owner, status, label = obj.owner, obj.moderation_status, "مکان"
    elif isinstance(obj, Claim):
        owner, status, label = obj.business.user, obj.status, "درخواست مالکیت"
    else:
        owner, status, label = obj.user, obj.status, "کسب‌وکار"
    row = ReviewHistory.objects.create(actor=actor, subject=obj._meta.model_name, object_id=obj.pk,
                                       status=status, reason=reason, owner_id=owner.pk if owner else None)
    if status != "DRAFT" or reason:
        notify(owner, "business", f"وضعیت {label} شما تغییر کرد. {Location.Status(status).label}",
               "/business", f"review-{row.pk}")
    if status == "PENDING":
        for staff in User.objects.filter(is_active=True, is_staff=True).exclude(pk=actor.pk):
            notify(staff, "submission", f"{label} تازه‌ای در صف بررسی است.",
                   f"/admin/{obj._meta.app_label}/{obj._meta.model_name}/{obj.pk}/change/",
                   f"submission-{row.pk}")


@transaction.atomic
def review(obj, actor, status, reason=""):
    if not actor.is_staff:
        raise PermissionDenied()
    item = type(obj).objects.select_for_update().get(pk=obj.pk)
    is_place = isinstance(item, Location)
    current = item.moderation_status if is_place else item.status
    if status not in TRANSITIONS[current] or (isinstance(item, Claim) and status not in {"APPROVED", "REJECTED"}):
        raise ValidationError("تغییر وضعیت مجاز نیست.")
    reason = reason.strip()
    if status in {"REJECTED", "SUSPENDED", "DRAFT"} and not reason:
        raise ValidationError("علت را بنویسید.")
    if is_place:
        if status == "APPROVED" and item.owner:
            approved(item.owner)
        item.moderation_status, item.is_verified, item.reason = status, status == "APPROVED", reason
    elif isinstance(item, Claim):
        item.status, item.review_reason = status, reason
        if status == "APPROVED":
            approved(item.business.user)
            location = Location.objects.select_for_update().get(pk=item.location_id)
            if location.moderation_status != "APPROVED" or location.owner_id:
                raise ValidationError("مکان تأییدشده و بدون مالک لازم است.")
            location.owner = item.business.user
            location.save(update_fields=["owner"])
            record(location, actor, "تأیید مالکیت")
    else:
        item.status, item.reason = status, reason
        if status == "SUSPENDED":
            for place in Location.objects.select_for_update().filter(owner=item.user,
                                                                     moderation_status="APPROVED"):
                review(place, actor, "SUSPENDED", reason)
    item.save()
    record(item, actor, reason)
    return item
