"""Import verified identity links and a private review queue, never inferred owners."""
import json
import sqlite3
import uuid
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import BadZipFile

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection, transaction

from events.models import Event
from search.matching import Candidates, Decision, classify, normalize, normalized
from search.models import Category, Location, LocationSource, Subcategory
from search.sources import source_records

TEST_REASON = "نمونهٔ آزمایشی شناسایی‌شده هنگام یکپارچه‌سازی"
TARGET = "Gashto-DRF"


def target_data(location):
    return {
        "name": location.name, "address": location.address, "city": location.city,
        "phone": location.phone, "category": location.category.name,
        "subcategory": location.subcategory.name if location.subcategory else None,
        "latitude": location.latitude, "longitude": location.longitude,
        "price_range_min": location.price_range_min, "price_range_max": location.price_range_max,
        "open_time": str(location.open_time or ""), "close_time": str(location.close_time or ""),
        "moderation_status": location.moderation_status,
    }


def plan_import(records, totals, batch):
    known = {(r.source, r.source_id): r for r in LocationSource.objects.all()}
    output, metrics = [], Counter()
    details = defaultdict(Counter)
    matches = Candidates()
    seen = set()
    target_keys = set()

    def register(row):
        pair = row.source, row.source_id
        if pair in seen:
            raise CommandError(f"Duplicate record identifier in {row.source}.")
        seen.add(pair)
        totals[row.source] += 1
        if old := known.get(pair):
            if row.source != TARGET and old.data["original"] != row.data["original"]:
                raise CommandError(f"Source values changed in {row.source}. Review before reimport.")
            row = old
            metrics["unchanged"] += 1
        else:
            output.append(row)
        details[row.source][row.decision] += 1
        metrics[row.decision] += 1
        return row

    # Build anchors before processing candidates. Source and canonical IDs remain distinct.
    targets = Location.objects.select_related("category", "subcategory").order_by("id")
    for item in targets:
        data = target_data(item)
        key = normalized(data)
        target_keys.add(key["name"])
        row = LocationSource(
            source=TARGET, source_id=str(item.pk), source_location=item, canonical=item, batch=batch,
            data={"name": data["name"], "original": data, "normalized": key, "currency": "IRT"},
            decision=Decision.EXISTING, reason="retained target",
        )
        other, reason = matches.find(key)
        if (classify(TARGET, data, key)[0] == Decision.SYNTHETIC and
                "تست" in normalize(data["category"]) and "تست" in key["name"] and
                not item.owner_id and not item.is_verified and not item.reason and
                item.moderation_status == "APPROVED" and
                not Event.objects.filter(location=item).exists()):
            row.decision, row.reason = Decision.SYNTHETIC, "legacy test entry"
        elif other:
            original = other.data["original"]
            same = all(data[k] == original[k] for k in (
                "latitude", "longitude", "price_range_min", "price_range_max", "open_time", "close_time"))
            if (same and item.owner_id == other.source_location.owner_id and
                    item.moderation_status == other.source_location.moderation_status):
                row.canonical_id = other.canonical_id
                row.decision, row.reason = Decision.MATCH, "same target except category"
            else:
                row.decision, row.reason = Decision.REVIEW, "contradictory target fields"
        elif reason != "unverified export":
            row.decision, row.reason = Decision.REVIEW, reason
        row = register(row)
        if row.decision not in (Decision.SYNTHETIC, Decision.MATCH):
            # Use the current owner and visibility, not a stale data snapshot.
            row.source_location = item
            matches.add(row, key)

    mvp = {}
    for source, source_id, data in records:
        key = normalized(data)
        outcome, reason = classify(source, data, key)
        if source == "Gashto_2" and key["name"] in target_keys:
            metrics["gashto2_shared_name"] += 1
        if not key["phone"]:
            metrics["phone_missing_or_unusable"] += 1
        if not key["coords"]:
            metrics["coordinates_missing_or_invalid"] += 1
        if key["coords"] is False:
            metrics["invalid_coordinates"] += 1
        if data.get("moderation_status") == "PENDING":
            metrics["source_pending"] += 1
        row = LocationSource(
            source=source, source_id=source_id, batch=batch,
            data={"name": data.get("name"), "original": data, "normalized": key,
                  "currency": "unverified" if "price_range_min" in data else None},
        )
        if (source == "Gashto_MVP_V1" and (prior := mvp.get(source_id)) and
                prior.data["original"] == data):
            row.duplicate_of = prior
            row.canonical_id = prior.canonical_id
            row.decision, row.reason = Decision.DUPLICATE, "same MVP UUID and payload"
        elif outcome:
            row.decision, row.reason = outcome, reason
        else:
            other, row.reason = matches.find(key)
            if other and other.canonical_id:
                row.canonical_id = other.canonical_id
                row.decision = Decision.MATCH
            elif other:
                row.duplicate_of = other
                row.decision = Decision.DUPLICATE
            else:
                row.decision = Decision.REVIEW
        row = register(row)
        if source == "Gashto_MVP":
            mvp[source_id] = row
        if row.decision == Decision.REVIEW and not outcome:
            matches.add(row, key)

    metrics["read"] = len(seen)
    metrics["new_source_rows"] = len(output)
    metrics["new_public_locations"] = 0
    metrics["review_queue"] = sum(metrics[name] for name in (
        Decision.REVIEW, Decision.SYNTHETIC, Decision.INVALID))
    return output, metrics, details


