from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework.test import APIClient
from rest_framework import status
from .models import Course, Lesson

User = get_user_model()


class BaseAPITest(TestCase):
    """Базовый класс с тестовыми пользователями и группой модераторов"""

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(email='user@example.com', password='testpass123')
        self.moderator = User.objects.create_user(email='mod@example.com', password='testpass123')
        self.other = User.objects.create_user(email='other@example.com', password='testpass123')

        moderator_group, _ = Group.objects.get_or_create(name='moderators')
        self.moderator.groups.add(moderator_group)

    def authenticate(self, user):
        self.client.force_authenticate(user=user)


class CourseAPITest(BaseAPITest):
    """Тесты для CourseViewSet"""

    def setUp(self):
        super().setUp()
        self.course_data = {
            'title': 'Тестовый курс',
            'description': 'Описание тестового курса',
        }

    def test_create_course_authenticated(self):
        """Создание курса авторизованным пользователем"""
        self.authenticate(self.user)
        response = self.client.post('/api/courses/', self.course_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        course = Course.objects.first()
        self.assertEqual(course.owner, self.user)

    def test_create_course_unauthenticated(self):
        """Создание курса без авторизации — 401"""
        response = self.client.post('/api/courses/', self.course_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_moderator_cannot_create_course(self):
        """Модератор не может создавать курсы — 403"""
        self.authenticate(self.moderator)
        response = self.client.post('/api/courses/', self.course_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_owner_can_update_own_course(self):
        """Владелец может обновить свой курс"""
        course = Course.objects.create(**self.course_data, owner=self.user)
        self.authenticate(self.user)
        response = self.client.patch(f'/api/courses/{course.id}/', {'title': 'Обновлённый'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_moderator_can_update_any_course(self):
        """Модератор может обновить любой курс"""
        course = Course.objects.create(**self.course_data, owner=self.user)
        self.authenticate(self.moderator)
        response = self.client.patch(f'/api/courses/{course.id}/', {'title': 'Обновлён'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_user_cannot_update_another_course(self):
        """Не владелец не может обновить чужой курс — 403"""
        course = Course.objects.create(**self.course_data, owner=self.other)
        self.authenticate(self.user)
        response = self.client.patch(f'/api/courses/{course.id}/', {'title': 'Хак'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_owner_can_delete_own_course(self):
        """Владелец может удалить свой курс"""
        course = Course.objects.create(**self.course_data, owner=self.user)
        self.authenticate(self.user)
        response = self.client.delete(f'/api/courses/{course.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_moderator_cannot_delete_course(self):
        """Модератор не может удалять курсы — 403"""
        course = Course.objects.create(**self.course_data, owner=self.user)
        self.authenticate(self.moderator)
        response = self.client.delete(f'/api/courses/{course.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_user_cannot_delete_another_course(self):
        """Не владелец не может удалить чужой курс — 403"""
        course = Course.objects.create(**self.course_data, owner=self.other)
        self.authenticate(self.user)
        response = self.client.delete(f'/api/courses/{course.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_list_courses(self):
        """Список курсов"""
        Course.objects.create(**self.course_data, owner=self.user)
        self.authenticate(self.user)
        response = self.client.get('/api/courses/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_retrieve_course(self):
        """Получение курса по ID"""
        course = Course.objects.create(**self.course_data, owner=self.user)
        self.authenticate(self.user)
        response = self.client.get(f'/api/courses/{course.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['title'], 'Тестовый курс')

    def test_course_serializer_returns_lessons_count(self):
        """Поле lessons_count через SerializerMethodField"""
        self.authenticate(self.user)
        course = Course.objects.create(**self.course_data, owner=self.user)
        for i in range(3):
            Lesson.objects.create(
                title=f'Урок {i + 1}',
                description=f'Описание {i + 1}',
                course=course,
                video_url=f'https://youtube.com/watch?v={i}',
                owner=self.user,
            )
        response = self.client.get(f'/api/courses/{course.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['lessons_count'], 3)

    def test_course_serializer_returns_nested_lessons(self):
        """Вложенный список уроков"""
        self.authenticate(self.user)
        course = Course.objects.create(**self.course_data, owner=self.user)
        Lesson.objects.create(
            title='Урок 1',
            description='Опис',
            course=course,
            video_url='https://youtube.com/watch?v=1',
            owner=self.user,
        )
        response = self.client.get(f'/api/courses/{course.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['lessons']), 1)
        self.assertEqual(response.data['lessons'][0]['title'], 'Урок 1')


class LessonAPITest(BaseAPITest):
    """Тесты для Lesson Generic Views"""

    def setUp(self):
        super().setUp()
        self.course = Course.objects.create(title='Курс', description='Опис', owner=self.user)
        self.lesson_data = {
            'title': 'Тестовый урок',
            'description': 'Описание урока',
            'video_url': 'https://youtube.com/watch?v=test',
            'course': self.course.id,
        }

    def test_create_lesson_authenticated(self):
        """Создание урока авторизованным пользователем"""
        self.authenticate(self.user)
        response = self.client.post('/api/lessons/', self.lesson_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        lesson = Lesson.objects.first()
        self.assertEqual(lesson.owner, self.user)

    def test_create_lesson_unauthenticated(self):
        """Создание урока без авторизации — 401"""
        response = self.client.post('/api/lessons/', self.lesson_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_moderator_cannot_create_lesson(self):
        """Модератор не может создавать уроки — 403"""
        self.authenticate(self.moderator)
        response = self.client.post('/api/lessons/', self.lesson_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_owner_can_update_own_lesson(self):
        """Владелец может обновить свой урок"""
        lesson = Lesson.objects.create(
            title='Урок', description='Опис',
            course=self.course, video_url='https://youtube.com/watch?v=test',
            owner=self.user,
        )
        self.authenticate(self.user)
        response = self.client.patch(f'/api/lessons/{lesson.id}/', {'title': 'Обновлён'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_moderator_can_update_any_lesson(self):
        """Модератор может обновить любой урок"""
        lesson = Lesson.objects.create(
            title='Урок', description='Опис',
            course=self.course, video_url='https://youtube.com/watch?v=test',
            owner=self.user,
        )
        self.authenticate(self.moderator)
        response = self.client.patch(f'/api/lessons/{lesson.id}/', {'title': 'Обновлён'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_user_cannot_update_another_lesson(self):
        """Не владелец не может обновить чужой урок — 403"""
        lesson = Lesson.objects.create(
            title='Урок', description='Опис',
            course=self.course, video_url='https://youtube.com/watch?v=test',
            owner=self.other,
        )
        self.authenticate(self.user)
        response = self.client.patch(f'/api/lessons/{lesson.id}/', {'title': 'Хак'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_owner_can_delete_own_lesson(self):
        """Владелец может удалить свой урок"""
        lesson = Lesson.objects.create(
            title='Урок', description='Опис',
            course=self.course, video_url='https://youtube.com/watch?v=test',
            owner=self.user,
        )
        self.authenticate(self.user)
        response = self.client.delete(f'/api/lessons/{lesson.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_moderator_cannot_delete_lesson(self):
        """Модератор не может удалять уроки — 403"""
        lesson = Lesson.objects.create(
            title='Урок', description='Опис',
            course=self.course, video_url='https://youtube.com/watch?v=test',
            owner=self.user,
        )
        self.authenticate(self.moderator)
        response = self.client.delete(f'/api/lessons/{lesson.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_user_cannot_delete_another_lesson(self):
        """Не владелец не может удалить чужой урок — 403"""
        lesson = Lesson.objects.create(
            title='Урок', description='Опис',
            course=self.course, video_url='https://youtube.com/watch?v=test',
            owner=self.other,
        )
        self.authenticate(self.user)
        response = self.client.delete(f'/api/lessons/{lesson.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_list_lessons(self):
        """Список уроков"""
        Lesson.objects.create(
            title='Урок', description='Опис',
            course=self.course, video_url='https://youtube.com/watch?v=test',
            owner=self.user,
        )
        self.authenticate(self.user)
        response = self.client.get('/api/lessons/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_retrieve_lesson(self):
        """Получение урока по ID"""
        lesson = Lesson.objects.create(
            title='Урок', description='Опис',
            course=self.course, video_url='https://youtube.com/watch?v=test',
            owner=self.user,
        )
        self.authenticate(self.user)
        response = self.client.get(f'/api/lessons/{lesson.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['title'], 'Урок')
