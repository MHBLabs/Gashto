from django.core.management.base import BaseCommand
from django.utils import timezone
from accounts.models import BrowserSession, Challenge, RateBucket


class Command(BaseCommand):
    help = "Remove expired sessions, OTP verifiers and rate buckets."

    def handle(self, *args, **kwargs):
        now = timezone.now()
        for model in (BrowserSession, Challenge, RateBucket):
            model.objects.filter(expires__lt=now).delete()
