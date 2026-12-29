from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

app_name = 'habits'

router = DefaultRouter()
router.register('records', views.HabitRecordViewSet, basename='habit-record')
router.register('', views.HabitViewSet, basename='habit')

urlpatterns = [
    path('', include(router.urls)),
]
