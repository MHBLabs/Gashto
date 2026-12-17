from concurrent.futures import ThreadPoolExecutor
from datetime import time, timedelta
from io import StringIO
from threading import Barrier
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, close_old_connections, connection, connections, transaction
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from rest_framework.test import APIClient

from businesses.models import Business
from events.models import Event
from notifications.models import Notification
from search.models import Category, Location
from . import services
from .models import Reservation, ReservationSettings, ReservationTimeSlot, Status, TEHRAN


class Fixtures:
    def setUp(self):
        super().setUp()
        self.owner, self.other, self.a, self.b = [
            get_user_model().objects.create_user(username=username)
            for username in ("booking_owner", "other_owner", "customer_a", "customer_b")
        ]
        for manager in [self.owner, self.other]:
            Business.objects.create(user=manager, name=f"Business {manager.pk}", status="APPROVED")
        self.place = Location.objects.create(
            name="نمونه", category=Category.objects.create(name="تفریح"), owner=self.owner,
            address="نشانی آزمایشی", city="تهران", moderation_status="APPROVED")
        self.policy = ReservationSettings.objects.create(
            location=self.place, enabled=True, capacity=4, max_guests=4, cancel_hours=2)
        self.day = timezone.localdate(timezone=TEHRAN) + timedelta(days=3)
        self.slot = services.create_slot(self.owner, location=self.place.pk,
                                         date=self.day, start_time=time(10), capacity=3)
        self.path = "/api/reservations/"
        self.client = APIClient()
        self.client.force_authenticate(self.a)

    def book(self, user=None, key="once", guests=2):
        return services.reserve(user or self.a, key=key, guests=guests,
                                location=self.place.pk, slot=self.slot.pk)[0]

    def occupied(self):
        self.slot.refresh_from_db()
        return self.slot.occupied

    def change(self, booking, status, reason=""):
        return self.client.post(f"{self.path}{booking.pk}/transition/",
                                {"status": status, "reason": reason}, format="json")


