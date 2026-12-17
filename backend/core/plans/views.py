from django.db import transaction
from django.db.models import Prefetch
from rest_framework import serializers, viewsets
from rest_framework.exceptions import NotAuthenticated
from common.fields import SavedField, with_saved
from common.permissions import AuthorOrReadOnly
from search.models import Location
from .models import Plan, PlanLocation, visible


class StopSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="location.name", read_only=True)
    location = serializers.PrimaryKeyRelatedField(queryset=Location.objects.filter(moderation_status="APPROVED"))
    duration_minutes = serializers.IntegerField(min_value=1, max_value=1440, default=60)

    class Meta:
        model = PlanLocation
        fields = ["location", "name", "time", "duration_minutes"]

    def validate(self, attrs):
        if "location" not in attrs:
            raise serializers.ValidationError("برای هر توقف مکان لازم است.")
        return attrs


class PlanSerializer(serializers.ModelSerializer):
    stops = StopSerializer(many=True, min_length=2, max_length=30)
    username = serializers.CharField(source="owner.username", read_only=True)
    party_size = serializers.IntegerField(min_value=1, max_value=200, default=1)
    is_saved = SavedField("plan")
    estimated_min = serializers.SerializerMethodField()
    estimated_max = serializers.SerializerMethodField()

    class Meta:
        model = Plan
        fields = ["id", "owner", "username", "title", "description", "date", "time", "party_size",
                  "target_budget", "is_public", "stops", "is_saved", "estimated_min", "estimated_max"]
        read_only_fields = ["owner"]

    def estimate(self, obj, field):
        prices = [getattr(stop.location, field) for stop in obj.stops.all()]
        return None if None in prices else sum(prices) * obj.party_size

    def get_estimated_min(self, obj) -> int | None:
        return self.estimate(obj, "price_range_min")

    def get_estimated_max(self, obj) -> int | None:
        return self.estimate(obj, "price_range_max")

    @transaction.atomic
    def save(self, **kwargs):
        stops = self.validated_data.pop("stops", None)
        if self.instance:
            Plan.objects.select_for_update().get(pk=self.instance.pk)
        plan = super().save(**kwargs)
        if stops is not None:
            plan.stops.all().delete()
            PlanLocation.objects.bulk_create([PlanLocation(plan=plan, position=i, **stop)
                                             for i, stop in enumerate(stops)])
            plan._prefetched_objects_cache = {}
        return plan


class PlanViewSet(viewsets.ModelViewSet):
    permission_classes = [AuthorOrReadOnly]
    author_field = "owner"
    queryset = Plan.objects.all()
    serializer_class = PlanSerializer

    def get_queryset(self):
        user = self.request.user
        qs = visible(user).select_related("owner").prefetch_related(
            Prefetch("stops", queryset=PlanLocation.objects.select_related("location")))
        if self.action == "list":
            if self.request.query_params.get("mine") == "1":
                if not user.is_authenticated:
                    raise NotAuthenticated()
                qs = qs.filter(owner=user)
            else:
                qs = qs.filter(is_public=True)
            if q := self.request.query_params.get("q"):
                qs = qs.filter(title__icontains=q[:200])
        return with_saved(qs, user, "plan")

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)
