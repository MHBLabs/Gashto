from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import serializers, mixins, viewsets
from rest_framework.response import Response
from rest_framework.decorators import action
from common.permissions import positive_id
from events.models import Event
from search.models import Location
from plans.models import visible as visible_plans
from travelogues.models import visible as visible_travelogues
from .models import SavedItem, KINDS


def targets(user):
    return {"location": Location.objects.filter(moderation_status="APPROVED"),
            "event": Event.objects.filter(location__moderation_status="APPROVED"),
            "plan": visible_plans(user), "travelogue": visible_travelogues()}


class SaveSerializer(serializers.Serializer):
    type = serializers.ChoiceField(choices=KINDS)
    target_id = serializers.IntegerField(min_value=1, max_value=2**63 - 1)
    id = serializers.IntegerField(read_only=True)
    title = serializers.CharField(read_only=True)

    def to_representation(self, instance):
        kind = next(k for k in KINDS if getattr(instance, k + "_id") is not None)
        item = getattr(instance, kind)
        return {"id": instance.pk, "type": kind, "target_id": item.pk,
                "title": item.name if kind == "location" else item.title}


class SavedViewSet(mixins.ListModelMixin, viewsets.GenericViewSet):
    queryset = SavedItem.objects.all()
    serializer_class = SaveSerializer

    def get_queryset(self):
        params = self.request.query_params
        kind = params.get("type")
        if kind and kind not in KINDS:
            raise serializers.ValidationError("نوع ذخیره نامعتبر است.")
        condition = Q()
        for name, qs in targets(self.request.user).items():
            if not kind or kind == name:
                condition |= Q(**{name + "__in": qs.values("pk")})
        return self.queryset.filter(condition, user_id=self.request.user.pk).select_related(*KINDS)

    @transaction.atomic
    def create(self, request):
        form = self.get_serializer(data=request.data)
        form.is_valid(raise_exception=True)
        kind = form.validated_data["type"]
        item = get_object_or_404(targets(request.user)[kind], pk=form.validated_data["target_id"])
        row, created = SavedItem.objects.get_or_create(user=request.user, **{kind: item})
        return Response(self.get_serializer(row).data, status=201 if created else 200)

    @action(detail=False, methods=["delete"], url_path=r"(?P<kind>location|event|plan|travelogue)/(?P<target_id>[0-9]+)")
    def remove(self, request, kind, target_id):
        SavedItem.objects.filter(user=request.user, **{kind: positive_id(target_id)}).delete()
        return Response(status=204)
