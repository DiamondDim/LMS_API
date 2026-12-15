from rest_framework import generics, viewsets, mixins
from rest_framework.permissions import IsAuthenticated, AllowAny
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter, OpenApiTypes, OpenApiResponse
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import OrderingFilter
from .models import User, Payment, Subscription
from .serializers import UserSerializer, PaymentSerializer, UserRegistrationSerializer, UserPublicSerializer
from .permissions import IsOwnerOrModerator
from rest_framework.views import APIView
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from lms.models import Course


@extend_schema_view(
    post=extend_schema(
        summary='Регистрация пользователя',
        description='Создание нового пользователя (email, пароль, телефон, город). Доступно без авторизации.',
        request=UserRegistrationSerializer,
        responses={201: UserSerializer, 400: OpenApiResponse(description='Ошибка валидации (дубликат email, несовпадение паролей)')},
    ),
)
class UserRegistrationView(generics.CreateAPIView):
    """
    Регистрация пользователя (доступно без авторизации)
    """
    queryset = User.objects.all()
    serializer_class = UserRegistrationSerializer
    permission_classes = [AllowAny]


@extend_schema_view(
    list=extend_schema(
        summary='Список пользователей',
        description='Возвращает список всех пользователей. Доступно только авторизованным.',
        responses={200: UserSerializer(many=True)},
    ),
    retrieve=extend_schema(
        summary='Получение пользователя по ID',
        description='Возвращает пользователя по ID. Доступно только авторизованным.',
        responses={200: UserSerializer},
    ),
    update=extend_schema(
        summary='Полное обновление пользователя',
        description='Полное обновление пользователя. Доступно только владельцу или модератору.',
        request=UserSerializer,
        responses={200: UserSerializer},
    ),
    partial_update=extend_schema(
        summary='Частичное обновление пользователя',
        description='Частичное обновление пользователя. Доступно только владельцу или модератору.',
        request=UserSerializer,
        responses={200: UserSerializer},
    ),
    destroy=extend_schema(
        summary='Удаление пользователя',
        description='Удаление пользователя. Доступно только владельцу или модератору.',
        responses={204: OpenApiResponse(description='Пользователь успешно удалён')},
    ),
)
class UserViewSet(mixins.ListModelMixin,
                  mixins.RetrieveModelMixin,
                  mixins.UpdateModelMixin,
                  mixins.DestroyModelMixin,
                  viewsets.GenericViewSet):
    """
    CRUD для пользователей (регистрация через отдельный эндпоинт /auth/register/)
    """
    queryset = User.objects.all()
    serializer_class = UserSerializer

    def get_permissions(self):
        if self.action in ['update', 'partial_update', 'destroy']:
            self.permission_classes = [IsAuthenticated, IsOwnerOrModerator]
        else:  # list, retrieve
            self.permission_classes = [IsAuthenticated]
        return [permission() for permission in self.permission_classes]


@extend_schema_view(
    get=extend_schema(
        summary='Просмотр профиля',
        description='Возвращает профиль пользователя. Доступен просмотр любого профиля, но редактирование только своего. Чужой профиль содержит только общую информацию без истории платежей.',
        responses={200: UserSerializer},
    ),
    patch=extend_schema(
        summary='Редактирование профиля',
        description='Редактирование профиля. Доступно только владельцу профиля или модератору. Чужой профиль редактировать нельзя.',
        request=UserSerializer,
        responses={200: UserSerializer, 403: OpenApiResponse(description='Нет прав на редактирование чужого профиля')},
    ),
)
class UserProfileRetrieveUpdateAPIView(generics.RetrieveUpdateAPIView):
    """
    Просмотр любого профиля, редактирование только своего
    """
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrModerator]

    def get_serializer_class(self):
        if getattr(self, 'swagger_fake_view', False):
            return UserSerializer
        obj = self.get_object()
        if obj == self.request.user:
            return UserSerializer
        return UserPublicSerializer


@extend_schema_view(
    get=extend_schema(
        summary='Список платежей',
        description='Возвращает список всех платежей с фильтрацией по курсу, уроку и способу оплаты, а также сортировкой по дате.',
        parameters=[
            OpenApiParameter(name='course', type=OpenApiTypes.INT, location=OpenApiParameter.QUERY, description='Фильтр по курсу'),
            OpenApiParameter(name='lesson', type=OpenApiTypes.INT, location=OpenApiParameter.QUERY, description='Фильтр по уроку'),
            OpenApiParameter(name='payment_method', type=OpenApiTypes.STR, location=OpenApiParameter.QUERY, description='Фильтр по способу оплаты (cash/transfer)'),
            OpenApiParameter(name='ordering', type=OpenApiTypes.STR, location=OpenApiParameter.QUERY, description='Сортировка (payment_date или -payment_date)'),
        ],
        responses={200: PaymentSerializer(many=True)},
    ),
)
class PaymentListAPIView(generics.ListAPIView):
    """
    Список платежей с фильтрацией и сортировкой (Задание 4)
    """
    queryset = Payment.objects.all()
    serializer_class = PaymentSerializer

    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['course', 'lesson', 'payment_method']
    ordering_fields = ['payment_date']
    ordering = ['-payment_date']


@extend_schema_view(
    post=extend_schema(
        summary='Управление подпиской на курс',
        description='Создаёт подписку на курс, если её нет, или удаляет, если она уже есть. Возвращает сообщение о результате.',
        request=OpenApiTypes.OBJECT,
        responses={200: OpenApiResponse(description='Сообщение о создании или удалении подписки')},
    ),
)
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
