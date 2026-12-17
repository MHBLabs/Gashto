from urllib.parse import urlsplit
from django.db import transaction
from rest_framework import mixins, serializers, viewsets
from rest_framework.exceptions import ValidationError
from common.images import PhotosMixin
from search.models import Location
from .models import Business, Claim
from .services import approved, record


class BusinessSerializer(serializers.ModelSerializer):
    class Meta:
        model = Business
        fields = ["id", "name", "description", "user", "status", "reason"]
        read_only_fields = ["user", "status", "reason"]


class ClaimSerializer(serializers.ModelSerializer):
    location = serializers.PrimaryKeyRelatedField(
        queryset=Location.objects.filter(moderation_status="APPROVED", owner=None))

    class Meta:
        model = Claim
        fields = ["id", "location", "reason", "status", "review_reason"]
        read_only_fields = ["status", "review_reason"]


class LocationForm(PhotosMixin, serializers.ModelSerializer):
    photo_kind = "location"
    submit = serializers.BooleanField(write_only=True, required=False, default=True)
    phone = serializers.RegexField(r"^[+()0-9۰-۹ -]{7,32}$", required=False, allow_blank=True)

    class Meta:
        model = Location
        fields = ["id", "name", "category", "subcategory", "description", "address", "city",
                  "open_time", "close_time", "price_range_min", "price_range_max", "latitude",
                  "longitude", "phone", "website", "amenities", "moderation_status", "reason",
                  "is_verified", "photos", "submit", "clear_photos"]
        read_only_fields = ["moderation_status", "reason", "is_verified"]

    def validate(self, attrs):
        def value(key):
            return attrs.get(key, getattr(self.instance, key, None))
        sub = value("subcategory")
        if sub and sub.category_id != value("category").pk:
            raise ValidationError("زیردسته به دستهٔ انتخابی تعلق ندارد.")
        low, high = value("price_range_min"), value("price_range_max")
        if low is not None and high is not None and low > high:
            raise ValidationError("بازهٔ هزینه معتبر نیست.")
        for a, b in (("latitude", "longitude"), ("open_time", "close_time")):
            if (value(a) is None) != (value(b) is None):
                raise ValidationError("هر دو مقدار مختصات یا ساعت را وارد کنید.")
        if website := value("website"):
            parsed = urlsplit(website)
            if parsed.scheme not in ("https", "http") or parsed.username or parsed.password:
                raise ValidationError("نشانی وب‌سایت معتبر نیست.")
        return attrs

    def save(self, **kwargs):
        data = self.validated_data
        status = "PENDING" if data.pop("submit", True) else "DRAFT"
        files, clear = data.pop("photos", []), data.pop("clear_photos", False)
        item = super().save(**kwargs, moderation_status=status, reason="", is_verified=False)
        self.save_photos(item, files, clear)
        return item


class ManagedView(mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin,
                  viewsets.GenericViewSet):
    @transaction.atomic
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)


class EditableView(mixins.UpdateModelMixin, ManagedView):
    @transaction.atomic
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)


class BusinessViewSet(EditableView):
    serializer_class = BusinessSerializer
    queryset = Business.objects.all()

    def get_queryset(self):
        return self.queryset.filter(user_id=self.request.user.pk).order_by("-pk")

    def perform_create(self, serializer):
        if self.get_queryset().exists():
            raise ValidationError("قبلاً درخواست داده‌اید.")
        record(serializer.save(user=self.request.user), self.request.user)

    def perform_update(self, serializer):
        if serializer.instance.status not in {"REJECTED", "DRAFT"}:
            raise ValidationError("ویرایش در این وضعیت ممکن نیست.")
        record(serializer.save(status="PENDING", reason=""), self.request.user)


class LocationViewSet(EditableView):
    queryset = Location.objects.all()
    serializer_class = LocationForm

    def get_queryset(self):
        return self.queryset.filter(owner_id=self.request.user.pk).prefetch_related("photos").order_by("-pk")

    def perform_create(self, serializer):
        approved(self.request.user)
        record(serializer.save(owner=self.request.user), self.request.user)

    def perform_update(self, serializer):
        approved(self.request.user)
        if serializer.instance.moderation_status == "SUSPENDED":
            raise ValidationError("ویرایش مکان تعلیق‌شده مجاز نیست.")
        record(serializer.save(), self.request.user)


class ClaimViewSet(ManagedView):
    serializer_class = ClaimSerializer
    queryset = Claim.objects.all()

    def get_queryset(self):
        return self.queryset.filter(business__user_id=self.request.user.pk).order_by("-pk")

    def perform_create(self, serializer):
        business = approved(self.request.user)
        if self.get_queryset().filter(location=serializer.validated_data["location"], status="PENDING").exists():
            raise ValidationError("درخواست در حال بررسی است.")
        record(serializer.save(business=business), self.request.user)
