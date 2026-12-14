from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    UserProfileRetrieveUpdateAPIView,
    PaymentListAPIView,
    UserRegistrationView,
    UserViewSet,
    SubscriptionView,
)

router = DefaultRouter()
router.register(r'users', UserViewSet, basename='user')

urlpatterns = [
    path('auth/register/', UserRegistrationView.as_view(), name='user-register'),
    path('auth/', include(router.urls)),
    path('users/<int:pk>/', UserProfileRetrieveUpdateAPIView.as_view(), name='user-profile'),
    path('payments/', PaymentListAPIView.as_view(), name='payment-list'),
    path('courses/<int:course_id>/subscribe/', SubscriptionView.as_view(), name='course-subscribe'),
]
