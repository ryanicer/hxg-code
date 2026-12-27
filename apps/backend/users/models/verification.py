from django.db import models
from django.utils import timezone
from datetime import timedelta

class VerificationCode(models.Model):
    """
    验证码模型
    """
    phone = models.CharField(max_length=11, verbose_name='手机号')
    code = models.CharField(max_length=4, verbose_name='验证码')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    expired_at = models.DateTimeField(verbose_name='过期时间')
    is_used = models.BooleanField(default=False, verbose_name='是否已使用')

    class Meta:
        db_table = 'verification_codes'
        verbose_name = '验证码'
        verbose_name_plural = verbose_name
        indexes = [
            models.Index(fields=['phone', 'code']),
        ]

    def is_valid(self):
        """检查验证码是否有效"""
        now = timezone.now()
        return not self.is_used and now <= self.expired_at

    @classmethod
    def generate_code(cls, phone):
        """
        生成新的验证码
        """
        import random
        code = ''.join([str(random.randint(0, 9)) for _ in range(4)])
        expired_at = timezone.now() + timedelta(minutes=5)
        
        # 使旧的验证码失效
        cls.objects.filter(phone=phone, is_used=False).update(is_used=True)
        
        # 创建新验证码
        verification = cls.objects.create(
            phone=phone,
            code=code,
            expired_at=expired_at
        )
        return verification
