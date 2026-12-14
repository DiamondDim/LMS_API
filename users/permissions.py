from rest_framework import permissions
from rest_framework.permissions import BasePermission


class IsModerator(BasePermission):
    """Проверка: пользователь входит в группу 'moderators'"""

    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.groups.filter(name='moderators').exists()


class IsOwner(BasePermission):
    """Проверка: объект принадлежит текущему пользователю"""

    def has_object_permission(self, request, view, obj):
        # Проверяем, есть ли у объекта поле owner
        if hasattr(obj, 'owner'):
            return obj.owner == request.user
        return False


class IsOwnerOrModerator(BasePermission):
    """Модератор ИЛИ владелец объекта. Просмотр доступен любому авторизованному."""

    def has_permission(self, request, view):
        return request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        # Просмотр профиля — любому авторизованному пользователю
        if request.method in permissions.SAFE_METHODS:
            return True
        # Редактирование — модератор или владелец
        if request.user.groups.filter(name='moderators').exists():
            return True
        if hasattr(obj, 'owner'):
            return obj.owner == request.user
        return obj == request.user
