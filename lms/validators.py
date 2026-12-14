from rest_framework import serializers


class YouTubeValidator:
    """
    Кастомный валидатор для проверки ссылок на видео.
    Разрешает только ссылки, ведущие на youtube.com.
    """

    def __init__(self, field):
        """
        Инициализация валидатора с именем поля, которое нужно проверять.

        :param field: название поля модели/сериализатора (строка)
        """
        self.field = field

    def __call__(self, value):
        """
        Проверяет значение поля на принадлежность к домену youtube.com.

        :param value: значение поля (строка со ссылкой)
        :raises serializers.ValidationError: если ссылка не ведёт на youtube.com
        """
        if 'youtube.com' not in value:
            raise serializers.ValidationError(
                'Разрешены только ссылки на youtube.com'
            )