def apply_batch(rows):
    leaders = [row for row in rows if not row.duplicate_of]
    LocationSource.objects.bulk_create(leaders, batch_size=100)
    for row in leaders:
        if row.source == TARGET and row.decision == Decision.SYNTHETIC:
            changed = Location.objects.filter(
                pk=row.source_location_id, moderation_status="APPROVED", owner=None,
                is_verified=False, reason="",
            ).update(moderation_status="PENDING", reason=TEST_REASON)
            if changed != 1:
                raise CommandError("Target test record changed concurrently.")
    aliases = [row for row in rows if row.duplicate_of]
    for row in aliases:
        row.duplicate_of_id = row.duplicate_of.pk
        if not row.duplicate_of_id:
            raise CommandError("Database did not return generated primary keys.")
    LocationSource.objects.bulk_create(aliases, batch_size=100)


def rollback(batch):
    rows = LocationSource.objects.select_for_update().filter(batch=batch)
    if not rows.exists():
        raise CommandError("Unknown or previously rolled-back batch.")
    if rows.filter(reviewed_at__isnull=False).exists() or rows.filter(
            duplicates__isnull=False).exclude(duplicates__batch=batch).exists():
        raise CommandError("Reviewed or referenced records exist. Reconcile manually.")
    for row in rows.filter(source=TARGET, decision=Decision.SYNTHETIC):
        restored = Location.objects.filter(
            pk=row.source_location_id, reason=TEST_REASON, moderation_status="PENDING",
            owner=None, is_verified=False,
        ).update(moderation_status="APPROVED", reason="")
        if restored != 1:
            raise CommandError("Quarantined location has changed. Reconcile manually.")
    return rows.delete()[0]


def check_references(before):
    if before != list(Event.objects.order_by("pk").values_list("pk", "location_id")):
        raise CommandError("Event references changed.")
    connection.check_constraints()
    if connection.vendor == "sqlite":
        with connection.cursor() as cursor:
            cursor.execute("PRAGMA integrity_check")
            if cursor.fetchall() != [("ok",)]:
                raise CommandError("SQLite integrity check failed.")


class Command(BaseCommand):
    help = "Reconcile local location sources. Dry run by default. Never auto-publish unverified exports."

    def add_arguments(self, parser):
        mode = parser.add_mutually_exclusive_group()
        mode.add_argument("--dry-run", action="store_true")
        mode.add_argument("--apply", action="store_true")
        mode.add_argument("--rollback", type=uuid.UUID, metavar="BATCH_UUID")

    def handle(self, *args, **options):
        totals = Counter()
        batch = uuid.uuid4()
        try:
            # Parse exports before entering a write transaction. Missing inputs abort the run.
            root = Path(settings.BASE_DIR).resolve().parent.parent.parent
            records = [] if options["rollback"] else list(source_records(root, totals))
            with transaction.atomic():
                before = list(Event.objects.order_by("pk").values_list("pk", "location_id"))
                if options["rollback"]:
                    count = rollback(options["rollback"])
                    check_references(before)
                    self.stdout.write(f"Rolled back {count} provenance rows. Event links unchanged.")
                    return
                rows, counts, details = plan_import(records, totals, batch)
                if options["apply"]:
                    apply_batch(rows)
                check_references(before)
                approved = Location.objects.filter(moderation_status="APPROVED")
                counts.update({
                    "events_preserved": len(before), "locations": Location.objects.count(),
                    "approved": approved.count(),
                    "discoverable": approved.exclude(
                        provenance__decision="MATCH",
                        provenance__canonical__moderation_status="APPROVED").count(),
                    "categories": Category.objects.count(), "subcategories": Subcategory.objects.count(),
                })
        except (DatabaseError, OSError, sqlite3.Error, BadZipFile, ValueError) as error:
            raise CommandError(f"Reconciliation aborted ({type(error).__name__}). No changes committed.") from None
        self.stdout.write(json.dumps({
            "mode": "apply" if options["apply"] else "dry-run",
            "batch": str(batch) if options["apply"] and rows else None,
            "sources": totals, "decisions": details, "summary": counts,
        }, ensure_ascii=True, indent=2))
