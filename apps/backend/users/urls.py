from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AuthViewSet, UserProfileViewSet, ChildViewSet

router = DefaultRouter()
router.register('auth', AuthViewSet, basename='auth')
router.register('profile', UserProfileViewSet, basename='profile')
router.register('children', ChildViewSet, basename='children')

urlpatterns = [
    path('', include(router.urls)),
]
