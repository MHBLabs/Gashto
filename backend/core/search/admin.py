from django import forms
from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.utils import timezone

from .models import Category, Location, LocationSource, Subcategory

admin.site.register(Category)
admin.site.register(Subcategory)


class ReviewForm(forms.ModelForm):
    canonical = forms.ModelChoiceField(
        queryset=Location.objects.filter(moderation_status="APPROVED").order_by("name"),
        label="مکان تأییدشدهٔ متناظر",
    )
    review_note = forms.CharField(max_length=250, label="مبنای تطبیق دستی")

    class Meta:
        model = LocationSource
        fields = ["canonical", "review_note"]


@admin.register(LocationSource)
class LocationSourceAdmin(admin.ModelAdmin):
    form = ReviewForm
    list_display = ("source", "source_id", "decision", "reason", "canonical_id", "reviewed_at")
    list_filter = ("decision", "source", "reviewed_at")
    search_fields = ("source_id", "data__name")
    readonly_fields = [field.name for field in LocationSource._meta.fields
                       if field.name not in ("canonical", "review_note")]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        allowed = request.user.is_superuser and super().has_change_permission(request, obj)
        return allowed and (obj is None or (
            obj.decision == LocationSource.Decision.REVIEW and obj.canonical_id is None and
            obj.source_location_id is None and obj.reviewed_at is None))

    @transaction.atomic
    def save_model(self, request, obj, form, change):
        original = LocationSource.objects.select_for_update().get(pk=obj.pk)
        if not self.has_change_permission(request, original):
            raise PermissionDenied
        obj.reviewed_by = request.user
        obj.reviewed_at = timezone.now()
        obj.decision = LocationSource.Decision.MATCH
        super().save_model(request, obj, form, change)
        obj.duplicates.update(canonical=obj.canonical, reviewed_at=obj.reviewed_at,
                              reviewed_by=request.user, review_note=obj.review_note)

    def has_delete_permission(self, request, obj=None):
        return False
