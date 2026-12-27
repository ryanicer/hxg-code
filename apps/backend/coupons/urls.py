from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('types', views.CouponTypeViewSet)
router.register('instances', views.CouponInstanceViewSet, basename='coupon-instance')

urlpatterns = [
    path('', include(router.urls)),
]
