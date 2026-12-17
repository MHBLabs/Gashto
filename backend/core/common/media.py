from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.db.models import Q
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema
from accounts.models import Profile
from search.models import LocationPhoto
from travelogues.models import TraveloguePhoto, visible


@extend_schema(exclude=True)
class MediaView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, kind, pk):
        if kind == "avatar" and request.user.is_authenticated:
            image = get_object_or_404(Profile, pk=pk, user=request.user).avatar
        elif kind == "location":
            qs = LocationPhoto.objects.all()
            if not request.user.is_staff:
                allowed = Q(location__moderation_status="APPROVED")
                if request.user.is_authenticated:
                    allowed |= Q(location__owner=request.user)
                qs = qs.filter(allowed)
            image = get_object_or_404(qs, pk=pk).image
        elif kind == "travelogue":
            image = get_object_or_404(TraveloguePhoto, pk=pk, travelogue__in=visible()).image
        else:
            raise Http404
        if not image:
            raise Http404
        try:
            return FileResponse(image.open("rb"), content_type="image/jpeg", filename="photo.jpg")
        except OSError:
            raise Http404 from None
