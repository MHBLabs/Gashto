from django.contrib import admin
from .models import Travelogue, TravelogueReport


@admin.register(TravelogueReport)
class ReportAdmin(admin.ModelAdmin):
    list_display = ("travelogue", "reporter", "reviewed", "created_at")
    list_filter = ("reviewed",)
    readonly_fields = ("travelogue", "reporter", "reason", "created_at")

    def has_add_permission(self, request):
        return False


@admin.register(Travelogue)
class PostAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "hidden")
    list_filter = ("hidden",)
    readonly_fields = [f.name for f in Travelogue._meta.fields if f.name != "hidden"]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
