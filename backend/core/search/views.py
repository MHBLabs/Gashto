from rest_framework import viewsets
from django.utils import timezone
from datetime import datetime
from .models import Category, Location
from .serializers import CategorySerializer, LocationSerializer
from rest_framework.permissions import AllowAny, IsAuthenticated

class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    def get_permissions(self):
        # Allow anyone to view locations (list and retrieve), but require auth for modifications
        if self.action in ['list', 'retrieve']:
            permission_classes = [AllowAny]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]

class LocationViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Location.objects.all()
    serializer_class = LocationSerializer

    def get_permissions(self):
        # Allow anyone to view locations (list and retrieve), but require auth for modifications
        if self.action in ['list', 'retrieve']:
            permission_classes = [AllowAny]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]

    def get_queryset(self):
        queryset = Location.objects.all()
        city = self.request.query_params.get('city')
        budget = self.request.query_params.get('budget')
        category_id = self.request.query_params.get('category')
        date = self.request.query_params.get('date')
        time = self.request.query_params.get('time')

        if city:
            queryset = queryset.filter(city__icontains=city)
        if budget:
            queryset = queryset.filter(price_range_max__lte=int(budget))
        if category_id:
            queryset = queryset.filter(category_id=category_id)
        if date and time:
            try:
                requested_time = datetime.strptime(time, '%H:%M').time()
                queryset = queryset.filter(open_time__lte=requested_time, close_time__gte=requested_time)
            except ValueError:
                pass
        return queryset