"""Common settings. Local secrets are loaded from the project root."""
import os
from datetime import timedelta
from pathlib import Path
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv
from corsheaders.defaults import default_headers

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR.parent.parent / ".env")
ENVIRONMENT = os.getenv("GASHTO_ENV", "development")
if ENVIRONMENT not in ("development", "production"):
    raise ImproperlyConfigured("GASHTO_ENV must be development or production.")
PRODUCTION = ENVIRONMENT == "production"
DEBUG = not PRODUCTION and os.getenv("DEBUG", "0") == "1"
SECRET_KEY = os.environ["SECRET_KEY"]
OTP_SECRET = os.environ["OTP_SECRET"]
if min(len(SECRET_KEY), len(OTP_SECRET)) < 50 or SECRET_KEY == OTP_SECRET:
    raise ImproperlyConfigured("Set two independent, high-entropy secrets (50+ characters).")


def csv_env(key, local):
    return [v.strip() for v in os.getenv(key, "" if PRODUCTION else local).split(",") if v.strip()]


ALLOWED_HOSTS = csv_env("ALLOWED_HOSTS", "localhost,127.0.0.1")
CORS_ALLOWED_ORIGINS = csv_env("WEB_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
CSRF_TRUSTED_ORIGINS = CORS_ALLOWED_ORIGINS
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_HEADERS = (*default_headers, "idempotency-key")
RESERVATION_HOLD_MINUTES = max(1, min(60, int(os.getenv("RESERVATION_HOLD_MINUTES", "15"))))
if PRODUCTION and (not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS or
                   any(not origin.startswith("https://") for origin in CORS_ALLOWED_ORIGINS)):
    raise ImproperlyConfigured("Configure exact production hosts and HTTPS origins.")
SECURE_SSL_REDIRECT = SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = PRODUCTION
SECURE_HSTS_SECONDS = 31536000 if PRODUCTION else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = PRODUCTION
SECURE_HSTS_PRELOAD = PRODUCTION and os.getenv("HSTS_PRELOAD") == "1"
SECURE_REFERRER_POLICY = "same-origin"
CSRF_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = CSRF_COOKIE_SAMESITE = "Lax"
DATA_UPLOAD_MAX_MEMORY_SIZE = 2 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 1024 * 1024
DATA_UPLOAD_MAX_NUMBER_FILES = 6
DATA_UPLOAD_MAX_NUMBER_FIELDS = 300
FILE_UPLOAD_TEMP_DIR = os.getenv("GASHTO_UPLOAD_TMP") or None
INSTALLED_APPS = [
    "django.contrib.admin", "django.contrib.auth", "django.contrib.contenttypes",
    "django.contrib.sessions", "django.contrib.messages", "django.contrib.staticfiles",
    "rest_framework", "corsheaders", "drf_spectacular", "drf_spectacular_sidecar",
    "accounts", "search", "events", "ratings", "notifications", "businesses",
    "plans", "travelogues", "saved", "reservations",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware", "corsheaders.middleware.CorsMiddleware",
    "common.http.Limits", "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware", "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware", "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["accounts.authentication.CookieJWT"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PAGINATION_CLASS": "common.http.Pages",
    "PAGE_SIZE": 20,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "common.http.errors",
    "DEFAULT_THROTTLE_CLASSES": ["rest_framework.throttling.AnonRateThrottle",
                                 "rest_framework.throttling.UserRateThrottle"],
    "DEFAULT_THROTTLE_RATES": {"anon": "180/min", "user": "360/min"},
    "NUM_PROXIES": 0,
}
SPECTACULAR_SETTINGS = {
    "TITLE": "Gashto API", "VERSION": "2.0", "SERVE_INCLUDE_SCHEMA": False,
    "SWAGGER_UI_DIST": "SIDECAR", "SWAGGER_UI_FAVICON_HREF": "SIDECAR",
    "COMPONENT_SPLIT_REQUEST": True,
    "ENUM_NAME_OVERRIDES": {
        "ReservationStatus": "reservations.models.Status",
        "ModerationStatus": "businesses.models.MODERATION_CHOICES",
    },
}
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=5), "REFRESH_TOKEN_LIFETIME": timedelta(days=1),
    "ROTATE_REFRESH_TOKENS": True, "BLACKLIST_AFTER_ROTATION": True,
    # SimpleJWT compares the password fingerprint on each authenticated request.
    "CHECK_REVOKE_TOKEN": True,
}
ROOT_URLCONF = "core.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates", "DIRS": [], "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.debug", "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth", "django.contrib.messages.context_processors.messages",
    ]},
}]
WSGI_APPLICATION = "core.wsgi.application"
DATABASES = {"default": {
    "ENGINE": "django.db.backends.sqlite3", "NAME": os.getenv("GASHTO_DB") or BASE_DIR / "db.sqlite3",
    "OPTIONS": {"timeout": 20, "transaction_mode": "IMMEDIATE"},
    "TEST": {"NAME": os.getenv("GASHTO_TEST_DB") or None},
}}
if os.getenv("PGDATABASE"):
    DATABASES["default"] = {
        "ENGINE": "django.db.backends.postgresql", "NAME": os.environ["PGDATABASE"],
        "CONN_MAX_AGE": int(os.getenv("PG_CONN_MAX_AGE", "60")),
        "CONN_HEALTH_CHECKS": True,
        "USER": os.environ["PGUSER"], "PASSWORD": os.environ["PGPASSWORD"],
        "HOST": os.environ["PGHOST"], "PORT": os.getenv("PGPORT", "5432"),
        "OPTIONS": {"sslmode": os.getenv("PGSSLMODE", "verify-full")},
    }
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation." + name} for name in
    ("UserAttributeSimilarityValidator", "MinimumLengthValidator", "CommonPasswordValidator",
     "NumericPasswordValidator")
]
OTP_ENABLED = os.getenv("OTP_ENABLED", "1") == "1"
OTP_SECONDS = min(600, max(60, int(os.getenv("OTP_SECONDS", "300"))))
OTP_RESEND_SECONDS = max(30, int(os.getenv("OTP_RESEND_SECONDS", "60")))
SMS_PROVIDER = os.getenv("SMS_PROVIDER", "")
EMAIL_BACKEND = os.getenv("EMAIL_BACKEND", "django.core.mail.backends.locmem.EmailBackend")
if EMAIL_BACKEND not in ("django.core.mail.backends.smtp.EmailBackend",
                         "django.core.mail.backends.locmem.EmailBackend"):
    raise ImproperlyConfigured("Use SMTP or the isolated test backend.")
EMAIL_HOST = os.getenv("EMAIL_HOST", "")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "587"))
EMAIL_USE_TLS = True
EMAIL_TIMEOUT = 8
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "noreply@localhost")
LANGUAGE_CODE = "fa"
TIME_ZONE = "Asia/Tehran"
USE_I18N = USE_TZ = True
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_ROOT = BASE_DIR / "media"
MEDIA_URL = "/protected/"
if os.getenv("TRUST_GATEWAY") == "1":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    MIDDLEWARE.insert(0, "common.http.gateway")
    if os.getenv("PROMETHEUS_MULTIPROC_DIR"):
        MIDDLEWARE.insert(0, "common.metrics.observe")
    CACHES = {"default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": f"redis://:{os.environ['REDIS_KEY']}@redis:6379/1",
    }}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
