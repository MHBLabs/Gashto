from rest_framework import serializers

from common.fields import SavedField
from .models import Category, Location, Subcategory


class SubcategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Subcategory
        fields = ["id", "name", "category"]


class CategorySummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name"]


class CategorySerializer(CategorySummarySerializer):
    subcategories = SubcategorySerializer(many=True, read_only=True)

    class Meta(CategorySummarySerializer.Meta):
        fields = ["id", "name", "subcategories"]


class LocationSerializer(serializers.ModelSerializer):
    category = CategorySummarySerializer(read_only=True)
    subcategory = SubcategorySerializer(read_only=True)
    photos = serializers.SerializerMethodField()
    is_saved = SavedField("location")

    def get_photos(self, obj) -> list[str]:
        return [f"/api/media/location/{photo.pk}/" for photo in obj.photos.all()]

    class Meta:
        model = Location
        fields = ["id", "name", "description", "city", "category", "subcategory", "address",
                  "open_time", "close_time", "price_range_min", "price_range_max", "latitude",
                  "longitude", "phone", "website", "amenities", "is_verified", "photos", "is_saved"]
        read_only_fields = fields


class DiscoveryFilters(serializers.Serializer):
    q = serializers.CharField(max_length=200, required=False, allow_blank=True)
    city = serializers.CharField(max_length=100, required=False, allow_blank=True)
    category = serializers.IntegerField(min_value=1, max_value=2**63 - 1, required=False)
    subcategory = serializers.IntegerField(min_value=1, max_value=2**63 - 1, required=False)
    budget = serializers.IntegerField(min_value=0, max_value=2147483647, required=False)
    date = serializers.DateField(required=False)
    time = serializers.TimeField(required=False)
