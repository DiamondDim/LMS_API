# LMS API - Платформа для онлайн-обучения

## Описание
Бэкенд-сервер для платформы онлайн-обучения (LMS), реализованный на Django REST Framework. 
Позволяет управлять курсами, уроками и профилями пользователей через RESTful API.

## 🛠 Технологический стек
- Python 3.13
- Django 6.1.3
- Django REST Framework 3.18.3
- djangorestframework-simplejwt 5.5.1 (JWT-авторизация)
- django-filter (фильтрация и сортировка)
- Pillow 13.0.0 (для работы с изображениями)
- Poetry (управление зависимостями)

## 🚀 Установка и запуск

### 1. Клонирование репозитория
```bash
git clone https://github.com/DiamondDim/LMS_API.git
cd LMS_API
```
### 2.Установка зависимостей
```bash
poetry install
```
### 3. Активация виртуального окружения
```bash
poetry shell
```
### 4. Миграции базы данных
```bash
python manage.py migrate
```
### 5. Создание суперпользователя
```bash
python manage.py createsuperuser
```
### 6. Загрузка тестовых данных (фикстуры)
```bash
python manage.py loaddata users/fixtures/groups.json
python manage.py loaddata users/fixtures/payments.json
```
### 7. Запуск сервера
```bash
python manage.py runserver
```
- Сервер будет доступен по адресу: **http://127.0.0.1:8000/**

## 📊 Структура проекта
```bash
lms_project/
├── config/                  # Настройки Django проекта
│   ├── __init__.py
│   ├── asgi.py              # ASGI конфигурация
│   ├── settings.py          # Настройки проекта (BASE_DIR, DATABASES, REST_FRAMEWORK, SIMPLE_JWT, AUTH_USER_MODEL)
│   ├── urls.py              # Главный URL-роутер (admin, API, JWT-токены)
│   └── wsgi.py              # WSGI конфигурация
├── lms/                     # Приложение курсов и уроков
│   ├── __init__.py
│   ├── admin.py             # Админка Course, Lesson
│   ├── apps.py              # LmsConfig
│   ├── migrations/
│   │   ├── __init__.py
│   │   ├── 0001_initial.py  # Создание моделей Course, Lesson (без поля owner)
│   │   ├── 0002_alter_course_preview_alter_lesson_preview.py  # preview -> blank=True, null=True
│   │   └── 0003_course_owner_lesson_owner.py  # Добавление поля owner в Course и Lesson
│   ├── models.py            # Модели Course, Lesson (с полем owner FK -> User)
│   ├── serializers.py       # CourseSerializer (lessons_count, lessons), LessonSerializer
│   ├── tests.py             # Тесты курсов и уроков (CRUD, права владельца и модератора)
│   ├── urls.py              # Маршруты курсов (ViewSet) и уроков (Generic Views)
│   └── views.py             # CourseViewSet, LessonListCreateAPIView, LessonRetrieveUpdateDestroyAPIView
├── users/                   # Приложение пользователей и платежей
│   ├── __init__.py
│   ├── admin.py             # Админка User (CustomUserAdmin)
│   ├── apps.py              # UsersConfig
│   ├── migrations/
│   │   ├── __init__.py
│   │   ├── 0001_initial.py  # Создание модели User (email вместо username)
│   │   └── 0002_payment.py  # Создание модели Payment
│   ├── models.py            # Модели User (CustomUserManager, email=USERNAME_FIELD), Payment
│   ├── serializers.py       # UserSerializer, UserPublicSerializer, UserRegistrationSerializer, PaymentSerializer
│   ├── tests.py             # Тесты регистрации, CRUD пользователей, профиля, платежей
│   ├── urls.py              # Маршруты регистрации, пользователей, профиля, платежей
│   ├── views.py             # UserRegistrationView, UserViewSet, UserProfileRetrieveUpdateAPIView, PaymentListAPIView
│   ├── permissions.py       # IsModerator, IsOwner, IsOwnerOrModerator
│   └── fixtures/
│       ├── groups.json      # Фикстура группы модераторов (группа "moderators")
│       └── payments.json    # Фикстура примеров платежей
├── manage.py                # Точка входа Django
├── pyproject.toml           # Конфигурация Poetry (зависимости: Django, DRF, Pillow, simplejwt, django-filter)
├── README.md                # Документация проекта (описание, стек, эндпоинты, запуск)
└── .gitignore               # Исключения для Git (__pycache__, .env, venv, media, staticfiles, *.sqlite3)
```
## 🔌 API Эндпоинты
###  Курсы (ViewSet)
| Команда | Описание |
|---------|----------|
| GET `/api/courses/` | Список всех курсов |
| POST `/api/courses/` | Создание курса |
| GET `/api/courses/{id}/` | Получение курса по ID |
| PUT `/api/courses/{id}/` | Полное обновление курса |
| PATCH `/api/courses/{id}/` | Частичное обновление курса |
| DELETE `/api/courses/{id}/` | Удаление курса |
###  Уроки (Generic Views)
| Команда | Описание |
|-------|----------|
| GET `/api/lessons/` | Список всех уроков |
| POST `/api/lessons/` | Создание урока |
| GET `/api/lessons/{id}/` | Получение урока по ID |
| PUT `/api/lessons/{id}/` | Полное обновление урока |
| PATCH `/api/lessons/{id}/` | Частичное обновление урока |
| DELETE `/api/lessons/{id}/` | Удаление урока |
#### Регистрация
| Команда | Описание | Права |
|---------|----------|-------|
| POST `/api/auth/register/` | Создание нового пользователя (email, пароль, телефон, город) | Доступно без авторизации |

