from rest_framework import serializers
from .models import Category, SubCategory, Location, Event
from django.contrib.auth.models import User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email']


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name']


class SubCategorySerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), source='category', write_only=True
    )

    class Meta:
        model = SubCategory
        fields = ['id', 'name', 'category', 'category_id']


# class LocationSerializer(serializers.ModelSerializer):
#     category = CategorySerializer(read_only=True)
#     subcategory = SubCategorySerializer(read_only=True)
#     category_id = serializers.PrimaryKeyRelatedField(
#         queryset=Category.objects.all(), source='category', write_only=True
#     )
#     subcategory_id = serializers.PrimaryKeyRelatedField(
#         queryset=SubCategory.objects.all(), source='subcategory', write_only=True
#     )
#     owner = UserSerializer(read_only=True)

#     class Meta:
#         model = Location
#         fields = '__all__'

class LocationSerializer(serializers.ModelSerializer):
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(), source='category')
    subcategory_id = serializers.PrimaryKeyRelatedField(
        queryset=SubCategory.objects.all(), source='subcategory')

    class Meta:
        model = Location
        fields = ['id', 'name', 'category_id', 'subcategory_id', 'address',
                  'price_range_min', 'price_range_max', 'rating', 'description', 'images', 'approved']
        read_only_fields = ['rating', 'approved']


class EventSerializer(serializers.ModelSerializer):
    locations = LocationSerializer(many=True)
    creator = UserSerializer(read_only=True)
    participants = UserSerializer(many=True, read_only=True)

    class Meta:
        model = Event
        fields = '__all__'
