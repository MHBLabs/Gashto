from django.db.models import Exists, OuterRef
from rest_framework import serializers


def with_saved(qs, user, kind):
    from saved.models import SavedItem
    if not user.is_authenticated:
        return qs
    return qs.annotate(saved_flag=Exists(
        SavedItem.objects.filter(user=user, **{kind: OuterRef("pk")})
    ))


class SavedField(serializers.BooleanField):
    def __init__(self, kind, **kwargs):
        self.kind = kind
        super().__init__(source="*", read_only=True)

    def to_representation(self, obj):
        from saved.models import SavedItem
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return False
        if hasattr(obj, "saved_flag"):
            return obj.saved_flag
        return SavedItem.objects.filter(user=request.user, **{self.kind: obj}).exists()
