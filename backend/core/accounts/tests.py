from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
import re
import secrets
from threading import Barrier
from unittest.mock import patch
from django.contrib.auth.models import User
from django.core import mail
from django.db import connections, close_old_connections
from django.test import TransactionTestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken
from .models import BrowserSession, Challenge, VerifiedContact
from .services import send_challenge, consume
from django.db import transaction, OperationalError
import time


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class AuthTests(TransactionTestCase):
    def setUp(self):
        self.client = APIClient(enforce_csrf_checks=True)
        self.dest = "fixture@example.org"
        self.password = secrets.token_urlsafe(24)
        self.details = {"username": "demo", "password": self.password, "password2": self.password,
                        "destination": self.dest}
        self.base = {"destination": self.dest, "purpose": "register"}

    def post(self, url, data=None):
        token = self.client.get("/api/csrf/").json()["csrfToken"]
        return self.client.post(f"/api/{url}/", data or {}, format="json", HTTP_X_CSRFTOKEN=token)

    def start(self):
        response = self.post("register", self.details)
        self.assertEqual(response.status_code, 202)
        self.assertNotIn("gashto_access", response.cookies)
        self.assertFalse(User.objects.exists())
        self.assertEqual(len(mail.outbox), 1)
        self.code = re.search(r"[0-9]{6}", mail.outbox[0].body)[0]
        self.assertNotIn(self.code, str(response.data))
        self.assertNotEqual(Challenge.objects.get().verifier, self.code)

    def register(self):
        self.start()
        response = self.post("otp/verify", {**self.base, "code": self.code})
        self.assertEqual(response.status_code, 200)
        return response

    def test_registration_gate_csrf_cookie_refresh_replay_logout(self):
        self.assertEqual(self.client.post("/api/register/", self.details).status_code, 403)
        self.start()
        self.assertEqual(self.post("login", self.details).status_code, 401)
        self.assertEqual(self.post("token", self.details).status_code, 404)
        self.assertEqual(self.post("otp/verify", {**self.base, "code": self.code}).status_code, 200)
        self.assertEqual(self.post("otp/verify", {**self.base, "code": self.code}).status_code, 400)
        self.assertTrue(self.client.cookies["gashto_refresh"]["httponly"])
        self.assertEqual(self.client.get("/api/profile/").status_code, 200)
        self.assertEqual(self.client.post("/api/logout/").status_code, 403)
        self.assertEqual(self.client.post("/api/token/refresh/").status_code, 403)
        old = self.client.cookies["gashto_refresh"].value
        token = AccessToken(self.client.cookies["gashto_access"].value)
        token.set_exp(lifetime=timedelta(seconds=-15))
        self.client.cookies["gashto_access"] = str(token)
        self.assertEqual(self.client.get("/api/session/").status_code, 401)
        self.assertEqual(self.post("token/refresh").status_code, 200)
        fresh = self.client.cookies["gashto_refresh"].value
        access = self.client.cookies["gashto_access"].value
        self.client.cookies["gashto_refresh"] = old
        self.assertEqual(self.post("token/refresh").status_code, 401)
        self.client.cookies["gashto_refresh"] = fresh
        self.assertEqual(self.post("logout").status_code, 204)
        self.client.cookies["gashto_refresh"] = fresh
        self.client.cookies["gashto_access"] = access
        self.assertEqual(self.post("token/refresh").status_code, 401)
        self.assertEqual(self.client.get("/api/profile/").status_code, 401)
        self.assertFalse(BrowserSession.objects.exists())

    def test_wrong_code_expiry_and_resend(self):
        self.start()
        self.post("otp/request", self.base)
        self.assertEqual(len(mail.outbox), 1)
        wrong = f"{(int(self.code)+1)%1000000:06d}"
        for _ in range(5):
            self.assertEqual(self.post("otp/verify", {**self.base, "code": wrong}).status_code, 400)
        self.assertEqual(Challenge.objects.get().attempts, 5)
        self.assertEqual(self.post("otp/verify", {**self.base, "code": self.code}).status_code, 400)
        Challenge.objects.update(issued=timezone.now() - timedelta(minutes=2))
        self.post("otp/request", self.base)
        self.assertEqual(len(mail.outbox), 2)
        code = re.search(r"[0-9]{6}", mail.outbox[-1].body)[0]
        Challenge.objects.update(expires=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.post("otp/verify", {**self.base, "code": code}).status_code, 400)
        self.assertFalse(User.objects.exists())

    def test_registration_retry_and_cross_browser_binding(self):
        self.start()
        other = APIClient(enforce_csrf_checks=True)
        csrf = other.get("/api/csrf/").json()["csrfToken"]
        response = other.post("/api/otp/verify/", {**self.base, "code": self.code},
                              format="json", HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(response.status_code, 400)
        self.post("register", self.details)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(self.post("otp/verify", {**self.base, "code": self.code}).status_code, 200)

    def test_logout_without_refresh_revokes_access(self):
        self.register()
        del self.client.cookies["gashto_refresh"]
        saved = self.client.cookies["gashto_access"].value
        self.assertEqual(self.post("logout").status_code, 204)
        self.client.cookies["gashto_access"] = saved
        self.assertEqual(self.client.get("/api/profile/").status_code, 401)

    def test_disabled_otp_login_and_legacy_password_login(self):
        user = User.objects.create_user(username="legacy", password=self.password, email=self.dest)
        self.assertEqual(self.post("login", {"username": "legacy", "password": self.password}).status_code, 200)
        self.post("otp/request", {"destination": self.dest, "purpose": "recover"})
        self.assertEqual(len(mail.outbox), 0)
        VerifiedContact.objects.create(user=user, channel="email", destination=self.dest)
        with self.settings(OTP_ENABLED=False):
            self.post("otp/request", {"destination": self.dest, "purpose": "login"})
            self.assertEqual(len(mail.outbox), 0)

    def test_login_throttle(self):
        with patch("accounts.views.authenticate", return_value=None):
            for _ in range(10):
                self.assertEqual(self.post("login", self.details).status_code, 401)
            self.assertEqual(self.post("login", self.details).status_code, 429)

    def test_contact_and_recovery(self):
        self.register()
        self.assertEqual(self.client.get("/api/profile/").json()["email"], self.dest)
        self.assertEqual(self.client.patch("/api/profile/", {"email": self.dest}).status_code, 403)
        dest = "second@example.org"
        for purpose in ("contact", "recover", "login"):
            data = {"destination": dest, "purpose": purpose}
            self.assertEqual(self.post("otp/request", data).status_code, 202)
            code = re.search(r"[0-9]{6}", mail.outbox[-1].body)[0]
            response = self.post("otp/verify", {**data, "code": code, "current_password": self.password,
                                                "new_password": secrets.token_urlsafe(20)})
            self.assertIn(response.status_code, (200, 204))
            if purpose == "recover":
                self.assertEqual(self.post("login", self.details).status_code, 401)
                self.assertFalse(BrowserSession.objects.exists())
        self.assertEqual(VerifiedContact.objects.get().destination, dest)

    def test_password_change_revokes_session(self):
        self.register()
        new = secrets.token_urlsafe(18)
        self.assertEqual(self.post("change-password", {"old_password": self.password,
                         "new_password": new, "new_password2": new}).status_code, 204)
        self.assertFalse(BrowserSession.objects.exists())
        self.assertEqual(self.post("login", {**self.details, "password": new}).status_code, 200)

    def test_sms_mock_and_quota(self):
        phone = "+989121234567"
        with patch("accounts.services.deliver") as delivery:
            self.post("register", {**self.details, "destination": phone})
            code = delivery.call_args.args[1]
            self.assertEqual(self.post("otp/verify", {**self.base, "destination": phone,
                                                        "code": code}).status_code, 200)
            self.assertEqual(User.objects.get().profile.phone_number, phone)
            for _ in range(6):
                result = self.post("otp/request", {"destination": phone, "purpose": "login"})
            self.assertEqual(result.status_code, 429)

    def test_competing_redemptions(self):
        user = User.objects.create_user(username="race")
        VerifiedContact.objects.create(user=user, channel="email", destination=self.dest)
        send_challenge("login", self.dest, user)
        code = re.search(r"[0-9]{6}", mail.outbox[-1].body)[0]
        barrier = Barrier(2)

        def redeem():
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                for attempt in range(8):
                    try:
                        with transaction.atomic():
                            return bool(consume("login", self.dest, user, code, None))
                    except OperationalError as error:
                        if "locked" not in str(error).lower() or attempt == 7:
                            raise
                        time.sleep(0.03)
            finally:
                connections.close_all()

        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sorted(pool.map(lambda _: redeem(), range(2))), [False, True])
