from django.urls import path
from .views import RegisterView, LoginView, LogoutView, LocationCreateView, LocationCreateView, AdminLocationApprovalView
from rest_framework_simplejwt.views import TokenRefreshView

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('locations/create/', LocationCreateView.as_view(), name='location_create'),
    path('admin/locations/pending/', AdminLocationApprovalView.as_view(),
         name='admin_locations_pending'),
    path('admin/locations/<int:pk>/', AdminLocationApprovalView.as_view(),
         name='admin_location_approve'),
]