#### JWT-токены
| Команда                    | Описание | Права |
|----------------------------|----------|-------|
| POST `/api/token/`        | Получение пары access/refresh токенов | Доступно без авторизации |
| POST `/api/token/refresh/` | Обновление access-токена по refresh-токену | Доступно без авторизации |

#### CRUD пользователей
| Команда | Описание | Права |
|---------|----------|-------|
| GET `/api/auth/users/` | Список всех пользователей | Только владелец или модератор |
| GET `/api/auth/users/{id}/` | Получение пользователя по ID | Только владелец или модератор |
| PUT `/api/auth/users/{id}/` | Полное обновление пользователя | Только владелец или модератор |
| PATCH `/api/auth/users/{id}/` | Частичное обновление пользователя | Только владелец или модератор |
| DELETE `/api/auth/users/{id}/` | Удаление пользователя | Только владелец или модератор |                                            |

Все остальные эндпоинт API закрыты авторизацией (`IsAuthenticated` по умолчанию).

###  Платежи (С фильтрацией и сортировкой)
| Команда | Описание |
|-------|----------|
| GET `/api/payments/` | Список всех платежей |
| GET `/api/payments/?ordering=payment_date` | Сортировка по дате (по возрастанию) |
| GET `/api/payments/?ordering=-payment_date` | Сортировка по дате (по убыванию) |
| GET `/api/payments/?course={id}` | Фильтр по курсу |
| GET `/api/payments/?lesson={id}` | Фильтр по уроку |
| GET `/api/payments/?payment_method=cash` | Фильтр по способу оплаты |

### Группа модераторов и права доступа

#### Группа модераторов
| Название | Права |
|----------|-------|
| `moderators` | Просмотр и редактирование любых курсов и уроков, но не создание и не удаление |

#### Права на курсы (CourseViewSet)
| Действие | Права |
|----------|-------|
| `list`, `retrieve` | Любой авторизованный пользователь |
| `create` | Любой авторизованный, кроме модератора |
| `destroy` | Только владелец объекта |
| `update`, `partial_update` | Модератор **или** владелец курса |

#### Права на уроки (Generic Views)
| Действие | Права |
|----------|-------|
| GET `/api/lessons/` | Любой авторизованный пользователь |
| POST `/api/lessons/` | Любой авторизованный, кроме модератора |
| GET `/api/lessons/{id}/` | Любой авторизованный пользователь |
| PUT/PATCH `/api/lessons/{id}/` | Модератор **или** владелец урока |
| DELETE `/api/lessons/{id}/` | Любой авторизованный, кроме модератора |

При создании курса или урока поле `owner` автоматически привязывается к текущему авторизованному пользователю.

### Права на профиль пользователя

| Действие | Кто может | Права |
|----------|-----------|-------|
| Просмотр любого профиля GET `/api/users/{id}/` | Любой авторизованный пользователь | `IsAuthenticated` |
| Редактирование своего профиля PATCH `/api/users/{id}/` | Только владелец профиля | `IsOwnerOrModerator` |
| Редактирование чужого профиля | Запрещено | 403 |

Для чужого профиля доступны только общие поля: email, телефон, город, аватар. История платежей скрыта.

### Валидация ссылок

- Для поля `video_url` уроков применён кастомный валидатор `YouTubeValidator`. 
- Запись допускается только для ссылок, ведущих на `youtube.com`. 
- При попытке сохранить ссылку на другой ресурс возвращается ошибка:

```text
Разрешены только ссылки на youtube.com
```

### Подписка на курс
- Модель Subscription связывает пользователя и курс (unique_together для пары user + course).

| Действие | Кто может | Права |
|----------|-----------|-------|
| POST `/api/courses/{id}/subscribe/` | Создание или удаление подписки на курс | Только авторизованные |

### Пагинация
- Для списков курсов и уроков применена пагинация PageNumberPagination:

| Параметр              | Значение  | Описание|
|-----------------------|-----------|------|
| page_size             | 5         | Количество элементов на странице по умолчанию |
| page_size_query_param | page_size | Параметр запроса для изменения размера страницы |
| max_page_size         | 100       | Максимально допустимый размер страницы |

##### Применено к эндпоинтам:

- GET /api/courses/
- GET /api/lessons/
##### Ответ содержит ключи count, next, previous, results.

##  🧪 Тестирование и покрытие
Проект покрыт тестами (модули `lms/tests.py` и `users/tests.py`). Все **53 теста** проходят успешно.

##### Запуск тестов:

```bash
python manage.py test
```
##### Покрытие тестами составляет: 96%.

- Отчёт покрытия сохраняется в файле coverage.txt (текстовый вариант). Подробный HTML-отчёт генерируется командами:
```bash
coverage run --source='.' manage.py test lms users

coverage html
```

## 👨‍💻 Автор

#### Дмитрий Леонтьев (DiamondDim)
#### © 2026

## 📄 Лицензия

#### MIT — Учебный проект для курса Python-разработки Skypro.

