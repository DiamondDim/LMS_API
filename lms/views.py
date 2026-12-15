from rest_framework import viewsets, generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter, OpenApiTypes, OpenApiResponse
from .models import Course, Lesson, YookassaPayment
from .serializers import CourseSerializer, LessonSerializer
from users.permissions import IsModerator, IsOwner
from .paginators import CourseLessonPagination
from .services import YooKassaService
import requests


@extend_schema_view(
    list=extend_schema(
        summary='Список курсов',
        description='Возвращает пагинированный список всех курсов с признаком подписки текущего пользователя.',
        parameters=[
            OpenApiParameter(name='page', type=OpenApiTypes.INT, location=OpenApiParameter.QUERY, description='Номер страницы'),
            OpenApiParameter(name='page_size', type=OpenApiTypes.INT, location=OpenApiParameter.QUERY, description='Количество элементов на странице'),
        ],
        responses={200: CourseSerializer},
    ),
    retrieve=extend_schema(
        summary='Получение курса по ID',
        description='Возвращает детальную информацию о курсе, включая список уроков, их количество и признак подписки.',
        responses={200: CourseSerializer},
    ),
    create=extend_schema(
        summary='Создание курса',
        description='Создаёт новый курс. Поле owner автоматически привязывается к текущему авторизованному пользователю. Модератор не может создавать курсы.',
        request=CourseSerializer,
        responses={201: CourseSerializer},
    ),
    update=extend_schema(
        summary='Полное обновление курса',
        description='Полное обновление курса. Доступно владельцу курса или модератору.',
        request=CourseSerializer,
        responses={200: CourseSerializer},
    ),
    partial_update=extend_schema(
        summary='Частичное обновление курса',
        description='Частичное обновление курса. Доступно владельцу курса или модератору.',
        request=CourseSerializer,
        responses={200: CourseSerializer},
    ),
    destroy=extend_schema(
        summary='Удаление курса',
        description='Удаление курса. Доступно только владельцу курса. Модератор не может удалять курсы.',
        responses={204: OpenApiResponse(description='Курс успешно удалён')},
    ),
)
class CourseViewSet(viewsets.ModelViewSet):
    """
    ViewSet для управления курсами.
    Поддерживает CRUD с разделением прав по action.
    """
    queryset = Course.objects.all()
    serializer_class = CourseSerializer
    pagination_class = CourseLessonPagination

    def get_permissions(self):
        """
        Возвращает список классов прав доступа в зависимости от action.
        """
        if self.action == 'create':
            self.permission_classes = [IsAuthenticated, ~IsModerator]
        elif self.action == 'destroy':
            self.permission_classes = [IsAuthenticated, IsOwner]
        elif self.action in ['update', 'partial_update']:
            self.permission_classes = [IsAuthenticated, IsModerator | IsOwner]
        else:  # list, retrieve
            self.permission_classes = [IsAuthenticated]
        return [permission() for permission in self.permission_classes]

    def perform_create(self, serializer):
        """
        Привязывает создаваемый курс к текущему authenticated пользователю.
        """
        serializer.save(owner=self.request.user)


@extend_schema_view(
    get=extend_schema(
        summary='Список уроков',
        description='Возвращает пагинированный список всех уроков.',
        parameters=[
            OpenApiParameter(name='page', type=OpenApiTypes.INT, location=OpenApiParameter.QUERY, description='Номер страницы'),
            OpenApiParameter(name='page_size', type=OpenApiTypes.INT, location=OpenApiParameter.QUERY, description='Количество элементов на странице'),
        ],
        responses={200: LessonSerializer},
    ),
    post=extend_schema(
        summary='Создание урока',
        description='Создаёт новый урок. Ссылка на видео должна вести только на youtube.com. Поле owner автоматически привязывается к текущему авторизованному пользователю. Модератор не может создавать уроки.',
        request=LessonSerializer,
        responses={201: LessonSerializer, 400: OpenApiResponse(description='Ошибка валидации (например, ссылка не на youtube.com)')},
    ),
)
class LessonListCreateAPIView(generics.ListCreateAPIView):
    """
    Получение списка уроков и создание нового урока.
    """
    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer
    pagination_class = CourseLessonPagination

    def get_permissions(self):
        """
        Возвращает права в зависимости от HTTP-метода.
        """
        if self.request.method == 'POST':  # create
            self.permission_classes = [IsAuthenticated, ~IsModerator]
        else:  # list
            self.permission_classes = [IsAuthenticated]
        return [permission() for permission in self.permission_classes]

    def perform_create(self, serializer):
        """
        Привязывает создаваемый урок к текущему authenticated пользователю.
        """
        serializer.save(owner=self.request.user)


