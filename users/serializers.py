from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import User, Payment
from lms.serializers import CourseSerializer, LessonSerializer


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Сериализатор регистрации нового пользователя"""
    password = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})
    password2 = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})

    class Meta:
        model = User
        fields = ['id', 'email', 'password', 'password2', 'phone', 'city']
        extra_kwargs = {
            'email': {'required': True},
        }

    def validate_email(self, value):
        User = get_user_model()
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("Пользователь с таким email уже существует.")
        return value

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({"password2": "Пароли не совпадают."})
        return attrs

    def create(self, validated_data):
        validated_data.pop('password2')
        user = User.objects.create_user(
            email=validated_data['email'],
            password=validated_data['password'],
            phone=validated_data.get('phone', ''),
            city=validated_data.get('city', '')
        )
        return user


class PaymentSerializer(serializers.ModelSerializer):
    course = CourseSerializer(read_only=True)
    lesson = LessonSerializer(read_only=True)

    class Meta:
        model = Payment
        fields = ['id', 'user', 'payment_date', 'course', 'lesson', 'amount', 'payment_method']


class UserSerializer(serializers.ModelSerializer):
    # Бонус ⭐: история платежей пользователя
    payments = PaymentSerializer(many=True, read_only=True)

    class Meta:
        model = User
        fields = ['id', 'email', 'phone', 'city', 'avatar', 'payments']


class UserPublicSerializer(serializers.ModelSerializer):
    """Сериализатор для просмотра чужого профиля (без истории платежей)"""
    class Meta:
        model = User
        fields = ['id', 'email', 'phone', 'city', 'avatar']
