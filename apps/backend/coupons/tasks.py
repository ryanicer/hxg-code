from celery import shared_task
from django.utils import timezone
from .models import CouponInstance


@shared_task
def check_expired_coupons():
    """检查并更新过期的卡券"""
    # 获取所有未使用或使用中的卡券
    active_coupons = CouponInstance.objects.filter(
        status__in=['unused', 'active']
    ).select_related('type')
    
    now = timezone.now()
    expired_count = 0
    
    for coupon in active_coupons:
        if coupon.is_expired():
            coupon.expire()
            expired_count += 1
            
    return f"已更新 {expired_count} 张过期卡券"


@shared_task
def cleanup_unused_coupons():
    """清理长期未使用的卡券
    
    将超过有效期2倍时间未使用的卡券标记为过期
    """
    unused_coupons = CouponInstance.objects.filter(
        status='unused'
    ).select_related('type')
    
    now = timezone.now()
    cleaned_count = 0
    
    for coupon in unused_coupons:
        # 计算最大保留时间（有效期的2倍）
        max_keep_days = coupon.type.validity_days * 2
        if (now - coupon.created_at).days > max_keep_days:
            coupon.expire()
            cleaned_count += 1
            
    return f"已清理 {cleaned_count} 张未使用的过期卡券"
