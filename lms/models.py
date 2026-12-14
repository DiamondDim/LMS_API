from django.db import models
from django.conf import settings


class Course(models.Model):
    """
    Модель курса.
    Содержит название, превью, описание и владельца.
    """
    title = models.CharField(max_length=200, verbose_name='Название курса')
    preview = models.ImageField(upload_to='courses_previews/', blank=True, null=True, verbose_name='Превью')
    description = models.TextField(verbose_name='Описание')
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='courses',
        verbose_name='Владелец курса',
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name = 'Курс'
        verbose_name_plural = 'Курсы'
        ordering = ['-id']

    def __str__(self):
        return self.title


class Lesson(models.Model):
    """
    Модель урока.
    Содержит ссылку на курс, название, описание, превью, ссылку на видео и владельца.
    """
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='lessons', verbose_name='Курс')
    title = models.CharField(max_length=200, verbose_name='Название урока')
    description = models.TextField(verbose_name='Описание')
    preview = models.ImageField(upload_to='lessons_previews/', blank=True, null=True, verbose_name='Превью')
    video_url = models.URLField(verbose_name='Ссылка на видео')
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='lessons_owner',
        verbose_name='Владелец урока',
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name = 'Урок'
        verbose_name_plural = 'Уроки'
        ordering = ['-id']

    def __str__(self):
        return f"{self.course.title} - {self.title}"


class YookassaPayment(models.Model):
    """
    Модель платежа через ЮKaссa.
    Связывает пользователя, курс и данные платежа во внешней системе.
    """
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='yookassa_payments',
        verbose_name='Пользователь'
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='yookassa_payments',
        verbose_name='Курс'
    )
    yookassa_payment_id = models.CharField(
        max_length=255,
        unique=True,
        verbose_name='ID платежа в ЮKaссa'
    )
    yookassa_payment_url = models.URLField(
        verbose_name='Ссылка на оплату в ЮKaссa'
    )
    yookassa_status = models.CharField(
        max_length=50,
        default='pending',
        verbose_name='Статус платежа в ЮKaссa'
    )
    amount = models.CharField(
        max_length=20,
        verbose_name='Сумма (рубли.копейки)'
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата создания'
    )

    class Meta:
        verbose_name = 'Платёж ЮKaссa'
        verbose_name_plural = 'Платежи ЮKaссa'
        ordering = ['-created_at']

    def __str__(self):
        return f"Платёж {self.yookassa_payment_id} ({self.amount} руб.)"
