from rest_framework import generics, viewsets, mixins
from rest_framework.permissions import IsAuthenticated, AllowAny
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import OrderingFilter
from .models import User, Payment, Subscription
from .serializers import UserSerializer, PaymentSerializer, UserRegistrationSerializer, UserPublicSerializer
from .permissions import IsOwnerOrModerator
from rest_framework.views import APIView
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from lms.models import Course


class UserRegistrationView(generics.CreateAPIView):
    """Регистрация пользователя (доступно без авторизации)"""
    queryset = User.objects.all()
    serializer_class = UserRegistrationSerializer
    permission_classes = [AllowAny]


class UserViewSet(mixins.ListModelMixin,
                  mixins.RetrieveModelMixin,
                  mixins.UpdateModelMixin,
                  mixins.DestroyModelMixin,
                  viewsets.GenericViewSet):
    """CRUD для пользователей (регистрация через отдельный эндпоинт /auth/register/)"""
    queryset = User.objects.all()
    serializer_class = UserSerializer

    def get_permissions(self):
        if self.action in ['update', 'partial_update', 'destroy']:
            self.permission_classes = [IsAuthenticated, IsOwnerOrModerator]
        else:  # list, retrieve
            self.permission_classes = [IsAuthenticated]
        return [permission() for permission in self.permission_classes]


class UserProfileRetrieveUpdateAPIView(generics.RetrieveUpdateAPIView):
    """Просмотр любого профиля, редактирование только своего"""
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrModerator]

    def get_serializer_class(self):
        obj = self.get_object()
        if obj == self.request.user:
            return UserSerializer
        return UserPublicSerializer


class PaymentListAPIView(generics.ListAPIView):
    """Список платежей с фильтрацией и сортировкой (Задание 4)"""
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer

    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['course', 'lesson', 'payment_method']
    ordering_fields = ['payment_date']
    ordering = ['-payment_date']


class SubscriptionView(APIView):
    """
    Эндпоинт для управления подпиской на курс.
    POST /api/courses/{id}/subscribe/
    Создаёт подписку, если её нет, или удаляет, если она есть.
    """

    def post(self, request, *args, **kwargs):
        """
        Обрабатывает запрос на подписку/отписку от курса.

        :param request: HTTP-запрос с course_id в теле
        :return: Response с сообщением о результате действия
        """
        user = request.user
        course_id = request.data.get('course')
        course_item = get_object_or_404(Course, id=course_id)

        subs_item = Subscription.objects.filter(user=user, course=course_item)

        if subs_item.exists():
            subs_item.delete()
            message = 'подписка удалена'
        else:
            Subscription.objects.create(user=user, course=course_item)
            message = 'подписка добавлена'

        return Response({"message": message})
