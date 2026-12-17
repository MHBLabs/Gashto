from rest_framework.routers import DefaultRouter

from .views import CategoryViewSet, LocationViewSet, SubcategoryViewSet

router = DefaultRouter()
router.register("categories", CategoryViewSet)
router.register("subcategories", SubcategoryViewSet)
router.register("locations", LocationViewSet)

urlpatterns = router.urls
