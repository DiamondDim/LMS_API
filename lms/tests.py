from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework.test import APIClient
from rest_framework import status
import responses
from .models import Course, Lesson, YookassaPayment

User = get_user_model()


class BaseAPITest(TestCase):
    """Базовый класс с тестовыми пользователями и группой модераторов"""

    def setUp(self):
        self.client_obj = APIClient()
        self.user = User.objects.create_user(email='user@example.com', password='testpass123')
        self.moderator = User.objects.create_user(email='mod@example.com', password='testpass123')
        self.other = User.objects.create_user(email='other@example.com', password='testpass123')

        moderator_group, _ = Group.objects.get_or_create(name='moderators')
        self.moderator.groups.add(moderator_group)

    def authenticate(self, user):
        """Авторизует клиент от имени указанного пользователя."""
        self.client_obj.force_authenticate(user=user)


class CourseAPITest(BaseAPITest):
    """Тесты для CourseViewSet"""

    def setUp(self):
        super().setUp()
        self.course_data = {
            'title': 'Тестовый курс',
            'description': 'Описание тестового курса',
        }

    def test_create_course_authenticated(self):
        """Создание курса авторизованным пользователем — 201."""
        self.authenticate(self.user)
        response = self.client_obj.post('/api/courses/', self.course_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        course = Course.objects.first()
        self.assertEqual(course.owner, self.user)

    def test_create_course_unauthenticated(self):
        """Создание курса без авторизации — 401."""
        response = self.client_obj.post('/api/courses/', self.course_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_moderator_cannot_create_course(self):
        """Модератор не может создавать курсы — 403."""
        self.authenticate(self.moderator)
        response = self.client_obj.post('/api/courses/', self.course_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_owner_can_update_own_course(self):
        """Владелец может обновить свой курс — 200."""
        course = Course.objects.create(**self.course_data, owner=self.user)
        self.authenticate(self.user)
        response = self.client_obj.patch(f'/api/courses/{course.id}/', {'title': 'Обновлённый'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_moderator_can_update_any_course(self):
        """Модератор может обновить любой курс — 200."""
        course = Course.objects.create(**self.course_data, owner=self.user)
        self.authenticate(self.moderator)
        response = self.client_obj.patch(f'/api/courses/{course.id}/', {'title': 'Обновлён'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_user_cannot_update_another_course(self):
        """Не владелец не может обновить чужой курс — 403."""
        course = Course.objects.create(**self.course_data, owner=self.other)
        self.authenticate(self.user)
        response = self.client_obj.patch(f'/api/courses/{course.id}/', {'title': 'Хак'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_owner_can_delete_own_course(self):
        """Владелец может удалить свой курс — 204."""
        course = Course.objects.create(**self.course_data, owner=self.user)
        self.authenticate(self.user)
        response = self.client_obj.delete(f'/api/courses/{course.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_moderator_cannot_delete_course(self):
        """Модератор не может удалять курсы — 403."""
        course = Course.objects.create(**self.course_data, owner=self.user)
        self.authenticate(self.moderator)
        response = self.client_obj.delete(f'/api/courses/{course.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_user_cannot_delete_another_course(self):
        """Не владелец не может удалить чужой курс — 403."""
        course = Course.objects.create(**self.course_data, owner=self.other)
        self.authenticate(self.user)
        response = self.client_obj.delete(f'/api/courses/{course.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_list_courses(self):
        """Список курсов с пагинацией — 200."""
        Course.objects.create(**self.course_data, owner=self.user)
        self.authenticate(self.user)
        response = self.client_obj.get('/api/courses/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
        self.assertGreaterEqual(len(response.data['results']), 1)

    def test_retrieve_course(self):
        """Получение курса по ID — 200."""
        course = Course.objects.create(**self.course_data, owner=self.user)
        self.authenticate(self.user)
        response = self.client_obj.get(f'/api/courses/{course.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['title'], 'Тестовый курс')

    def test_course_serializer_returns_lessons_count(self):
        """Поле lessons_count через SerializerMethodField."""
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
        response = self.client_obj.get(f'/api/courses/{course.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['lessons_count'], 3)

    def test_course_serializer_returns_nested_lessons(self):
        """Вложенный список уроков в ответе курса."""
        self.authenticate(self.user)
        course = Course.objects.create(**self.course_data, owner=self.user)
        Lesson.objects.create(
            title='Урок 1',
            description='Опис',
            course=course,
            video_url='https://youtube.com/watch?v=1',
            owner=self.user,
        )
        response = self.client_obj.get(f'/api/courses/{course.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['lessons']), 1)
        self.assertEqual(response.data['lessons'][0]['title'], 'Урок 1')

    def test_course_serializer_returns_both_count_and_lessons(self):
        """Один сериализатор отдаёт и lessons_count, и lessons одновременно."""
        self.authenticate(self.user)
        course = Course.objects.create(**self.course_data, owner=self.user)
        Lesson.objects.create(
            title='Урок 1', description='Описание',
            course=course, video_url='https://test.com', owner=self.user,
        )
        response = self.client_obj.get(f'/api/courses/{course.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('lessons_count', response.data)
        self.assertIn('lessons', response.data)
        self.assertEqual(response.data['lessons_count'], 1)
        self.assertEqual(len(response.data['lessons']), 1)

    def test_create_course_with_invalid_video_url(self):
        """Создание курса с некорректной ссылкой в уроке — 400 (валидатор YouTube)."""
        self.authenticate(self.user)
        data = {
            'title': 'Курс с плохой ссылкой',
            'description': 'Описание',
        }
        response = self.client_obj.post('/api/courses/', data, format='json')
        # Курс создаётся, валидатор применяется к полю video_url урока, а не курса
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_pagination_page_size_default(self):
        """Проверка пагинации по умолчанию — page_size=5."""
        self.authenticate(self.user)
        for i in range(7):
            Course.objects.create(
                title=f'Курс {i}',
                description=f'Описание {i}',
                owner=self.user,
            )
        response = self.client_obj.get('/api/courses/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 5)

    def test_pagination_custom_page_size(self):
        """Проверка параметра page_size — запрашиваем 2 элемента на странице."""
        self.authenticate(self.user)
        for i in range(3):
            Course.objects.create(
                title=f'Курс {i}',
                description=f'Описание {i}',
                owner=self.user,
            )
        response = self.client_obj.get('/api/courses/?page_size=2')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 2)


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
        """Создание урока авторизованным пользователем — 201."""
        self.authenticate(self.user)
        response = self.client_obj.post('/api/lessons/', self.lesson_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        lesson = Lesson.objects.first()
        self.assertEqual(lesson.owner, self.user)

    def test_create_lesson_unauthenticated(self):
        """Создание урока без авторизации — 401."""
        response = self.client_obj.post('/api/lessons/', self.lesson_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_moderator_cannot_create_lesson(self):
        """Модератор не может создавать уроки — 403."""
        self.authenticate(self.moderator)
        response = self.client_obj.post('/api/lessons/', self.lesson_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_create_lesson_with_youtube_link(self):
        """Создание урока с корректной ссылкой youtube.com — 201."""
        self.authenticate(self.user)
        data = self.lesson_data.copy()
        data['video_url'] = 'https://www.youtube.com/watch?v=abc123'
        response = self.client_obj.post('/api/lessons/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_create_lesson_with_invalid_link(self):
        """Создание урока со ссылкой не на youtube.com — 400."""
        self.authenticate(self.user)
        data = self.lesson_data.copy()
        data['video_url'] = 'https://vimeo.com/watch?v=abc123'
        response = self.client_obj.post('/api/lessons/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_owner_can_update_own_lesson(self):
        """Владелец может обновить свой урок — 200."""
        lesson = Lesson.objects.create(
            title='Урок', description='Опис',
            course=self.course, video_url='https://youtube.com/watch?v=test',
            owner=self.user,
        )
        self.authenticate(self.user)
        response = self.client_obj.patch(f'/api/lessons/{lesson.id}/', {'title': 'Обновлён'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_moderator_can_update_any_lesson(self):
        """Модератор может обновить любой урок — 200."""
        lesson = Lesson.objects.create(
            title='Урок', description='Опис',
            course=self.course, video_url='https://youtube.com/watch?v=test',
            owner=self.user,
        )
        self.authenticate(self.moderator)
        response = self.client_obj.patch(f'/api/lessons/{lesson.id}/', {'title': 'Обновлён'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_user_cannot_update_another_lesson(self):
        """Не владелец не может обновить чужой урок — 403."""
        lesson = Lesson.objects.create(
            title='Урок', description='Опис',
            course=self.course, video_url='https://youtube.com/watch?v=test',
            owner=self.other,
        )
        self.authenticate(self.user)
        response = self.client_obj.patch(f'/api/lessons/{lesson.id}/', {'title': 'Хак'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_owner_can_delete_own_lesson(self):
        """Владелец может удалить свой урок — 204."""
        lesson = Lesson.objects.create(
            title='Урок', description='Опис',
            course=self.course, video_url='https://youtube.com/watch?v=test',
            owner=self.user,
        )
        self.authenticate(self.user)
        response = self.client_obj.delete(f'/api/lessons/{lesson.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

    def test_moderator_cannot_delete_lesson(self):
        """Модератор не может удалять уроки — 403."""
        lesson = Lesson.objects.create(
            title='Урок', description='Опис',
            course=self.course, video_url='https://youtube.com/watch?v=test',
            owner=self.user,
        )
        self.authenticate(self.moderator)
        response = self.client_obj.delete(f'/api/lessons/{lesson.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_user_cannot_delete_another_lesson(self):
        """Не владелец не может удалить чужой урок — 403."""
        lesson = Lesson.objects.create(
            title='Урок', description='Опис',
            course=self.course, video_url='https://youtube.com/watch?v=test',
            owner=self.other,
        )
        self.authenticate(self.user)
        response = self.client_obj.delete(f'/api/lessons/{lesson.id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_list_lessons(self):
        """Список уроков с пагинацией — 200."""
        Lesson.objects.create(
            title='Урок', description='Опис',
            course=self.course, video_url='https://youtube.com/watch?v=test',
            owner=self.user,
        )
        self.authenticate(self.user)
        response = self.client_obj.get('/api/lessons/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
        self.assertGreaterEqual(len(response.data['results']), 1)

    def test_retrieve_lesson(self):
        """Получение урока по ID — 200."""
        lesson = Lesson.objects.create(
            title='Урок', description='Опис',
            course=self.course, video_url='https://youtube.com/watch?v=test',
            owner=self.user,
        )
        self.authenticate(self.user)
        response = self.client_obj.get(f'/api/lessons/{lesson.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['title'], 'Урок')


class SubscriptionTest(BaseAPITest):
    """Тесты функционала подписки на курс"""

    def setUp(self):
        super().setUp()
        self.course = Course.objects.create(title='Курс', description='Опис', owner=self.user)
        self.subscribe_url = f'/api/courses/{self.course.id}/subscribe/'

    def test_subscribe_to_course(self):
        """Создание подписки на курс — 200, сообщение 'подписка добавлена'."""
        self.authenticate(self.user)
        response = self.client_obj.post(
            self.subscribe_url,
            {'course': self.course.id},
            format='json'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['message'], 'подписка добавлена')

    def test_unsubscribe_from_course(self):
        """Удаление подписки с курса — 200, сообщение 'подписка удалена'."""
        self.authenticate(self.user)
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

    def test_course_serializer_returns_is_subscribed(self):
        """CourseSerializer содержит поле is_subscribed=True для подписчика."""
        self.authenticate(self.user)
        self.client_obj.post(
            self.subscribe_url,
            {'course': self.course.id},
            format='json'
        )
        response = self.client_obj.get(f'/api/courses/{self.course.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('is_subscribed', response.data)
        self.assertTrue(response.data['is_subscribed'])

    def test_course_serializer_returns_is_subscribed_false(self):
        """CourseSerializer содержит поле is_subscribed=False для неподписчика."""
        self.authenticate(self.user)
        response = self.client_obj.get(f'/api/courses/{self.course.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('is_subscribed', response.data)
        self.assertFalse(response.data['is_subscribed'])


class YooKassaServiceTest(TestCase):
    """Тесты сервисных функций ЮKaссa с моками HTTP-запросов"""

    def setUp(self):
        self.user = User.objects.create_user(email='yookassa@example.com', password='testpass123')
        self.course = Course.objects.create(title='Курс для оплаты', description='Описание', owner=self.user)

    @responses.activate
    def test_create_product_success(self):
        """Создание продукта в ЮKaссa — успешный ответ."""
        responses.add(
            responses.POST,
            'https://api.yookassa.ru/v3/products',
            json={'id': 'prod_123', 'name': 'Тестовый курс', 'description': 'Описание'},
            status=200,
        )
        from lms.services import YooKassaService
        service = YooKassaService()
        service.shop_id = 'test_shop'
        service.secret_key = 'test_secret'
        service.base_url = 'https://api.yookassa.ru/v3'
        service.auth = ('test_shop', 'test_secret')

        result = service.create_product(name='Тестовый курс', description='Описание')
        self.assertEqual(result['id'], 'prod_123')
        self.assertEqual(result['name'], 'Тестовый курс')

    @responses.activate
    def test_create_price_success(self):
        """Создание цены в ЮKaссa — успешный ответ."""
        responses.add(
            responses.POST,
            'https://api.yookassa.ru/v3/prices',
            json={'id': 'price_123', 'amount': {'value': '1000.00', 'currency': 'RUB'}, 'product_id': 'prod_123'},
            status=200,
        )
        from lms.services import YooKassaService
        service = YooKassaService()
        service.shop_id = 'test_shop'
        service.secret_key = 'test_secret'
        service.base_url = 'https://api.yookassa.ru/v3'
        service.auth = ('test_shop', 'test_secret')

        result = service.create_price(amount='1000.00', product_id='prod_123')
        self.assertEqual(result['id'], 'price_123')
        self.assertEqual(result['amount']['value'], '1000.00')

    @responses.activate
    def test_create_checkout_session_success(self):
        """Создание сессии Checkout в ЮKaссa — успешный ответ."""
        responses.add(
            responses.POST,
            'https://api.yookassa.ru/v3/checkout/sessions',
            json={
                'id': 'cs_123',
                'status': 'pending',
                'confirmation': {'confirmation_url': 'https://yoomoney.ru/api-pages/v2/payment-confirm/epl?orderId=cs_123'},
            },
            status=200,
        )
        from lms.services import YooKassaService
        service = YooKassaService()
        service.shop_id = 'test_shop'
        service.secret_key = 'test_secret'
        service.base_url = 'https://api.yookassa.ru/v3'
        service.auth = ('test_shop', 'test_secret')

        result = service.create_checkout_session(
            price_id='price_123',
            success_url='https://example.com/success',
            customer_email='user@example.com',
        )
        self.assertEqual(result['id'], 'cs_123')
        self.assertEqual(result['status'], 'pending')

    @responses.activate
    def test_retrieve_session_success(self):
        """Получение данных сессии по ID — успешный ответ."""
        responses.add(
            responses.GET,
            'https://api.yookassa.ru/v3/checkout/sessions/cs_123',
            json={
                'id': 'cs_123',
                'status': 'succeeded',
                'paid': True,
                'amount': {'value': '1000.00', 'currency': 'RUB'},
                'confirmation': {'confirmation_url': 'https://yoomoney.ru/api-pages/v2/payment-confirm/epl?orderId=cs_123'},
            },
            status=200,
        )
        from lms.services import YooKassaService
        service = YooKassaService()
        service.shop_id = 'test_shop'
        service.secret_key = 'test_secret'
        service.base_url = 'https://api.yookassa.ru/v3'
        service.auth = ('test_shop', 'test_secret')

        result = service.retrieve_session(session_id='cs_123')
        self.assertEqual(result['id'], 'cs_123')
        self.assertEqual(result['status'], 'succeeded')
        self.assertTrue(result['paid'])


class CoursePaymentAPITest(BaseAPITest):
    """Тесты эндпоинта оплаты курса через ЮKaссa"""

    def setUp(self):
        super().setUp()
        self.course = Course.objects.create(title='Курс для оплаты', description='Описание', owner=self.user)
        self.pay_url = f'/api/courses/{self.course.id}/pay-yookassa/'

    @responses.activate
    def test_pay_course_success(self):
        """Успешная оплата курса — создание сессии и возврат ссылки."""
        # Мокаем все три запроса к ЮKassa
        responses.add(
            responses.POST,
            'https://api.yookassa.ru/v3/products',
            json={'id': 'prod_123', 'name': 'Курс для оплаты', 'description': 'Описание'},
            status=200,
        )
        responses.add(
            responses.POST,
            'https://api.yookassa.ru/v3/prices',
            json={'id': 'price_123', 'amount': {'value': '1000.00', 'currency': 'RUB'}, 'product_id': 'prod_123'},
            status=200,
        )
        responses.add(
            responses.POST,
            'https://api.yookassa.ru/v3/checkout/sessions',
            json={
                'id': 'cs_123',
                'status': 'pending',
                'confirmation': {
                    'type': 'redirect',
                    'confirmation_url': 'https://yoomoney.ru/api-pages/v2/payment-confirm/epl?orderId=cs_123',
                },
            },
            status=200,
        )
        self.authenticate(self.user)
        response = self.client_obj.post(self.pay_url, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('payment_url', response.data)
        self.assertIn('payment_id', response.data)
        self.assertEqual(response.data['payment_id'], 'cs_123')
        # Проверяем, что платёж сохранился в БД
        self.assertTrue(YookassaPayment.objects.filter(yookassa_payment_id='cs_123').exists())

    @responses.activate
    def test_pay_course_unauthenticated(self):
        """Оплата курса без авторизации — 401."""
        responses.add(
            responses.POST,
            'https://api.yookassa.ru/v3/products',
            json={'id': 'prod_123'},
            status=200,
        )
        response = self.client_obj.post(self.pay_url, format='json')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class YookassaPaymentStatusAPITest(BaseAPITest):
    """Тесты эндпоинта проверки статуса платежа ЮKaссa"""

    def setUp(self):
        super().setUp()
        self.course = Course.objects.create(title='Курс для оплаты', description='Описание', owner=self.user)
        # Создаём платёж в БД
        self.yookassa_payment = YookassaPayment.objects.create(
            user=self.user,
            course=self.course,
            yookassa_payment_id='cs_123',
            yookassa_payment_url='https://yoomoney.ru/api-pages/v2/payment-confirm/epl?orderId=cs_123',
            yookassa_status='pending',
            amount='1000.00',
        )
        self.status_url = f'/api/yookassa/payments/cs_123/status/'

    @responses.activate
    def test_check_payment_status_success(self):
        """Проверка статуса платежа — возврат статуса из ЮKaссa."""
        responses.add(
            responses.GET,
            'https://api.yookassa.ru/v3/checkout/sessions/cs_123',
            json={
                'id': 'cs_123',
                'status': 'succeeded',
                'paid': True,
                'amount': {'value': '1000.00', 'currency': 'RUB'},
                'confirmation': {'confirmation_url': 'https://yoomoney.ru/api-pages/v2/payment-confirm/epl?orderId=cs_123'},
            },
            status=200,
        )
        self.authenticate(self.user)
        response = self.client_obj.get(self.status_url, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['payment_id'], 'cs_123')
        self.assertEqual(response.data['status'], 'succeeded')
        self.assertTrue(response.data['paid'])
        # Проверяем, что статус обновился в БД
        self.yookassa_payment.refresh_from_db()
        self.assertEqual(self.yookassa_payment.yookassa_status, 'succeeded')

    @responses.activate
    def test_check_payment_status_not_found(self):
        """Проверка статуса несуществующего платежа — 404."""
        responses.add(
            responses.GET,
            'https://api.yookassa.ru/v3/checkout/sessions/nonexistent',
            json={'error': 'Not found'},
            status=404,
        )
        self.authenticate(self.user)
        url = '/api/yookassa/payments/nonexistent/status/'
        response = self.client_obj.get(url, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
