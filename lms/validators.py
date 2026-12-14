from rest_framework import serializers


class YouTubeValidator:
    """
    Кастомный валидатор для проверки ссылок на видео.
    Разрешает только ссылки, ведущие на youtube.com.
    """

    def __init__(self, field=None):
        """
        Инициализация валидатора с именем поля, которое нужно проверять.

        :param field: название поля модели/сериализатора (строка)
        """
        self.field = field

    def __call__(self, value):
        """
        Проверяет значение на принадлежность к домену youtube.com.

        Поддерживает два случая:
        - значение — строка (когда валидатор на поле);
        - значение — словарь всех полей (когда валидатор в Meta.validators).

        :param value: значение поля или словарь полей
        :raises serializers.ValidationError: если ссылка не ведёт на youtube.com
        """
        # Если валидатор пришёл из Meta.validators, value — словарь всех полей
        if isinstance(value, dict):
            value = value.get(self.field, '')

        if value and 'youtube.com' not in value:
            raise serializers.ValidationError(
                'Разрешены только ссылки на youtube.com'
            )
