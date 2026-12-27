from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views
from .views import (
    AiHabitRecognitionViewSet,
    AiRecognitionRecordViewSet,
    AiRuleDefinitionViewSet,
    AiRuleExecutionViewSet
)

app_name = 'ai'

router = DefaultRouter()
router.register(r'recognitions', AiHabitRecognitionViewSet, basename='ai-recognition')
router.register(r'recognition-records', AiRecognitionRecordViewSet, basename='ai-recognition-record')
router.register(r'rules', AiRuleDefinitionViewSet, basename='ai-rule')
router.register(r'rule-executions', AiRuleExecutionViewSet, basename='ai-rule-execution')

urlpatterns = [
    # AI模块相关的URL会在这里添加
    path('', include(router.urls)),
]
