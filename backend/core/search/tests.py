import json
from datetime import time
from io import StringIO
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APITestCase

from events.models import Event
from .matching import compare, normalize, normalize_phone, normalized
from .models import Category, Location, LocationSource, Subcategory


class DiscoveryTests(APITestCase):
    def setUp(self):
        category = Category.objects.create(name="ورزش")
        self.sub = Subcategory.objects.create(category=category, name="شنا")
        self.location = Location.objects.create(
            name="استخر", city="تهران", address="خیابان یک", category=category, subcategory=self.sub,
            open_time=time(21), close_time=time(2), price_range_min=0, price_range_max=0,
        )
        self.other = Location.objects.create(
            name="مکان", category=category, city="تهران", address="خیابان دو",
        )

    def test_only_approved_locations_on_list_and_details(self):
        for status in ("DRAFT", "PENDING", "REJECTED", "SUSPENDED"):
            self.other.moderation_status = status
            self.other.save()
            response = self.client.get("/api/search/locations/")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["count"], 1)
            self.assertEqual(self.client.get(f"/api/search/locations/{self.other.pk}/").status_code, 404)
            self.assertNotIn("owner", response.json()["results"][0])
            self.assertNotIn("reason", response.json()["results"][0])

    def test_budget_subcategory_overnight_and_validation(self):
        for when in ("23:30", "01:40"):
            response = self.client.get("/api/search/locations/", {
                "budget": 0, "time": when, "subcategory": self.sub.pk, "q": "شنا",
            })
            self.assertEqual([item["id"] for item in response.json()["results"]], [self.location.pk])
        self.assertEqual(self.client.get("/api/search/locations/?time=12:01").json()["count"], 0)
        self.assertEqual(self.client.get("/api/search/locations/?budget=0").json()["count"], 1)
        for key in ("budget", "category", "time", "date"):
            self.assertEqual(self.client.get(f"/api/search/locations/?{key}=bad").status_code, 400)
        self.assertEqual(self.client.get(f"/api/search/categories/{self.sub.category_id}/").json()[
            "subcategories"][0]["id"], self.sub.pk)

    def test_database_guards(self):
        for fields in ({"latitude": 93}, {"longitude": -190}, {"moderation_status": "PUBLIC"},
                       {"price_range_min": 2, "price_range_max": 1}):
            with self.assertRaises(IntegrityError), transaction.atomic():
                Location.objects.filter(pk=self.other.pk).update(**fields)


