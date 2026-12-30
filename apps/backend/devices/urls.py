from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views
from .heartbeat import device_heartbeat
from .image_views import DeviceImageViewSet, device_upload_image
from .views import upload_logs

router = DefaultRouter()
router.register(r'register', views.DeviceRegistrationView, basename='device-register')
router.register(r'images', DeviceImageViewSet, basename='device-image')
# HXG-16：detail lookup 收窄为纯数字（lookup_value_regex 已设于 DeviceViewSet 类属性），防止非数字 pk 匹配
router.register(r'', views.DeviceViewSet, basename='device')

# HXG-16：非 router 路由必须前置——router 空前缀 detail 路由会吞掉 heartbeat/upload 等单段路径
urlpatterns = [
    path('heartbeat/', device_heartbeat, name='device-heartbeat'),
    path('upload/image/', device_upload_image, name='device-upload-image'),
    path('logs/upload/', upload_logs, name='device-upload-logs'),
    path('', include(router.urls)),
]

# 添加额外的路由名称映射
device_check_binding_status = views.DeviceViewSet.as_view({'get': 'check_binding_status'})
device_generate_web_binding_token = views.DeviceViewSet.as_view({'post': 'generate_web_binding_token'})
urlpatterns += [
    path('check_binding_status/', device_check_binding_status, name='device-check-binding-status'),
    path('generate_web_binding_token/', device_generate_web_binding_token, name='device-generate-web-binding-token'),
    # 兼容 /binding-token/generate/ 路径，生成绑定令牌
    path('binding-token/generate/', device_generate_web_binding_token, name='device-generate-binding-token'),
]
