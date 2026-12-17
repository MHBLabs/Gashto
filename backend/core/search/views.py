from django.db.models import F, Q
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import viewsets
from rest_framework.permissions import AllowAny

from common.fields import with_saved
from .models import Category, Location, Subcategory
from .serializers import CategorySerializer, DiscoveryFilters, LocationSerializer, SubcategorySerializer


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]
    queryset = Category.objects.prefetch_related("subcategories").order_by("pk")
    serializer_class = CategorySerializer


def filters(request):
    params = DiscoveryFilters(data={k: v for k, v in request.query_params.items() if v != ""})
    params.is_valid(raise_exception=True)
    return params.validated_data


class SubcategoryViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]
    queryset = Subcategory.objects.all()
    serializer_class = SubcategorySerializer

    def get_queryset(self):
        category = filters(self.request).get("category")
        return self.queryset.filter(category_id=category) if category else self.queryset.all()


@extend_schema_view(list=extend_schema(parameters=[DiscoveryFilters]))
class LocationViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [AllowAny]
    queryset = Location.objects.filter(moderation_status=Location.Status.APPROVED)
    serializer_class = LocationSerializer

    def get_queryset(self):
        qs = self.queryset.select_related("category", "subcategory").prefetch_related("photos")
        qs = with_saved(qs, self.request.user, "location").order_by("pk")
        if self.action != "list":
            return qs
        # Keep old URLs and event references intact while collapsing aliases in discovery.
        qs = qs.exclude(provenance__decision="MATCH", provenance__canonical__moderation_status="APPROVED")
        params = filters(self.request)
        if q := params.get("q"):
            qs = qs.filter(Q(name__icontains=q) | Q(address__icontains=q) |
                           Q(description__icontains=q) | Q(subcategory__name__icontains=q))
        if city := params.get("city"):
            qs = qs.filter(city__icontains=city)
        for key in ("category", "subcategory"):
            if key in params:
                qs = qs.filter(**{key: params[key]})
        if "budget" in params:
            qs = qs.filter(price_range_max__lte=params["budget"])
        if at := params.get("time"):
            normal = Q(open_time__lte=at, close_time__gte=at)
            overnight = Q(open_time__gt=F("close_time")) & (Q(open_time__lte=at) | Q(close_time__gte=at))
            qs = qs.filter(normal | overnight)
        return qs
