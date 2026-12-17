import uuid
from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    bio = models.TextField(max_length=500, blank=True, verbose_name="بیوگرافی")
    phone_number = models.CharField(max_length=20, blank=True, verbose_name="شماره تلفن")
    birth_date = models.DateField(null=True, blank=True, verbose_name="تاریخ تولد")
    avatar = models.ImageField(upload_to="avatars/", null=True, blank=True, verbose_name="تصویر پروفایل")
    city = models.CharField(max_length=100, blank=True, verbose_name="شهر")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "پروفایل"
        verbose_name_plural = "پروفایل‌ها"

    def __str__(self):
        return f"پروفایل {self.user.username}"


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, raw=False, **kwargs):
    if created and not raw:
        Profile.objects.get_or_create(user=instance)


class VerifiedContact(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    channel = models.CharField(max_length=6)
    destination = models.CharField(max_length=254, unique=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "channel"], name="one_contact_per_channel")]


class Challenge(models.Model):
    # Only a keyed digest of the destination and code is persisted.
    scope = models.CharField(max_length=64, unique=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True)
    verifier = models.CharField(max_length=64)
    registration = models.JSONField(default=dict)
    issued = models.DateTimeField()
    expires = models.DateTimeField(db_index=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    consumed = models.BooleanField(default=False)


class BrowserSession(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    refresh_id = models.CharField(max_length=64)
    expires = models.DateTimeField(db_index=True)


class RateBucket(models.Model):
    key = models.CharField(max_length=64, primary_key=True)
    hits = models.PositiveIntegerField(default=0)
    expires = models.DateTimeField(db_index=True)
