from django.contrib import admin

from .models import Category, SubCategory, Location, Event


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'created_at')
    search_fields = ('name',)
    list_filter = ('created_at',)


@admin.register(SubCategory)
class SubCategoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'category', 'created_at')
    search_fields = ('name', 'category__name')
    list_filter = ('category', 'created_at')


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'category', 'subcategory', 'price_range_min',
                    'price_range_max', 'rating', 'approved', 'created_at')
    search_fields = ('name', 'address', 'category__name', 'subcategory__name')
    list_filter = ('category', 'subcategory', 'approved', 'created_at')
    raw_id_fields = ('owner',)


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'creator', 'is_public', 'created_at')
    search_fields = ('title', 'creator__username')
    list_filter = ('is_public', 'created_at')
    filter_horizontal = ('locations', 'participants')
