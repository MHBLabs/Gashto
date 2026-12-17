from django.core.management.base import BaseCommand

from reservations.services import expire_pending


class Command(BaseCommand):
    help = "Expire elapsed pending reservation holds and release their guest capacity."

    def handle(self, *args, **options):
        self.stdout.write(f"Expired holds: {expire_pending()}")
