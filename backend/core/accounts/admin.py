from django.contrib import admin
from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "city", "created_at")
    readonly_fields = ("user", "phone_number", "avatar", "created_at", "updated_at")

    def has_add_permission(self, request):
        return False
