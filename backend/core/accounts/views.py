import secrets
from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoError
from django.db import IntegrityError, transaction
from django.middleware.csrf import get_token, rotate_token
from django.utils import timezone
from rest_framework import permissions, serializers
from rest_framework.authentication import SessionAuthentication
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken
from rest_framework_simplejwt.utils import get_md5_hash_password
from . import serializers as forms
from .authentication import issue, clear_session
from .models import BrowserSession, Challenge, Profile
from .services import (consume, digest, limit, resolve, send_challenge, set_contact, used)


def fail(status=400):
    return Response({"detail": "اطلاعات واردشده معتبر نیست یا اعتبار آن پایان یافته است."}, status=status)


def accepted():
    return Response({"detail": "در صورت امکان، کد تأیید ارسال می‌شود."}, status=202)


class FormView(GenericAPIView):
    def data(self):
        form = self.get_serializer(data=self.request.data)
        form.is_valid(raise_exception=True)
        return form.validated_data


class PublicForm(FormView):
    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    def initial(self, request, *args, **kwargs):
        SessionAuthentication().enforce_csrf(request)
        return super().initial(request, *args, **kwargs)


class Csrf(PublicForm):
    serializer_class = forms.CsrfResponse

    def get(self, request):
        return Response({"csrfToken": get_token(request)})


class RegisterView(PublicForm):
    serializer_class = forms.Registration

    def post(self, request):
        data = self.data()
        dest = data["destination"]
        limit(request, "request", dest, 6, data["username"])
        flow = request.COOKIES.get("gashto_flow") or secrets.token_urlsafe(32)
        send_challenge("register", dest, None, {
            "username": User.normalize_username(data["username"]),
            "password": make_password(data["password"]), "flow": digest(flow),
        })
        response = accepted()
        response.set_cookie("gashto_flow", flow, max_age=1800, httponly=True,
                            secure=settings.PRODUCTION, samesite="Lax", path="/api/")
        return response


class OTPView(FormView):
    permission_classes = [permissions.AllowAny]
    serializer_class = forms.OTPRequest

    def initial(self, request, *args, **kwargs):
        SessionAuthentication().enforce_csrf(request)
        return super().initial(request, *args, **kwargs)

    def post(self, request):
        data = self.data()
        purpose, dest = data["purpose"], data["destination"]
        user = resolve(purpose, dest, request.user)
        if purpose == "contact" and not user:
            return fail(401)
        limit(request, "request", dest, 6, user.pk if user else None)
        send_challenge(purpose, dest, user, flow=request.COOKIES.get("gashto_flow"))
        return accepted()


class VerifyView(OTPView):
    serializer_class = forms.Verify

    def post(self, request):
        data = self.data()
        purpose, dest = data["purpose"], data["destination"]
        user = resolve(purpose, dest, request.user)
        limit(request, "verify", dest, 12, user.pk if user else None)
        if purpose != "register" and not user:
            return fail()
        if purpose == "login" and not settings.OTP_ENABLED:
            return fail()
        try:
            with transaction.atomic():
                if user:
                    user = User.objects.select_for_update().get(pk=user.pk, is_active=True)
                challenge = consume(purpose, dest, user, data["code"], request.COOKIES.get("gashto_flow"))
                if not challenge:
                    return fail()
                if purpose == "register":
                    if used(dest):
                        return fail()
                    user = User.objects.create(username=challenge.registration["username"],
                                               password=challenge.registration["password"])
                    set_contact(user, dest)
                elif purpose == "recover":
                    password = data.get("new_password")
                    if not password:
                        return fail()
                    validate_password(password, user)
                    reset_password(user, password)
                    return clear_session()
                elif purpose == "contact":
                    if used(dest, user) or not user.check_password(data.get("current_password", "")):
                        return fail()
                    set_contact(user, dest)
                    BrowserSession.objects.filter(user=user).exclude(pk=request.auth["sid"]).delete()
                    return Response({"detail": "راه تماس تأیید شد."})
                rotate_token(request)
                response = issue(user)
                response.delete_cookie("gashto_flow", path="/api/")
                return response
        except (IntegrityError, User.DoesNotExist):
            return fail()
        except DjangoError as exc:
            raise serializers.ValidationError({"new_password": exc.messages}) from None


def reset_password(user, password):
    user.set_password(password)
    user.save(update_fields=["password"])
    BrowserSession.objects.filter(user=user).delete()
    Challenge.objects.filter(user=user).update(consumed=True, verifier="")


class LoginView(PublicForm):
    serializer_class = forms.Login

    def post(self, request):
        data = self.data()
        limit(request, "login", data["username"], 10)
        user = authenticate(request=request, **data)
        if not user or not user.is_active:
            return fail(401)
        rotate_token(request)
        return issue(user)


class RefreshView(PublicForm):
    serializer_class = forms.EmptyBody

    @transaction.atomic
    def post(self, request):
        try:
            token = RefreshToken(request.COOKIES.get("gashto_refresh", ""))
            session = BrowserSession.objects.select_for_update().select_related("user").get(
                pk=token["sid"], user_id=token["user_id"], refresh_id=token["jti"],
                expires__gt=timezone.now(), user__is_active=True)
            if token.get("hash_password") == get_md5_hash_password(session.user.password):
                return issue(session.user, session)
        except (TokenError, KeyError, BrowserSession.DoesNotExist, DjangoError):
            pass
        response = clear_session()
        response.status_code = 401
        response.data = {"detail": "نشست پایان یافته است. دوباره وارد شوید."}
        return response


class LogoutView(PublicForm):
    serializer_class = forms.EmptyBody

    def post(self, request):
        for name, cls in (("gashto_refresh", RefreshToken), ("gashto_access", AccessToken)):
            try:
                token = cls(request.COOKIES.get(name, ""))
                BrowserSession.objects.filter(pk=token["sid"], user_id=token["user_id"]).delete()
            except (TokenError, KeyError, DjangoError):
                continue
        return clear_session()


class ProfileView(FormView):
    serializer_class = forms.ProfileSerializer

    def get(self, request):
        profile, _ = Profile.objects.get_or_create(user=request.user)
        return Response(self.get_serializer(profile).data)

    @transaction.atomic
    def put(self, request):
        if {"email", "phone_number"} & set(request.data):
            raise serializers.ValidationError("برای تغییر تماس ابتدا آن را تأیید کنید.")
        profile, _ = Profile.objects.get_or_create(user=request.user)
        form = self.get_serializer(profile, data=request.data, partial=True)
        form.is_valid(raise_exception=True)
        form.save()
        return Response(form.data)

    patch = put


class SessionView(ProfileView):
    permission_classes = [permissions.AllowAny]
    http_method_names = ["get", "head", "options"]

    def get(self, request):
        if request.user.is_authenticated:
            return super().get(request)
        if request.COOKIES.get("gashto_refresh"):
            return fail(401)
        return Response({"user": None})


class PasswordChangeView(FormView):
    serializer_class = forms.PasswordChange

    def post(self, request):
        data = self.data()
        limit(request, "password", request.user.username, 8)
        with transaction.atomic():
            user = User.objects.select_for_update().get(pk=request.user.pk)
            if data["new_password"] != data["new_password2"] or not user.check_password(data["old_password"]):
                return fail()
            try:
                validate_password(data["new_password"], user)
            except DjangoError as exc:
                raise serializers.ValidationError({"new_password": exc.messages}) from None
            reset_password(user, data["new_password"])
        return clear_session()
