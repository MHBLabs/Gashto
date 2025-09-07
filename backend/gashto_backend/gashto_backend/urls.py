from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from core.views import LocationViewSet, EventViewSet, CategoryViewSet, SubCategoryViewSet

router = DefaultRouter()
router.register(r'locations', LocationViewSet)
router.register(r'events', EventViewSet)
router.register(r'categories', CategoryViewSet)
router.register(r'subcategories', SubCategoryViewSet)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include(router.urls)),
    path('api/', include('core.urls')),
]
