from django.urls import re_path
from rest_framework.routers import SimpleRouter

from .views import ReservationViewSet, SettingsView, SlotViewSet

router = SimpleRouter()
router.register("slots", SlotViewSet, basename="reservation-slot")
router.register("reservations", ReservationViewSet, basename="reservation")
urlpatterns = [
    re_path(r"^reservation-settings/(?P<location_id>[0-9]{1,18})/$",
            SettingsView.as_view(), name="reservation-settings"),
    *router.urls,
]
