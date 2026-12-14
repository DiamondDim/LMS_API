from rest_framework import viewsets, generics
from rest_framework.permissions import IsAuthenticated
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter, OpenApiTypes, OpenApiResponse
from .models import Course, Lesson
from .serializers import CourseSerializer, LessonSerializer
from users.permissions import IsModerator, IsOwner
from .paginators import CourseLessonPagination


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
