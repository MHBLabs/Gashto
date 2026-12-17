from django.urls import path
from . import views

urlpatterns = [
    path("csrf/", views.Csrf.as_view()),
    path("register/", views.RegisterView.as_view(), name="register"),
    path("login/", views.LoginView.as_view(), name="login"),
    path("otp/request/", views.OTPView.as_view()),
    path("otp/verify/", views.VerifyView.as_view()),
    path("logout/", views.LogoutView.as_view(), name="logout"),
    path("session/", views.SessionView.as_view()),
    path("profile/", views.ProfileView.as_view(), name="profile"),
    path("change-password/", views.PasswordChangeView.as_view(), name="change_password"),
    path("token/refresh/", views.RefreshView.as_view(), name="token_refresh"),
]
