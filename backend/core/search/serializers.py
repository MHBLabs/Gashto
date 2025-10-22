from rest_framework import serializers
from .models import Category, Location

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name']

class LocationSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    class Meta:
        model = Location
        fields = ['id', 'name', 'description',
         'city', 'category', 'address', 'open_time',
          'close_time', 'price_range_min', 'price_range_max', 'latitude', 'longitude']