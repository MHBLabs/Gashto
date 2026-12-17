"""End-to-end DRF integration checks on isolated fixtures."""
import io
import tempfile
from datetime import time, timedelta
from PIL import Image
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework.exceptions import ValidationError
from businesses.models import Business, Claim, ReviewHistory
from businesses.services import review
from events.models import Event
from notifications.models import Notification
from notifications.services import notify
from ratings.models import Rating
from saved.models import SavedItem
from search.models import Category, Location
from travelogues.models import Travelogue, TravelogueReport
from .models import Plan


def photo():
    raw = io.BytesIO()
    Image.new("RGB", (50, 50), "#347462").save(raw, "PNG")
    return SimpleUploadedFile("test.png", raw.getvalue(), content_type="image/png")


class Integration(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.me, self.other, self.staff = [User.objects.create_user(username=n) for n in ("one", "two", "staff")]
        self.staff.is_staff = True
        self.staff.save()
        self.client.force_authenticate(self.me)
        self.cat = Category.objects.create(name="گشت")
        self.loc, self.second = [Location.objects.create(name=name, address="نشانی", category=self.cat,
                                 city="تهران", price_range_min=0, price_range_max=100)
                                 for name in ("الف", "ب")]
        self.event = Event.objects.create(title="گردش", location=self.loc, creator=self.me,
                                          date=timezone.localdate()+timedelta(days=2),
                                          time=time(14), budget=5000)
        self.plan = {"title": "گردش", "is_public": True, "party_size": 2,
                     "stops": [{"location": self.second.pk}, {"location": self.loc.pk}]}

    def send(self, url, data, status=201, method="post", fmt="json"):
        result = getattr(self.client, method)("/api/" + url, data, format=fmt)
        self.assertEqual(result.status_code, status, getattr(result, "data", None))
        return result.data

    def test_plans_estimate_reorder_and_visibility(self):
        data = self.send("plans/", self.plan)
        self.assertEqual((data["estimated_min"], data["estimated_max"]), (0, 400))
        self.assertEqual([row["name"] for row in data["stops"]], ["ب", "الف"])
        self.loc.price_range_max = None
        self.loc.save()
        url = f'plans/{data["id"]}/'
        self.send(url, {"stops": [{}, {}]}, 400, "patch")
        result = self.send(url, {"stops": self.plan["stops"][::-1]}, 200, "patch")
        self.assertIsNone(result["estimated_max"])
        self.assertEqual(result["stops"][0]["name"], "الف")
        self.client.force_authenticate(self.other)
        self.send(url, {"title": "x"}, 403, "patch")
        save = {"type": "plan", "target_id": data["id"]}
        self.send("saved/", save)
        self.send("saved/", save, 200)
        self.assertEqual(SavedItem.objects.count(), 1)
        self.client.force_authenticate(self.me)
        self.send(url, {"is_public": False}, 200, "patch")
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get("/api/" + url).status_code, 404)
        self.assertEqual(self.client.get("/api/plans/?q=گردش").data["count"], 0)
        self.assertEqual(self.client.get("/api/saved/").data["count"], 0)
        self.send("saved/", save, 404)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get("/api/" + url).status_code, 404)
        self.assertEqual(self.client.get("/api/plans/?mine=1").status_code, 401)

    def test_saved_constraints_and_delete(self):
        self.send("saved/", {"type": "location", "target_id": self.loc.pk})
        self.assertTrue(self.client.get(f"/api/search/locations/{self.loc.pk}/").data["is_saved"])
        for data in ({}, {"location": self.loc}, {"location": self.loc, "event": self.event}):
            with self.assertRaises(IntegrityError), transaction.atomic():
                SavedItem.objects.create(user=self.me, **data)
        self.assertEqual(self.client.delete(f"/api/saved/location/{self.loc.pk}/").status_code, 204)
        self.assertEqual(SavedItem.objects.count(), 0)

    def test_nested_unapproved_and_filters(self):
        plan = self.send("plans/", self.plan)
        self.send("saved/", {"type": "event", "target_id": self.event.pk})
        self.loc.moderation_status = "SUSPENDED"
        self.loc.save()
        for path in ("saved/", "events/events/", "plans/", "ratings/ratings/"):
            self.assertEqual(self.client.get("/api/" + path).data["count"], 0)
        self.assertEqual(self.client.get(f'/api/plans/{plan["id"]}/').status_code, 404)
        self.send("plans/", self.plan, 400)
        self.assertEqual(self.client.get("/api/search/locations/?budget=bad").status_code, 400)
        self.assertEqual(self.client.get("/api/events/events/?date=bad").status_code, 400)

    def test_events_ratings_ownership_and_average(self):
        e = f"events/events/{self.event.pk}/"
        self.send("ratings/ratings/", {"event": self.event.pk, "score": 4, "user": self.other.pk})
        self.send("ratings/ratings/", {"event": self.event.pk, "score": 3}, 400)
        rating = Rating.objects.get()
        self.assertEqual(rating.user, self.me)
        # Multiple historical rows must not carry extra weight.
        Rating.objects.create(event=self.event, user=self.me, score=2)
        Rating.objects.create(event=self.event, user=self.other, score=4)
        self.client.force_authenticate(self.other)
        for path in (e, f"ratings/ratings/{rating.pk}/"):
            self.send(path, {"title": "no", "score": 5}, 403, "patch")
            self.assertEqual(self.client.delete("/api/" + path).status_code, 403)
        self.assertEqual(self.client.get("/api/" + e).data["average_rating"], 3)
        with self.captureOnCommitCallbacks(execute=True):
            self.send(e + "join/", {}, 200)
            self.send(e + "join/", {}, 200)
        self.assertEqual(self.event.participants.count(), 1)
        self.assertEqual(Notification.objects.filter(user=self.me, delivered=True).count(), 1)

    def test_submission_approval_claim_and_suspension(self):
        self.send("businesses/", {"name": "آزمایشی", "description": "شرح", "status": "APPROVED"})
        business = Business.objects.get()
        self.assertEqual(business.status, "PENDING")
        review(business, self.staff, "APPROVED")
        data = self.send("business/locations/", {"name": "باغ", "city": "شیراز", "address": "باغ",
                         "category": self.cat.pk, "owner": self.other.pk, "moderation_status": "APPROVED",
                         "is_verified": True, "submit": True})
        location = Location.objects.get(pk=data["id"])
        self.assertEqual(location.owner, self.me)
        self.assertFalse(location.is_verified)
        path = f"/api/search/locations/{location.pk}/"
        self.assertEqual(APIClient().get(path).status_code, 404)
        review(location, self.staff, "APPROVED")
        self.assertEqual(APIClient().get(path).status_code, 200)
        self.send(f"business/locations/{location.pk}/", {"name": "نام تازه"}, 200, "patch")
        self.assertEqual(APIClient().get(path).status_code, 404)
        with self.assertRaises(ValidationError):
            review(location, self.staff, "REJECTED")
        review(location, self.staff, "REJECTED", "ارائه سند")
        self.send("business/claims/", {"location": self.loc.pk, "reason": "مدرک"})
        review(Claim.objects.get(), self.staff, "APPROVED")
        self.loc.refresh_from_db()
        self.assertEqual(self.loc.owner_id, self.me.pk)
        review(business, self.staff, "SUSPENDED", "بررسی")
        self.assertGreaterEqual(ReviewHistory.objects.count(), 7)
        self.loc.refresh_from_db()
        self.assertEqual(self.loc.moderation_status, "SUSPENDED")

    def test_travelogue_multipart_photos_and_report(self):
        data = {"title": "باغ", "body": "تجربه", "rating": 4, "location": self.loc.pk,
                "experience_date": str(timezone.localdate())}
        bad = SimpleUploadedFile("x.jpg", b"not an image", "image/jpeg")
        self.send("travelogues/", {**data, "photos": [bad]}, 400, fmt="multipart")
        self.send("travelogues/", {**data, "event": self.event.pk}, 400)
        self.send("travelogues/", {**data, "rating": 6}, 400)
        with tempfile.TemporaryDirectory() as folder, self.settings(MEDIA_ROOT=folder):
            item = self.send("travelogues/", {**data, "event": "", "photos": [photo(), photo()]}, fmt="multipart")
            self.assertEqual(len(item["photos"]), 2)
            url = f'travelogues/{item["id"]}/'
            image = APIClient().get(item["photos"][0])
            self.assertEqual(image.status_code, 200)
            self.assertTrue(b"".join(image.streaming_content).startswith(b"\xff\xd8"))
            # Django's test client closes a streaming response on iterator exhaustion.
            self.send(url, {"title": "جدید"}, 200, "patch")
            self.client.force_authenticate(self.other)
            self.send(url, {"title": "x"}, 403, "patch")
            self.send(url+"report/", {"reason": "بررسی"}, 204)
            self.assertEqual(TravelogueReport.objects.count(), 1)
            Travelogue.objects.update(hidden=True)
            self.assertEqual(APIClient().get(item["photos"][0]).status_code, 404)

    def test_notification_scope_and_idempotency(self):
        with self.captureOnCommitCallbacks(execute=True):
            for _ in range(2):
                notify(self.me, "event", "خبر", "/events", "test")
            self.assertFalse(Notification.objects.get().delivered)
        item = Notification.objects.get()
        self.assertEqual(self.client.get("/api/notifications/unread/").data["count"], 1)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get("/api/notifications/").data["count"], 0)
        self.send(f"notifications/{item.pk}/read/", {}, 404)
        self.send("notifications/read-all/", {}, 204)
        self.assertFalse(Notification.objects.get().is_read)
        self.client.force_authenticate(self.me)
        self.send("notifications/read-all/", {}, 204)
        self.assertTrue(Notification.objects.get().is_read)

    def test_admin_can_act_on_queue(self):
        self.staff.is_superuser = True
        self.staff.save()
        item = Business.objects.create(name="نمونه", user=self.me)
        client = APIClient()
        client.force_login(self.staff)
        url = f"/admin/businesses/business/{item.pk}/change/"
        self.assertEqual(client.get(url).status_code, 200)
        self.assertEqual(client.post(url, {"decision": "APPROVED", "explanation": ""}).status_code, 302)
        item.refresh_from_db()
        self.assertEqual(item.status, "APPROVED")
