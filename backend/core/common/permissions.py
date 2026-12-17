from rest_framework.permissions import BasePermission, SAFE_METHODS
from rest_framework import serializers


class AuthorOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        return request.method in SAFE_METHODS or request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        return (request.method in SAFE_METHODS or view.action in getattr(view, "member_actions", ())
                or request.user.pk == getattr(obj, view.author_field + "_id"))


def positive_id(value):
    return serializers.IntegerField(min_value=1, max_value=2**63 - 1).run_validation(value)
