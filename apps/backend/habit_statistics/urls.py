from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import ChildStatisticsViewSet, HabitStatisticsViewSet, StatisticsReportViewSet

router = DefaultRouter()
router.register(r'child-statistics', ChildStatisticsViewSet, basename='child-statistics')
router.register(r'habit-statistics', HabitStatisticsViewSet, basename='habit-statistics')
router.register(r'reports', StatisticsReportViewSet, basename='statistics-reports')

urlpatterns = [
    path('', include(router.urls)),
]
