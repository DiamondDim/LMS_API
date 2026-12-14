from rest_framework import viewsets, generics
from rest_framework.permissions import IsAuthenticated
from .models import Course, Lesson
from .serializers import CourseSerializer, LessonSerializer
from users.permissions import IsModerator, IsOwner
from .paginators import CourseLessonPagination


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
