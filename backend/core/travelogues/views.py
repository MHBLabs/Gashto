from django.db import transaction
from django.utils import timezone
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotAuthenticated
from rest_framework.response import Response
from common.fields import SavedField, with_saved
from common.images import PhotosMixin
from common.permissions import AuthorOrReadOnly, positive_id
from events.models import Event
from search.models import Location
from .models import Travelogue, TravelogueReport, visible


class TravelogueSerializer(PhotosMixin, serializers.ModelSerializer):
    photo_kind = "travelogue"
    username = serializers.CharField(source="author.username", read_only=True)
    is_saved = SavedField("travelogue")
    rating = serializers.IntegerField(min_value=1, max_value=5)
    target_name = serializers.SerializerMethodField()
    location = serializers.PrimaryKeyRelatedField(queryset=Location.objects.filter(moderation_status="APPROVED"),
                                                  required=False, allow_null=True)
    event = serializers.PrimaryKeyRelatedField(queryset=Event.objects.filter(location__moderation_status="APPROVED"),
                                               required=False, allow_null=True)

    class Meta:
        model = Travelogue
        fields = ["id", "title", "body", "rating", "experience_date", "location", "event", "is_saved",
                  "username", "author", "target_name", "photos", "clear_photos"]
        read_only_fields = ["author"]

    def get_target_name(self, obj) -> str:
        return obj.location.name if obj.location_id else obj.event.title

    def validate_experience_date(self, value):
        if value > timezone.localdate():
            raise serializers.ValidationError("تاریخ تجربه در آینده است.")
        return value

    def validate(self, attrs):
        if attrs.get("location") and "event" not in attrs:
            attrs["event"] = None
        if attrs.get("event") and "location" not in attrs:
            attrs["location"] = None
        location = attrs.get("location", getattr(self.instance, "location_id", None))
        event = attrs.get("event", getattr(self.instance, "event_id", None))
        if bool(location) == bool(event):
            raise serializers.ValidationError("فقط یک مکان یا رویداد انتخاب کنید.")
        return attrs

    @transaction.atomic
    def save(self, **kwargs):
        files = self.validated_data.pop("photos", [])
        clear = self.validated_data.pop("clear_photos", False)
        item = super().save(**kwargs)
        self.save_photos(item, files, clear)
        return item


class ReportSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=1000)


class TravelogueViewSet(viewsets.ModelViewSet):
    permission_classes = [AuthorOrReadOnly]
    author_field = "author"
    member_actions = ("report",)
    queryset = Travelogue.objects.all()
    serializer_class = TravelogueSerializer

    def get_queryset(self):
        user = self.request.user
        qs = visible().select_related("location", "event", "author").prefetch_related("photos")
        if self.action == "list":
            params = self.request.query_params
            if params.get("mine") == "1":
                if not user.is_authenticated:
                    raise NotAuthenticated()
                qs = qs.filter(author=user)
            for key in ("location", "event"):
                if params.get(key):
                    qs = qs.filter(**{key: positive_id(params[key])})
        return with_saved(qs, user, "travelogue")

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

    @action(detail=True, methods=["post"], serializer_class=ReportSerializer)
    def report(self, request, pk=None):
        item = self.get_object()
        form = self.get_serializer(data=request.data)
        form.is_valid(raise_exception=True)
        TravelogueReport.objects.get_or_create(travelogue=item, reporter=request.user, defaults=form.validated_data)
        return Response(status=204)
