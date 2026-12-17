from django.contrib import admin
from .models import Event


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("title", "location", "date", "time", "creator")

    def get_readonly_fields(self, request, obj=None):
        if obj and obj.reservation_slots.exists():
            return ("location", "date", "time", "creator")
        return ("creator",) if obj else ()