@extend_schema_view(
    get=extend_schema(
        summary='Получение урока по ID',
        description='Возвращает детальную информацию об уроке.',
        responses={200: LessonSerializer},
    ),
    put=extend_schema(
        summary='Полное обновление урока',
        description='Полное обновление урока. Доступно владельцу урока или модератору.',
        request=LessonSerializer,
        responses={200: LessonSerializer},
    ),
    patch=extend_schema(
        summary='Частичное обновление урока',
        description='Частичное обновление урока. Доступно владельцу урока или модератору.',
        request=LessonSerializer,
        responses={200: LessonSerializer},
    ),
    delete=extend_schema(
        summary='Удаление урока',
        description='Удаление урока. Доступно только владельцу урока. Модератор не может удалять уроки.',
        responses={204: OpenApiResponse(description='Урок успешно удалён')},
    ),
)
class LessonRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    """
    Получение, обновление и удаление конкретного урока.
    """
    queryset = Lesson.objects.all()
    serializer_class = LessonSerializer

    def get_permissions(self):
        """
        Возвращает права в зависимости от HTTP-метода.
        """
        if self.request.method in ['PUT', 'PATCH']:
            self.permission_classes = [IsAuthenticated, IsModerator | IsOwner]
        elif self.request.method == 'DELETE':
            self.permission_classes = [IsAuthenticated, IsOwner]
        else:  # GET
            self.permission_classes = [IsAuthenticated]
        return [permission() for permission in self.permission_classes]


class CoursePaymentView(APIView):
    """
    Эндпоинт для оплаты курса через ЮKaссa.
    POST /api/courses/{id}/pay-yookassa/
    Создаёт продукт, цену и сессию Checkout в ЮKaссa, сохраняет ссылку в модель YookassaPayment.
    """

    @extend_schema(
        request=OpenApiTypes.OBJECT,
        responses={201: OpenApiTypes.OBJECT},
    )
    def post(self, request, *args, **kwargs):
        """
        Обрабатывает запрос на оплату курса.

        :param request: HTTP-запрос с course_id в URL
        :return: Response с ссылкой на оплату или ошибкой
        """
        user = request.user
        course_id = kwargs.get('id') or kwargs.get('pk')
        course = get_object_or_404(Course, id=course_id)

        service = YooKassaService()

        # 1. Создаём продукт в ЮKassa
        product = service.create_product(
            name=course.title,
            description=course.description or ''
        )
        product_id = product['id']

        # 2. Создаём цену (сумма в формате '12345.67')
        amount_str = str(course.price) if hasattr(course, 'price') else '1000.00'
        price = service.create_price(
            amount=amount_str,
            product_id=product_id,
        )
        price_id = price['id']

        # 3. Создаём сессию Checkout
        success_url = request.build_absolute_uri(f'/api/courses/{course.id}/payment-success/')
        session = service.create_checkout_session(
            price_id=price_id,
            success_url=success_url,
            customer_email=user.email if user.is_authenticated else None,
        )
        session_id = session['id']
        payment_url = session.get('confirmation', {}).get('confirmation_url') or session.get('url')

        # 4. Сохраняем в нашу модель
        yookassa_payment = YookassaPayment.objects.create(
            user=user if user.is_authenticated else None,
            course=course,
            yookassa_payment_id=session_id,
            yookassa_payment_url=payment_url,
            yookassa_status=session.get('status', 'pending'),
            amount=amount_str,
        )

        return Response({
            'payment_url': payment_url,
            'payment_id': session_id,
            'status': session.get('status', 'pending'),
            'amount': amount_str,
        }, status=status.HTTP_201_CREATED)


class YookassaPaymentStatusView(APIView):
    """
    Эндпоинт для проверки статуса платежа ЮKaссa.
    GET /api/yookassa/payments/{payment_id}/status/
    """

    @extend_schema(
        responses={200: OpenApiTypes.OBJECT},
    )
    def get(self, request, *args, **kwargs):
        """
        Возвращает статус платежа по ID сессии ЮKaссa.

        :param request: HTTP-запрос с payment_id в URL
        :return: Response со статусом платежа
        """
        payment_id = kwargs.get('payment_id')
        service = YooKassaService()

        try:
            session = service.retrieve_session(session_id=payment_id)
        except requests.HTTPError as e:
            return Response(
                {'error': f'Ошибка при получении статуса платежа: {str(e)}'},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Обновляем статус в нашей модели, если платёж существует
        try:
            yookassa_payment = YookassaPayment.objects.get(
                yookassa_payment_id=payment_id
            )
            yookassa_payment.yookassa_status = session.get('status', yookassa_payment.yookassa_status)
            yookassa_payment.save(update_fields=['yookassa_status'])
        except YookassaPayment.DoesNotExist:
            pass

        return Response({
            'payment_id': payment_id,
            'status': session.get('status'),
            'paid': session.get('paid', False),
            'amount': session.get('amount', {}).get('value'),
            'currency': session.get('amount', {}).get('currency', 'RUB'),
            'confirmation_url': session.get('confirmation', {}).get('confirmation_url'),
        })
