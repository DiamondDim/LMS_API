from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from .models import Payment
from lms.models import Course, Lesson

User = get_user_model()


class BaseUserTest(TestCase):
    """Базовый класс для тестов пользователей"""

    def setUp(self):
        self.client_obj = APIClient()
        self.owner = User.objects.create_user(email='owner@example.com', password='testpass123')
        self.other = User.objects.create_user(email='other@example.com', password='testpass123')
        self.course = Course.objects.create(title='Курс', description='Опис', owner=self.owner)


class UserRegistrationTest(BaseUserTest):
    """Тесты регистрации пользователей"""

    def setUp(self):
        super().setUp()
        self.register_url = '/api/auth/register/'
        self.valid_data = {
            'email': 'newuser@example.com',
            'password': 'testpass123',
            'password2': 'testpass123',
            'phone': '+79991234567',
            'city': 'Москва',
        }

    def test_register_success(self):
        """Успешная регистрация нового пользователя — 201."""
        response = self.client_obj.post(self.register_url, self.valid_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(email='newuser@example.com').exists())

    def test_register_duplicate_email(self):
        """Регистрация с существующим email — 400."""
        User.objects.create_user(email='existing@example.com', password='testpass123')
        data = self.valid_data.copy()
        data['email'] = 'existing@example.com'
        response = self.client_obj.post(self.register_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_passwords_mismatch(self):
        """Несовпадение паролей при регистрации — 400."""
        data = self.valid_data.copy()
        data['password2'] = 'differentpass'
        response = self.client_obj.post(self.register_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class UserCRUDTest(BaseUserTest):
    """Тесты CRUD пользователей"""

    def setUp(self):
        super().setUp()
        self.client_obj.force_authenticate(user=self.owner)

    def test_list_users(self):
        """Список пользователей — 200."""
        response = self.client_obj.get('/api/auth/users/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_retrieve_user(self):
        """Получение пользователя по ID — 200."""
        response = self.client_obj.get(f'/api/auth/users/{self.other.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_update_own_profile(self):
        """Обновление своего профиля — 200."""
        response = self.client_obj.patch(
            f'/api/auth/users/{self.owner.id}/',
            {'city': 'Санкт-Петербург'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.city, 'Санкт-Петербург')

    def test_update_another_user_forbidden(self):
        """Попытка обновить чужой профиль — 403."""
        response = self.client_obj.patch(
            f'/api/auth/users/{self.other.id}/',
            {'city': 'Хак'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class UserProfileTest(BaseUserTest):
    """Тесты профиля пользователя (свой/чужой)"""

    def setUp(self):
        super().setUp()
        self.viewer = User.objects.create_user(email='viewer@example.com', password='testpass123')

    def test_view_own_profile_contains_payments(self):
        """Свой профиль содержит историю платежей."""
        self.client_obj.force_authenticate(user=self.owner)
        response = self.client_obj.get(f'/api/users/{self.owner.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('payments', response.data)

    def test_view_another_profile_no_payments(self):
        """Чужой профиль не содержит историю платежей."""
        self.client_obj.force_authenticate(user=self.viewer)
        response = self.client_obj.get(f'/api/users/{self.owner.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertNotIn('payments', response.data)
        self.assertEqual(response.data['email'], 'owner@example.com')

    def test_update_another_profile_forbidden(self):
        """Попытка обновить чужой профиль через /api/users/ — 403."""
        self.client_obj.force_authenticate(user=self.viewer)
        response = self.client_obj.patch(
            f'/api/users/{self.owner.id}/',
            {'city': 'Хак'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class PaymentAPITest(BaseUserTest):
    """Тесты платежей с фильтрацией и сортировкой"""

    def setUp(self):
        super().setUp()
        self.lesson = Lesson.objects.create(
            title='Урок', description='Опис',
            course=self.course, video_url='https://youtube.com/watch?v=test', owner=self.owner,
        )
        self.client_obj.force_authenticate(user=self.owner)

    def test_list_payments(self):
        """Список платежей — 200."""
        response = self.client_obj.get('/api/payments/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_filter_by_course(self):
        """Фильтрация платежей по курсу."""
        Payment.objects.create(
            user=self.owner, course=self.course, amount='5000.00', payment_method='transfer'
        )
        response = self.client_obj.get(f'/api/payments/?course={self.course.id}')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(response.data), 1)

    def test_filter_by_lesson(self):
        """Фильтрация платежей по уроку."""
        Payment.objects.create(
            user=self.owner, lesson=self.lesson, amount='1500.50', payment_method='cash'
        )
        response = self.client_obj.get(f'/api/payments/?lesson={self.lesson.id}')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_filter_by_payment_method(self):
        """Фильтрация платежей по способу оплаты."""
        Payment.objects.create(
            user=self.owner, course=self.course, amount='5000.00', payment_method='transfer'
        )
        response = self.client_obj.get('/api/payments/?payment_method=transfer')
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class SubscriptionTest(BaseUserTest):
    """Тесты функционала подписки на курс"""

    def setUp(self):
        super().setUp()
        self.subscribe_url = f'/api/courses/{self.course.id}/subscribe/'

    def test_subscribe_to_course(self):
        """Создание подписки на курс — 200."""
        self.client_obj.force_authenticate(user=self.owner)
        response = self.client_obj.post(
            self.subscribe_url,
            {'course': self.course.id},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['message'], 'подписка добавлена')

    def test_unsubscribe_from_course(self):
        """Удаление подписки с курса — 200."""
        self.client_obj.force_authenticate(user=self.owner)
        # Сначала создаём подписку
        self.client_obj.post(
            self.subscribe_url,
            {'course': self.course.id},
            format='json'
        )
        # Затем удаляем
        response = self.client_obj.post(
            self.subscribe_url,
            {'course': self.course.id},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['message'], 'подписка удалена')

    def test_unauthenticated_cannot_subscribe(self):
        """Неавторизованный пользователь не может подписаться — 401."""
        response = self.client_obj.post(
            self.subscribe_url,
            {'course': self.course.id},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_subscribe_another_user_course(self):
        """Пользователь может подписаться на чужой курс."""
        self.client_obj.force_authenticate(user=self.other)
        response = self.client_obj.post(
            self.subscribe_url,
            {'course': self.course.id},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['message'], 'подписка добавлена')