class ImportTests(TestCase):
    def setUp(self):
        self.cat = Category.objects.create(name="کافه")
        self.fields = dict(name="کافه یک", address="میدان فرهنگ", city="تهران",
                           latitude=35.71, longitude=51.44)
        self.primary = Location.objects.create(category=self.cat, **self.fields)
        self.alias = Location.objects.create(category=self.cat, **self.fields)
        self.event = Event.objects.create(
            title="جشن", location=self.alias, creator=User.objects.create_user(username="organizer"),
            date=timezone.localdate(), time=time(21), budget=0,
        )
        self.records = [
            ("Map/source", "1", dict(self.fields, name="كافه‌ يك")),
            ("Map/source", "2", dict(self.fields, longitude=51.2, address="نشانی متفاوت")),
            ("Map/other", "1", dict(self.fields, longitude=51.2, address="نشانی متفاوت")),
            ("Map/other", "2", dict(self.fields, longitude=192)),
            ("Gashto_2", "3", dict(self.fields, name="کافه شماره ۱۲ تهران")),
        ]

    def run_import(self, *args):
        buf = StringIO()
        with patch("search.management.commands.import_locations.source_records", return_value=self.records):
            call_command("import_locations", *args, stdout=buf)
        if "--rollback" not in args:
            return json.loads(buf.getvalue())

    def test_dry_apply_repeat_and_reverse_preserve_event_references(self):
        preview = self.run_import("--dry-run")
        self.assertEqual(preview["summary"]["read"], 7)
        self.assertFalse(LocationSource.objects.exists())
        applied = self.run_import("--apply")
        self.assertEqual(applied["summary"]["new_source_rows"], 7)
        self.assertEqual(applied["summary"]["discoverable"], 1)
        self.assertEqual(applied["summary"]["INVALID"], 1)
        self.assertEqual(applied["summary"]["SYNTHETIC"], 1)
        self.assertEqual(applied["summary"]["DUPLICATE"], 1)
        link = LocationSource.objects.get(source="Map/source", source_id="1")
        self.assertEqual(link.canonical_id, self.primary.pk)
        self.assertEqual(self.run_import("--apply")["summary"]["new_source_rows"], 0)
        self.assertEqual(LocationSource.objects.count(), 7)
        self.event.refresh_from_db()
        self.assertEqual(self.event.location_id, self.alias.pk)
        self.run_import("--rollback", applied["batch"])
        self.assertEqual(LocationSource.objects.count(), 0)
        self.assertEqual(Location.objects.count(), 2)
        self.event.refresh_from_db()
        self.assertEqual(self.event.location_id, self.alias.pk)

    def test_unrelated_branch_and_unicode(self):
        self.assertEqual(normalize("كافه‌ يک ۱۲"), "کافه یک 12")
        self.assertEqual(normalize_phone("۰۲۱-۲۲۲۲ ۳۳۳۳"), "+982122223333")
        first = normalized(self.fields)
        second = normalized(dict(self.fields, address="نشانی متفاوت", longitude=51.2))
        self.assertEqual(compare(first, second), "conflict")
        self.assertNotEqual(compare(normalized({"name": "a"}), normalized({"name": "a"})), "match")

    def test_changed_source_aborts_without_overwriting(self):
        self.run_import("--apply")
        self.records[0][2]["city"] = "شهر دیگر"
        with self.assertRaises(CommandError):
            self.run_import("--apply")
        self.assertEqual(LocationSource.objects.count(), 7)
        self.assertEqual(LocationSource.objects.get(
            source="Map/source", source_id="1").data["original"]["city"], "تهران")

    def test_exact_test_marker_quarantine_reversible(self):
        fixture = Location.objects.create(
            name="تست ۱", category=Category.objects.create(name="تست ۱"), address="میدان", city="تهران",
        )
        batch = self.run_import("--apply")["batch"]
        fixture.refresh_from_db()
        self.assertEqual(fixture.moderation_status, "PENDING")
        self.run_import("--rollback", batch)
        fixture.refresh_from_db()
        self.assertEqual(fixture.moderation_status, "APPROVED")

    def test_staff_verification_maps_group_without_changing_approved_location(self):
        from django.contrib import admin
        from django.core.exceptions import PermissionDenied
        from django.test import RequestFactory
        from .admin import LocationSourceAdmin, ReviewForm

        result = self.run_import("--apply")
        candidate = LocationSource.objects.get(source="Map/source", source_id="2")
        branch = Location.objects.create(
            category=self.cat, **dict(self.fields, longitude=51.2, address="نشانی متفاوت"))
        form = ReviewForm({"canonical": branch.pk, "review_note": "بررسی حضوری"}, instance=candidate)
        self.assertTrue(form.is_valid(), form.errors)
        review = LocationSourceAdmin(LocationSource, admin.site)
        request = RequestFactory().post("/")
        request.user = self.event.creator
        with self.assertRaises(PermissionDenied):
            review.save_model(request, form.save(commit=False), form, True)
        request.user = User.objects.create_user(username="moderator", is_superuser=True, is_staff=True)
        review.save_model(request, form.save(commit=False), form, True)
        candidate.refresh_from_db()
        self.assertEqual(candidate.canonical_id, branch.pk)
        self.assertEqual(candidate.duplicates.get().canonical_id, branch.pk)
        self.assertFalse(review.has_change_permission(request, candidate))
        with self.assertRaises(CommandError):
            self.run_import("--rollback", result["batch"])
        branch.refresh_from_db()
        self.assertIsNone(branch.owner_id)

    def test_transaction_rolls_back_on_failed_integrity_check(self):
        with patch("search.management.commands.import_locations.check_references",
                   side_effect=CommandError("broken reference")):
            with self.assertRaises(CommandError):
                self.run_import("--apply")
        self.assertFalse(LocationSource.objects.exists())
