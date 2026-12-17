from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q


class Category(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name


class Subcategory(models.Model):
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="subcategories")
    name = models.CharField(max_length=100)

    class Meta:
        ordering = ["name", "pk"]
        constraints = [
            models.UniqueConstraint(fields=["category", "name"], name="unique_subcategory_name")
        ]

    def __str__(self):
        return self.name


class Location(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "پیش‌نویس"
        PENDING = "PENDING", "منتظر بررسی"
        APPROVED = "APPROVED", "تأیید شده"
        REJECTED = "REJECTED", "رد شده"
        SUSPENDED = "SUSPENDED", "تعلیق شده"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                              related_name="owned_locations", null=True, blank=True)
    name = models.CharField(max_length=200)
    description = models.TextField(max_length=5000, blank=True)
    city = models.CharField(max_length=100)
    category = models.ForeignKey(Category, on_delete=models.PROTECT)
    subcategory = models.ForeignKey(Subcategory, on_delete=models.PROTECT, null=True, blank=True)
    address = models.TextField(max_length=1000)
    phone = models.CharField(max_length=32, blank=True)
    website = models.URLField(max_length=500, blank=True)
    amenities = models.TextField(max_length=2000, blank=True)
    open_time = models.TimeField(null=True, blank=True)
    close_time = models.TimeField(null=True, blank=True)
    price_range_min = models.PositiveIntegerField(null=True, blank=True)
    price_range_max = models.PositiveIntegerField(null=True, blank=True)
    latitude = models.FloatField(null=True, blank=True, validators=[
        MinValueValidator(-90), MaxValueValidator(90)])
    longitude = models.FloatField(null=True, blank=True, validators=[
        MinValueValidator(-180), MaxValueValidator(180)])
    moderation_status = models.CharField(max_length=12, choices=Status.choices,
                                         default=Status.APPROVED)
    is_verified = models.BooleanField(default=False)
    reason = models.TextField(blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["moderation_status", "city", "category"]),
            models.Index(fields=["moderation_status", "price_range_max"]),
        ]
        constraints = [
            models.CheckConstraint(condition=Q(price_range_min__lte=F("price_range_max")),
                                   name="location_price_order"),
            models.CheckConstraint(condition=Q(latitude__range=(-90, 90), longitude__range=(-180, 180)),
                                   name="valid_location_coords"),
            models.CheckConstraint(condition=Q(moderation_status__in=[
                "DRAFT", "PENDING", "APPROVED", "REJECTED", "SUSPENDED"]),
                name="location_known_status"),
        ]

    def __str__(self):
        return self.name


class LocationPhoto(models.Model):
    location = models.ForeignKey(Location, related_name="photos", on_delete=models.CASCADE)
    image = models.ImageField(upload_to="locations/")


class LocationSource(models.Model):
    """Private provenance, holding original business fields only. Never public."""
    class Decision(models.TextChoices):
        EXISTING = "EXISTING", "رکورد اصلی"
        MATCH = "MATCH", "ادغام"
        REVIEW = "REVIEW", "نیازمند بررسی"
        DUPLICATE = "DUPLICATE", "نسخهٔ تکراری در صف"
        INVALID = "INVALID", "نامعتبر"
        SYNTHETIC = "SYNTHETIC", "آزمایشی"

    source = models.CharField(max_length=150)
    source_id = models.CharField(max_length=160)
    batch = models.UUIDField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    source_location = models.OneToOneField(Location, on_delete=models.PROTECT, null=True,
                                            blank=True, related_name="provenance")
    canonical = models.ForeignKey(Location, related_name="sources", on_delete=models.PROTECT,
                                  null=True, blank=True)
    decision = models.CharField(max_length=16, choices=Decision.choices, db_index=True)
    duplicate_of = models.ForeignKey("self", on_delete=models.RESTRICT, null=True, blank=True,
                                     related_name="duplicates")
    reason = models.CharField(max_length=250)
    data = models.JSONField()
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                    null=True, blank=True, related_name="+")
    review_note = models.CharField(max_length=250, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["source", "source_id"], name="unique_location_origin")
        ]

    def __str__(self):
        return f"{self.source} · {self.source_id}"
