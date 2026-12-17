"""OTP delivery and durable request limits. No plaintext code is stored or logged."""
import hashlib
import hmac
import logging
import secrets
from datetime import timedelta
from django.conf import settings
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from django.utils.module_loading import import_string
from rest_framework.exceptions import Throttled
from .models import Challenge, RateBucket, VerifiedContact

logger = logging.getLogger("gashto.auth")


def digest(*values):
    message = "\0".join(str(v) for v in values).encode()
    return hmac.new(settings.OTP_SECRET.encode(), message, hashlib.sha256).hexdigest()


def limit(request, operation, identity, maximum, user_id=None):
    now = timezone.now()
    period = int(now.timestamp()) // 900
    keys = [("ip", request.META.get("REMOTE_ADDR", ""), maximum * 4),
            ("identity", identity.casefold(), maximum)]
    if user_id:
        keys.append(("user", user_id, maximum))
    with transaction.atomic():
        for label, key, ceiling in keys:
            bucket, _ = RateBucket.objects.select_for_update().get_or_create(
                key=digest(operation, label, key, period),
                defaults={"expires": now + timedelta(minutes=16)})
            if bucket.hits >= ceiling:
                raise Throttled(wait=900 - int(now.timestamp()) % 900)
            bucket.hits += 1
            bucket.save(update_fields=["hits"])


def channel(destination):
    return "email" if "@" in destination else "mobile"


def used(destination, user=None):
    contacts = VerifiedContact.objects.filter(destination=destination)
    people = User.objects.filter(email__iexact=destination) if "@" in destination else (
        User.objects.filter(profile__phone_number=destination))
    if user:
        contacts = contacts.exclude(user=user)
        people = people.exclude(pk=user.pk)
    return contacts.exists() or people.exists()


def deliver(destination, code):
    try:
        if channel(destination) == "email":
            send_mail("گشتو", f"کد تأیید گشتو {code}\nاین کد را به دیگران ندهید.",
                      settings.DEFAULT_FROM_EMAIL, [destination])
        elif settings.SMS_PROVIDER:
            import_string(settings.SMS_PROVIDER)(destination, code)
        else:
            logger.warning("SMS delivery is not configured.")
    except Exception:
        # Provider exceptions can contain message bodies and credentials.
        logger.error("OTP delivery failed.")


def resolve(purpose, destination, actor):
    if purpose == "contact":
        return actor if actor.is_authenticated else None
    if purpose == "register":
        return None
    return User.objects.filter(is_active=True, verifiedcontact__destination=destination).first()


def scope_for(purpose, destination, user):
    return digest(purpose, destination, user.pk if user else "")


@transaction.atomic
def send_challenge(purpose, destination, user, registration=None, flow=None):
    now = timezone.now()
    scope = scope_for(purpose, destination, user)
    old = Challenge.objects.select_for_update().filter(scope=scope).first()
    if old and (now - old.issued).total_seconds() < settings.OTP_RESEND_SECONDS:
        return
    if purpose == "register":
        if not registration:
            if not old or old.consumed or old.registration.get("flow") != digest(flow):
                return
            registration = old.registration
        if used(destination) or User.objects.filter(username=registration["username"]).exists():
            return
    elif (not user or (purpose == "login" and not settings.OTP_ENABLED)
          or (purpose in {"login", "recover"} and
              not VerifiedContact.objects.filter(user=user, destination=destination).exists())
          or (purpose == "contact" and used(destination, user))):
        return
    code = f"{secrets.randbelow(1000000):06d}"
    Challenge.objects.update_or_create(scope=scope, defaults={
        "user": user, "registration": registration or {}, "issued": now,
        "expires": now + timedelta(seconds=settings.OTP_SECONDS), "attempts": 0,
        "consumed": False, "verifier": digest(scope, now.isoformat(), code),
    })
    transaction.on_commit(lambda: deliver(destination, code))


def consume(purpose, destination, user, code, flow):
    """Call inside an atomic block. Return a failure sentinel so failed attempts commit."""
    scope = scope_for(purpose, destination, user)
    challenge = Challenge.objects.select_for_update().filter(
        scope=scope, user=user, consumed=False, attempts__lt=5, expires__gt=timezone.now()).first()
    if not challenge:
        return None
    if purpose == "register" and challenge.registration.get("flow") != digest(flow):
        return None
    if not hmac.compare_digest(challenge.verifier, digest(scope, challenge.issued.isoformat(), code)):
        challenge.attempts += 1
        challenge.save(update_fields=["attempts"])
        return None
    changed = Challenge.objects.filter(pk=challenge.pk, consumed=False).update(
        consumed=True, registration={}, verifier="")
    return challenge if changed else None


def set_contact(user, destination):
    kind = channel(destination)
    VerifiedContact.objects.update_or_create(user=user, channel=kind, defaults={"destination": destination})
    if kind == "email":
        user.email = destination
        user.save(update_fields=["email"])
    else:
        user.profile.phone_number = destination
        user.profile.save(update_fields=["phone_number"])
    Challenge.objects.filter(user=user, consumed=False).update(consumed=True, verifier="")