class ReservationTests(Fixtures, TestCase):
    def test_api_from_policy_to_booking_and_terminal_states(self):
        self.client.force_authenticate(self.owner)
        settings_url = f"/api/reservation-settings/{self.place.pk}/"
        policy = self.client.get(settings_url).data
        policy.update(slot_minutes=45, rules="به‌موقع حاضر شوید.", closed_weekdays=[],
                      closed_dates=[], auto_confirm=False, enabled=True)
        response = self.client.put(settings_url, policy, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        response = self.client.post("/api/slots/", {
            "location": self.place.pk, "event": None, "date": self.day.isoformat(),
            "start_time": "12:00", "capacity": 4,
        }, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["end_time"], "12:45:00")
        slot = response.data["id"]
        for customer, status in [(self.a, "COMPLETED"), (self.b, "NO_SHOW")]:
            self.client.force_authenticate(customer)
            response = self.client.post(self.path, {
                "location": self.place.pk, "slot": slot, "guests": 2, "notes": "نمونه",
            }, format="json", HTTP_IDEMPOTENCY_KEY="reservation-checkout")
            self.assertEqual(response.status_code, 201, response.data)
            self.assertEqual(response.data["slot"]["rules"], policy["rules"])
            booking = Reservation.objects.get(pk=response.data["id"])
            self.client.force_authenticate(self.owner)
            self.assertEqual(self.change(booking, "CONFIRMED").status_code, 200)
            after = booking.slot.starts_at + timedelta(hours=1)
            with patch("reservations.services.timezone.now", return_value=after):
                self.assertEqual(self.change(booking, status).status_code, 200)
                self.assertEqual(self.change(booking, "CANCELLED", "نامعتبر").status_code, 409)
            self.assertEqual(booking.history.count(), 3)
        self.assertEqual(ReservationTimeSlot.objects.get(pk=slot).remaining, 0)

    def test_guest_capacity_and_retries(self):
        data = {"slot": self.slot.pk, "guests": 2, "location": self.place.pk}
        self.assertEqual(self.client.post(self.path, data).status_code, 400)
        for expected in [201, 200]:
            response = self.client.post(self.path, data, HTTP_IDEMPOTENCY_KEY="client-1")
            self.assertEqual(response.status_code, expected, response.data)
            self.assertEqual(response.data["slot"]["remaining"], 1)
        self.assertEqual(Reservation.objects.count(), 1)
        response = self.client.post(self.path, {**data, "guests": 1}, HTTP_IDEMPOTENCY_KEY="client-1")
        self.assertEqual(response.status_code, 409)
        self.client.force_authenticate(self.b)
        self.assertEqual(self.client.post(self.path, data, HTTP_IDEMPOTENCY_KEY="client-1").status_code, 409)
        self.assertEqual(self.occupied(), 2)
        self.book(self.b, "client-1", guests=1)
        self.assertEqual(self.occupied(), 3)

    def test_cancel_release_exactly_once_and_protect_history(self):
        booking = self.book()
        self.book(self.b, "another", guests=1)
        for _ in range(2):
            self.assertEqual(self.change(booking, "CANCELLED").status_code, 200)
            self.assertEqual(self.occupied(), 1)
        self.assertEqual(booking.history.count(), 2)
        self.assertEqual(self.client.delete(f"{self.path}{booking.pk}/").status_code, 405)
        self.assertEqual(self.client.patch(f"{self.path}{booking.pk}/", {"status": "CONFIRMED"}).status_code, 405)
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.change(booking, "CONFIRMED").status_code, 409)

    def test_authorized_transitions_and_customer_deadline(self):
        booking = self.book()
        self.assertEqual(self.change(booking, "CONFIRMED").status_code, 403)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.change(booking, "CONFIRMED").status_code, 404)
        self.assertEqual(self.client.get(self.path + "?manage=1").data["count"], 0)
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.get(self.path).data["count"], 0)
        self.assertEqual(self.client.get(self.path + f"?manage=1&date={self.day}&status=PENDING").data["count"], 1)
        self.assertEqual(self.change(booking, "CONFIRMED").status_code, 200)
        self.assertEqual(self.change(booking, "COMPLETED").status_code, 400)
        self.assertEqual(self.occupied(), 2)
        self.client.force_authenticate(self.a)
        Reservation.objects.filter(pk=booking.pk).update(cancel_until=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.change(booking, "CANCELLED").status_code, 409)
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.change(booking, "CANCELLED", "تعمیرات").status_code, 200)
        self.assertEqual(self.occupied(), 0)

    def test_owner_cannot_confirm_own_request_even_as_staff(self):
        booking = self.book(user=self.owner)
        self.owner.is_staff = True
        self.owner.save()
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.change(booking, "CONFIRMED").status_code, 403)

    def test_rejection_reason_and_party_limits(self):
        for guests in [0, -1, 5]:
            with self.assertRaises(services.ValidationError):
                self.book(guests=guests)
        booking = self.book()
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.change(booking, "REJECTED").status_code, 400)
        self.assertEqual(self.change(booking, "REJECTED", "تعطیل").status_code, 200)
        self.assertEqual(self.occupied(), 0)
        self.assertEqual(booking.history.last().actor, self.owner)

    def test_expiry_retry_and_automatic_confirmation(self):
        booking = self.book()
        Reservation.objects.filter(pk=booking.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.change(booking, "CONFIRMED").status_code, 409)
        for _ in range(2):
            call_command("expire_reservations", stdout=StringIO())
            self.assertEqual(self.occupied(), 0)
        booking.refresh_from_db()
        self.assertEqual(booking.status, Status.EXPIRED)
        self.assertEqual(booking.history.count(), 2)
        self.policy.auto_confirm = True
        self.policy.save()
        automatic = self.book(self.b, guests=3)
        self.assertEqual(automatic.status, Status.CONFIRMED)
        self.assertIsNone(automatic.expires_at)
        self.assertIsNone(automatic.history.get().actor)
        self.assertEqual(self.occupied(), 3)

    def test_staff_or_approved_manager_only_and_duplicate_alerts(self):
        with self.captureOnCommitCallbacks(execute=True):
            booking = self.book()
            self.book()
            self.assertFalse(Notification.objects.filter(delivered=True).exists())
        self.assertEqual(Notification.objects.filter(user=self.owner, delivered=True).count(), 1)
        self.assertEqual(Notification.objects.filter(user=self.a, delivered=True).count(), 1)
        Business.objects.filter(user=self.owner).update(status="SUSPENDED")
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.change(booking, "CONFIRMED").status_code, 404)
        self.other.is_staff = True
        self.other.save()
        self.client.force_authenticate(self.other)
        self.assertEqual(self.change(booking, "CONFIRMED").status_code, 200)

    def test_late_retry_and_expired_hold_reallocation(self):
        old = self.book(guests=3)
        Reservation.objects.filter(pk=old.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
        replacement = self.book(self.b, guests=3)
        self.assertEqual(self.occupied(), 3)
        self.assertNotEqual(replacement.pk, old.pk)
        old.refresh_from_db()
        self.assertEqual(old.status, Status.EXPIRED)
        self.assertEqual(self.book(guests=3).pk, old.pk)
        self.assertEqual(self.occupied(), 3)
        self.assertEqual(services.expire_pending(), 0)

    def test_rollback_restores_capacity_status_history_and_notifications(self):
        with self.assertRaises(RuntimeError), transaction.atomic():
            booking = self.book()
            self.assertEqual(self.occupied(), 2)
            self.assertTrue(booking.history.exists())
            raise RuntimeError("Simulated rollback")
        self.assertEqual(self.occupied(), 0)
        self.assertEqual(Reservation.objects.count(), 0)
        self.assertEqual(Notification.objects.count(), 0)

    def test_scoped_messages_and_retry(self):
        booking = self.book()
        url = f"{self.path}{booking.pk}/messages/"
        for expected in [201, 200]:
            response = self.client.post(url, {"content": "پرسش نمونه"}, HTTP_IDEMPOTENCY_KEY="msg-1")
            self.assertEqual(response.status_code, expected)
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.get(url).data["count"], 1)
        self.assertEqual(self.client.post(url, {"content": "پاسخ"}).status_code, 201)
        for stranger in [self.other, self.b]:
            self.client.force_authenticate(stranger)
            self.assertEqual(self.client.get(url).status_code, 404)
            self.assertEqual(self.client.post(url, {"content": "پیام"}).status_code, 404)
            self.assertEqual(self.client.get(f"{self.path}{booking.pk}/").status_code, 404)

    def test_settings_access_closures_and_new_settings(self):
        url = f"/api/reservation-settings/{self.place.pk}/"
        public = f"/api/slots/?location={self.place.pk}&date={self.day}"
        self.assertEqual(self.client.get(public).data["count"], 1)
        self.assertEqual(self.client.put(url, {"enabled": False}, format="json").status_code, 404)
        self.client.force_authenticate(self.owner)
        for data in [{"min_guests": 3, "max_guests": 2}, {"open_time": "23:00"},
                     {"capacity": 2}, {"closed_weekdays": [7]}, {"location": 999}]:
            self.assertEqual(self.client.put(url, data, format="json").status_code, 400)
        for changes in [{"closed_dates": [self.day.isoformat()]},
                        {"closed_dates": [], "closed_weekdays": [self.day.weekday()]},
                        {"closed_weekdays": [], "enabled": False}]:
            self.assertEqual(self.client.put(url, changes, format="json").status_code, 200)
            self.assertEqual(self.client.get(public).data["count"], 0)
            with self.assertRaises(services.ValidationError):
                self.book()
        self.assertEqual(self.client.get(public + "&manage=1").data["count"], 1)
        other_place = Location.objects.create(owner=self.owner, name="دوم", category=self.place.category)
        url = f"/api/reservation-settings/{other_place.pk}/"
        self.assertFalse(self.client.get(url).data["enabled"])
        self.assertFalse(ReservationSettings.objects.filter(location=other_place).exists())
        self.assertEqual(self.client.put(url, {"enabled": True}, format="json").status_code, 200)
        self.assertTrue(ReservationSettings.objects.get(location=other_place).enabled)

    def test_overlap_blocking_past_and_capacity_constraints(self):
        self.client.force_authenticate(self.owner)
        url = "/api/slots/"
        data = {"location": self.place.pk, "date": self.day.isoformat(), "start_time": "10:30"}
        self.assertEqual(self.client.post(url, data).status_code, 409)
        self.assertEqual(self.client.post(url, {**data, "start_time": "11:00"}).status_code, 201)
        for days in [-1, 45]:
            day = timezone.localdate(timezone=TEHRAN) + timedelta(days=days)
            self.assertEqual(self.client.post(url, {**data, "date": day.isoformat()}).status_code, 400)
        self.assertEqual(self.client.post(url, {**data, "date": "9999-12-31",
                                                "start_time": "23:59"}).status_code, 400)
        self.book()
        detail = f"{url}{self.slot.pk}/"
        self.assertEqual(self.client.patch(detail, {"capacity": 1}).status_code, 400)
        self.assertEqual(self.client.patch(detail, {"blocked": True}).status_code, 200)
        with self.assertRaises(services.ValidationError):
            self.book(self.b, guests=1)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.patch(detail, {"blocked": False}).status_code, 404)
        with self.assertRaises(IntegrityError), transaction.atomic():
            ReservationTimeSlot.objects.filter(pk=self.slot.pk).update(occupied=4)

    def test_event_target_is_exclusive_and_join_is_independent(self):
        event = Event.objects.create(title="گردش", location=self.place, creator=self.a,
                                     date=self.day, time=time(12), budget=0)
        event.participants.add(self.a)
        slot = services.create_slot(self.owner, location=self.place.pk, event=event.pk,
                                    date=self.day, start_time=event.time)
        self.assertEqual(slot.occupied, 0)
        event_slots = self.client.get(f"/api/slots/?event={event.pk}")
        self.assertEqual(event_slots.data["count"], 1)
        self.assertEqual(self.client.get(f"/api/slots/?location={self.place.pk}").data["count"], 1)
        data = {"slot": slot.pk, "guests": 1}
        for target in [{}, {"location": self.place.pk, "event": event.pk},
                       {"location": self.place.pk}, {"event": event.pk + 1}, {"status": "CONFIRMED"}]:
            response = self.client.post(self.path, {**data, **target}, HTTP_IDEMPOTENCY_KEY="ev")
            self.assertEqual(response.status_code, 400)
        self.client.force_authenticate(self.b)
        response = self.client.post(self.path, {**data, "event": event.pk}, HTTP_IDEMPOTENCY_KEY="ev")
        self.assertEqual(response.status_code, 201)
        self.assertFalse(event.participants.filter(pk=self.b.pk).exists())
        self.assertEqual(response.data["slot"]["event"], event.pk)

    def test_suspension_hides_listing_and_disables_manager(self):
        booking = self.book()
        self.place.moderation_status = "SUSPENDED"
        self.place.save()
        self.assertEqual(self.client.get(f"/api/slots/?location={self.place.pk}").status_code, 404)
        details = self.client.get(f"{self.path}{booking.pk}/").data
        self.assertIsNone(details["slot"]["location"])
        self.assertNotEqual(details["slot"]["location_name"], self.place.name)
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.change(booking, "CONFIRMED").status_code, 404)


