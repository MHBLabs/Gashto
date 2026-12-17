from datetime import datetime, timezone as tz
from django.conf import settings
from django.utils import timezone
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.response import Response
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.tokens import RefreshToken
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from .models import BrowserSession


class CookieJWT(JWTAuthentication):
    def authenticate(self, request):
        raw = request.COOKIES.get("gashto_access")
        if not raw:
            return None
        SessionAuthentication().enforce_csrf(request)
        token = self.get_validated_token(raw)
        user = self.get_user(token)
        if not token.get("sid") or not BrowserSession.objects.filter(
                pk=token["sid"], user=user, expires__gt=timezone.now()).exists():
            raise AuthenticationFailed("نشست پایان یافته است.")
        return user, token


class CookieSchema(OpenApiAuthenticationExtension):
    target_class = "accounts.authentication.CookieJWT"
    name = "cookieAuth"

    def get_security_definition(self, auto_schema):
        return {"type": "apiKey", "in": "cookie", "name": "gashto_access"}


def issue(user, session=None):
    if not user.is_active:
        raise AuthenticationFailed("حساب فعال نیست.")
    refresh = RefreshToken.for_user(user)
    session = session or BrowserSession(user=user)
    session.refresh_id = refresh["jti"]
    session.expires = datetime.fromtimestamp(refresh["exp"], tz.utc)
    session.save()
    refresh["sid"] = str(session.pk)
    response = Response({"username": user.username})
    for name, value, path, seconds in (
        ("gashto_access", refresh.access_token, "/api/", 300),
        ("gashto_refresh", refresh, "/api/", 86400),
    ):
        response.set_cookie(name, str(value), max_age=seconds, path=path, httponly=True,
                            secure=settings.PRODUCTION, samesite="Lax")
    return response


def clear_session():
    response = Response(status=204)
    for name in ("gashto_access", "gashto_refresh"):
        response.delete_cookie(name, path="/api/", samesite="Lax")
    return response
