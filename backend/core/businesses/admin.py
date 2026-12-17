from django import forms
from django.contrib import admin, messages
from django.db import transaction
from rest_framework.exceptions import APIException
from search.models import Location
from .models import Business, Claim, ReviewHistory
from .services import review, record


class ReviewForm(forms.ModelForm):
    decision = forms.ChoiceField(choices=[("", "بدون تغییر"), *Location.Status.choices], required=False)
    explanation = forms.CharField(widget=forms.Textarea, required=False, max_length=1500)

    def clean(self):
        data = super().clean()
        if data.get("decision") in {"DRAFT", "SUSPENDED", "REJECTED"} and not data.get("explanation"):
            self.add_error("explanation", "علت لازم است.")
        return data


class ReadOnly(admin.ModelAdmin):
    def get_readonly_fields(self, request, obj=None):
        return [field.name for field in self.model._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class Queue(ReadOnly):
    form = ReviewForm
    list_filter = ("status",)
    ordering = ("-pk",)

    def save_model(self, request, obj, form, change):
        if status := form.cleaned_data["decision"]:
            try:
                review(obj, request.user, status, form.cleaned_data["explanation"])
            except APIException as exc:
                self.message_user(request, str(exc.detail), messages.ERROR)


@admin.register(Claim)
class ClaimAdmin(Queue):
    list_display = ("location", "business", "status")


@admin.register(Business)
class BusinessAdmin(Queue):
    list_display = ("name", "user", "status")


@admin.register(Location)
class LocationAdmin(Queue):
    list_display = ("name", "city", "owner", "moderation_status")
    list_filter = ("moderation_status", "city")
    search_fields = ("name", "address")
    actions = ("release",)

    @admin.action(description="آزادسازی مالکیت برای بررسی ادعای جدید")
    @transaction.atomic
    def release(self, request, queryset):
        if not request.user.is_superuser:
            self.message_user(request, "فقط مدیر کل", messages.ERROR)
            return
        for location in queryset.select_for_update().exclude(owner=None):
            if location.reservation_slots.filter(reservations__status__in=["CONFIRMED", "PENDING"]).exists():
                self.message_user(request, "ابتدا رزروهای فعال را تعیین تکلیف کنید.", messages.ERROR)
                continue
            record(location, request.user, "مالکیت لغو شد")
            location.owner = None
            location.save(update_fields=["owner"])


@admin.register(ReviewHistory)
class HistoryAdmin(ReadOnly):
    list_display = ("subject", "object_id", "actor", "status", "changed_at")
    list_filter = ("status", "subject")

    def has_change_permission(self, request, obj=None):
        return False