class ReservationConcurrencyTests(Fixtures, TransactionTestCase):
    def race(self, operation):
        barrier = Barrier(2)

        def worker(n):
            close_old_connections()
            try:
                connection.ensure_connection()
                cid = id(connection.connection)
                barrier.wait(timeout=10)
                try:
                    result = operation(n)
                except services.Conflict:
                    result = "full"
                return cid, result
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(worker, [0, 1]))
        self.assertNotEqual(outcomes[0][0], outcomes[1][0])
        return [result for _, result in outcomes]

    def test_independent_customers_compete_for_last_capacity(self):
        outcomes = self.race(lambda n: self.book([self.a, self.b][n], guests=3).status)
        self.assertCountEqual(outcomes, ["full", Status.PENDING])
        self.assertEqual(Reservation.objects.count(), 1)
        self.assertEqual(self.occupied(), 3)

    def test_concurrent_retry_and_concurrent_cancellation(self):
        bookings = self.race(lambda n: self.book().pk)
        self.assertEqual(bookings[0], bookings[1])
        self.assertEqual(self.occupied(), 2)
        self.book(self.b, key="unrelated", guests=1)
        self.race(lambda n: services.transition(self.a, bookings[0], Status.CANCELLED))
        self.assertEqual(self.occupied(), 1)
        self.assertEqual(Reservation.objects.get(pk=bookings[0]).history.count(), 2)

    def test_concurrent_expiry_worker_and_rebooking(self):
        expired = self.book(guests=3)
        Reservation.objects.filter(pk=expired.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
        self.race(lambda n: services.expire_slot(self.slot.pk) if n == 0 else
                  self.book(self.b, guests=3).pk)
        self.assertEqual(self.occupied(), 3)
        self.assertEqual(Reservation.objects.get(pk=expired.pk).status, Status.EXPIRED)
        self.assertEqual(expired.history.filter(status=Status.EXPIRED).count(), 1)
        self.assertEqual(Reservation.objects.get(user=self.b).status, Status.PENDING)
