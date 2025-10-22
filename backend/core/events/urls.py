from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import EventViewSet

router = DefaultRouter()
router.register(r'events', EventViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('create_from_location/', EventViewSet.as_view({'post': 'create_from_location'}), name='create_from_location'),
]