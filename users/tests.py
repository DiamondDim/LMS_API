from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from .models import Payment
from lms.models import Course, Lesson

User = get_user_model()


class UserRegistrationTest(TestCase):
    """Тесты регистрации пользователей"""

    def setUp(self):
        self.client = APIClient()
        self.register_url = '/api/auth/register/'
        self.valid_data = {
            'email': 'newuser@example.com',
            'password': 'testpass123',
            'password2': 'testpass123',
            'phone': '+79991234567',
            'city': 'Москва',
        }

    def test_register_success(self):
        """Успешная регистрация"""
        response = self.client.post(self.register_url, self.valid_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(email='newuser@example.com').exists())

    def test_register_duplicate_email(self):
        """Регистрация с существующим email — 400"""
        User.objects.create_user(email='existing@example.com', password='testpass123')
        data = self.valid_data.copy()
        data['email'] = 'existing@example.com'
        response = self.client.post(self.register_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_register_passwords_mismatch(self):
        """Несовпадение паролей — 400"""
        data = self.valid_data.copy()
        data['password2'] = 'differentpass'
        response = self.client.post(self.register_url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class UserCRUDTest(TestCase):
    """Тесты CRUD пользователей"""

    def setUp(self):
        self.client = APIClient()
        self.owner = User.objects.create_user(email='owner@example.com', password='testpass123')
        self.other = User.objects.create_user(email='other@example.com', password='testpass123')
        self.client.force_authenticate(user=self.owner)

    def test_list_users(self):
        """Список пользователей"""
        response = self.client.get('/api/auth/users/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_retrieve_user(self):
        """Получение пользователя по ID"""
        response = self.client.get(f'/api/auth/users/{self.other.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_update_own_profile(self):
        """Обновление своего профиля"""
        response = self.client.patch(
            f'/api/auth/users/{self.owner.id}/',
            {'city': 'Санкт-Петербург'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.city, 'Санкт-Петербург')

    def test_update_another_user_forbidden(self):
        """Попытка обновить чужой профиль — 403"""
        response = self.client.patch(
            f'/api/auth/users/{self.other.id}/',
            {'city': 'Хак'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class UserProfileTest(TestCase):
    """Тесты профиля пользователя (свой/чужой)"""

    def setUp(self):
        self.client = APIClient()
        self.owner = User.objects.create_user(email='owner@example.com', password='testpass123')
        self.viewer = User.objects.create_user(email='viewer@example.com', password='testpass123')

    def test_view_own_profile_contains_payments(self):
        """Свой профиль содержит историю платежей"""
        self.client.force_authenticate(user=self.owner)
        response = self.client.get(f'/api/users/{self.owner.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('payments', response.data)

    def test_view_another_profile_no_payments(self):
        """Чужой профиль не содержит историю платежей"""
        self.client.force_authenticate(user=self.viewer)
        response = self.client.get(f'/api/users/{self.owner.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertNotIn('payments', response.data)
        self.assertEqual(response.data['email'], 'owner@example.com')

    def test_update_another_profile_forbidden(self):
        """Попытка обновить чужой профиль через /api/users/ — 403"""
        self.client.force_authenticate(user=self.viewer)
        response = self.client.patch(
            f'/api/users/{self.owner.id}/',
            {'city': 'Хак'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


class PaymentAPITest(TestCase):
    """Тесты платежей с фильтрацией и сортировкой"""

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(email='payer@example.com', password='testpass123')
        self.course = Course.objects.create(title='Курс', description='Опис', owner=self.user)
        self.lesson = Lesson.objects.create(
            title='Урок', description='Опис',
            course=self.course, video_url='https://youtube.com/watch?v=test', owner=self.user,
        )
        self.client.force_authenticate(user=self.user)

    def test_list_payments(self):
        """Список платежей"""
        response = self.client.get('/api/payments/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_filter_by_course(self):
        """Фильтрация по курсу"""
        Payment.objects.create(
            user=self.user, course=self.course, amount='5000.00', payment_method='transfer'
        )
        response = self.client.get(f'/api/payments/?course={self.course.id}')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(response.data), 1)

    def test_filter_by_lesson(self):
        """Фильтрация по уроку"""
        Payment.objects.create(
            user=self.user, lesson=self.lesson, amount='1500.50', payment_method='cash'
        )
        response = self.client.get(f'/api/payments/?lesson={self.lesson.id}')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_filter_by_payment_method(self):
        """Фильтрация по способу оплаты"""
        Payment.objects.create(
            user=self.user, course=self.course, amount='5000.00', payment_method='transfer'
        )
        response = self.client.get('/api/payments/?payment_method=transfer')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
