from django.db import models
from core.models import BaseModel

class UserParent(BaseModel):
    """
    家长用户模型
    """
    phone = models.CharField(max_length=11, unique=True, verbose_name='手机号')
    password = models.CharField(max_length=128, verbose_name='密码')
    nickname = models.CharField(max_length=32, blank=True, verbose_name='昵称')
    avatar_url = models.CharField(max_length=256, blank=True, verbose_name='头像URL')
    gender = models.IntegerField(default=1, choices=((1, '男'), (2, '女')), verbose_name='性别')
    birthday = models.DateField(null=True, blank=True, verbose_name='生日')
    status = models.IntegerField(default=1, choices=((1, '正常'), (0, '禁用')), verbose_name='状态')

    class Meta:
        db_table = 'user_parent'
        verbose_name = '家长用户'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f'{self.nickname or "未设置昵称"} ({self.phone})'


class Child(BaseModel):
    """
    儿童信息模型
    """
    parent = models.ForeignKey(
        UserParent, 
        on_delete=models.CASCADE, 
        related_name='children',
        verbose_name='家长'
    )
    nickname = models.CharField(max_length=32, verbose_name='昵称')
    avatar_url = models.CharField(max_length=256, blank=True, verbose_name='头像URL')
    gender = models.IntegerField(default=1, choices=((1, '男'), (2, '女')), verbose_name='性别')
    birthday = models.DateField(null=True, blank=True, verbose_name='生日')
    status = models.IntegerField(default=1, choices=((1, '正常'), (0, '禁用')), verbose_name='状态')

    class Meta:
        db_table = 'child'
        verbose_name = '儿童信息'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f'{self.nickname} ({self.parent.phone}的孩子)'


class VerificationCode(BaseModel):
    """
    验证码模型
    """
    phone = models.CharField(max_length=11, verbose_name='手机号')
    code = models.CharField(max_length=6, verbose_name='验证码')
    is_used = models.BooleanField(default=False, verbose_name='是否已使用')
    expires_at = models.DateTimeField(verbose_name='过期时间')

    class Meta:
        db_table = 'verification_code'
        verbose_name = '验证码'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f'{self.phone}: {self.code}'

    @classmethod
    def generate_code(cls, phone):
        """
        生成验证码
        """
        from datetime import datetime, timedelta
        import random
        import string

        # 生成6位数字验证码
        code = ''.join(random.choices(string.digits, k=6))
        
        # 设置5分钟后过期
        expires_at = datetime.now() + timedelta(minutes=5)
        
        # 创建验证码记录
        verification = cls.objects.create(
            phone=phone,
            code=code,
            expires_at=expires_at
        )
        
        return verification

    def is_valid(self):
        """
        检查验证码是否有效
        """
        from django.utils import timezone
        return not self.is_used and self.expires_at > timezone.now()
