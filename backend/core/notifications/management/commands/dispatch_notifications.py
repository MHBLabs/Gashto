from django.core.management.base import BaseCommand
from notifications.models import Notification
from notifications.services import dispatch


class Command(BaseCommand):
    help = "Retry committed in-app deliveries after interruption."

    def handle(self, *args, **kwargs):
        self.stdout.write(str(dispatch(Notification.objects.filter(delivered=False).values_list("pk", flat=True))))
