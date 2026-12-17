from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import SimpleRouter
from businesses.views import BusinessViewSet, ClaimViewSet, LocationViewSet
from common.media import MediaView
from notifications.views import NotificationViewSet
from plans.views import PlanViewSet
from saved.views import SavedViewSet
from travelogues.views import TravelogueViewSet

router = SimpleRouter()
router.register("businesses", BusinessViewSet)
router.register("business/locations", LocationViewSet, basename="business-location")
router.register("business/claims", ClaimViewSet)
router.register("plans", PlanViewSet)
router.register("travelogues", TravelogueViewSet)
router.register("saved", SavedViewSet)
router.register("notifications", NotificationViewSet)

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/search/", include("search.urls")),
    path("api/events/", include("events.urls")),
    path("api/ratings/", include("ratings.urls")),
    path("api/", include("accounts.urls")),
    path("api/", include("reservations.urls")),
    path("api/", include(router.urls)),
    path("api/media/<str:kind>/<int:pk>/", MediaView.as_view()),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger"),
]
