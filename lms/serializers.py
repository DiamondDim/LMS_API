from rest_framework import serializers
from .models import Course, Lesson
from .validators import YouTubeValidator
from drf_spectacular.utils import extend_schema_field


class LessonSerializer(serializers.ModelSerializer):
    """
    Сериализатор модели Lesson.
    Поле video_url проходит валидацию через YouTubeValidator.
    """
    video_url = serializers.URLField(validators=[YouTubeValidator()])

    class Meta:
        model = Lesson
        fields = ['id', 'title', 'description', 'preview', 'video_url', 'course']


class CourseSerializer(serializers.ModelSerializer):
    """
    Сериализатор модели Course.
    Содержит количество уроков, вложенный список уроков и признак подписки.
    """
    # Задание 1: количество уроков
    lessons_count = serializers.SerializerMethodField()
    # Задание 3: вложенный список уроков
    lessons = LessonSerializer(many=True, read_only=True)
    # Задание 3 (дополнительно): признак подписки текущего пользователя
    is_subscribed = serializers.SerializerMethodField()

    class Meta:
        model = Course
        fields = ['id', 'title', 'preview', 'description', 'lessons_count', 'lessons', 'is_subscribed']

    @extend_schema_field(serializers.IntegerField)
    def get_lessons_count(self, obj):
        """
        Возвращает количество уроков, связанных с курсом.

        :param obj: экземпляр модели Course
        :return: целое число уроков
        """
        return obj.lessons.count()

    @extend_schema_field(serializers.BooleanField)
    def get_is_subscribed(self, obj):
        """
        Возвращает признак подписки текущего пользователя на курс.

        :param obj: экземпляр модели Course
        :return: True если пользователь подписан, иначе False
        """
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.subscriptions.filter(user=request.user).exists()
        return False
