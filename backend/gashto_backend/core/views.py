from .models import Category, SubCategory
from .serializers import CategorySerializer, SubCategorySerializer
from rest_framework import viewsets
from .models import Location, Event
from .serializers import LocationSerializer, EventSerializer

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.contrib.auth.models import User
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.permissions import AllowAny, IsAuthenticated
from core.serializers import LocationSerializer
from core.permissions import IsAdminUser


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        email = request.data.get('email')
        if not username or not password or not email:
            return Response({'error': 'لطفاً تمام فیلدها را پر کنید'}, status=status.HTTP_400_BAD_REQUEST)
        if User.objects.filter(username=username).exists():
            return Response({'error': 'نام کاربری قبلاً ثبت شده'}, status=status.HTTP_400_BAD_REQUEST)
        user = User.objects.create_user(
            username=username, password=password, email=email)
        refresh = RefreshToken.for_user(user)
        return Response({
            'refresh': str(refresh),
            'access': str(refresh.access_token),
        }, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        if not username or not password:
            return Response({'error': 'لطفاً نام کاربری و رمز عبور را وارد کنید'}, status=status.HTTP_400_BAD_REQUEST)
        user = User.objects.filter(username=username).first()
        if user and user.check_password(password):
            refresh = RefreshToken.for_user(user)
            return Response({
                'refresh': str(refresh),
                'access': str(refresh.access_token),
            }, status=status.HTTP_200_OK)
        return Response({'error': 'نام کاربری یا رمز عبور اشتباه است'}, status=status.HTTP_401_UNAUTHORIZED)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            refresh_token = request.data.get('refresh')
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response({'message': 'با موفقیت خارج شدید'}, status=status.HTTP_205_RESET_CONTENT)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class LocationViewSet(viewsets.ModelViewSet):
    queryset = Location.objects.filter(approved=True)
    serializer_class = LocationSerializer

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class EventViewSet(viewsets.ModelViewSet):
    queryset = Event.objects.all()
    serializer_class = EventSerializer

    def perform_create(self, serializer):
        serializer.save(creator=self.request.user)


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer


class SubCategoryViewSet(viewsets.ModelViewSet):
    queryset = SubCategory.objects.all()
    serializer_class = SubCategorySerializer


class LocationCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LocationSerializer(data=request.data)
        if serializer.is_valid():
            # مکان در انتظار تأیید
            serializer.save(owner=request.user, approved=False)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class AdminLocationApprovalView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        locations = Location.objects.filter(approved=False)
        serializer = LocationSerializer(locations, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def post(self, request, pk):
        try:
            location = Location.objects.get(pk=pk)
            action = request.data.get('action')  # 'approve' or 'reject'
            if action == 'approve':
                location.approved = True
                location.save()
                return Response({'message': 'مکان تأیید شد'}, status=status.HTTP_200_OK)
            elif action == 'reject':
                location.delete()
                return Response({'message': 'مکان رد شد'}, status=status.HTTP_204_NO_CONTENT)
            return Response({'error': 'عملیات نامعتبر'}, status=status.HTTP_400_BAD_REQUEST)
        except Location.DoesNotExist:
            return Response({'error': 'مکان یافت نشد'}, status=status.HTTP_404_NOT_FOUND)
