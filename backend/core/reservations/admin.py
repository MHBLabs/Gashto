from django.contrib import admin

from .models import Reservation, ReservationStatusHistory, ReservationTimeSlot


class ReadOnlyAdmin(admin.ModelAdmin):
    # Staff use the same validated API actions as managers.
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Reservation)
class ReservationAdmin(ReadOnlyAdmin):
    list_display = ["tracking_code", "user", "slot", "guests", "status", "created_at"]
    list_filter = ["status", "slot__date"]
    search_fields = ["tracking_code"]
    list_select_related = ["user", "slot"]


@admin.register(ReservationTimeSlot)
class SlotAdmin(ReadOnlyAdmin):
    list_display = ["location", "event", "date", "start_time", "capacity", "occupied", "blocked"]
    list_filter = ["date", "blocked"]
    list_select_related = ["location", "event"]


@admin.register(ReservationStatusHistory)
class StatusAdmin(ReadOnlyAdmin):
    list_display = ["reservation", "actor", "status", "created_at"]
    list_filter = ["status", "created_at"]
    list_select_related = ["actor", "reservation"]
