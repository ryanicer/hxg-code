from django.db import models
from django.contrib.auth.models import AbstractBaseUser
from core.models import TimeStampedModel
from ..utils.validators import validate_phone, validate_password


class UserParentManager(models.Manager):
    def create_user(self, phone, password=None, **extra_fields):
        if not phone:
            raise ValueError('手机号是必填项')
        user = self.model(phone=phone, **extra_fields)
        user.password = password  # 密码加密将在序列化器中处理
        user.save(using=self._db)
        return user

    def get_by_natural_key(self, phone):
        """按用户名字段查找用户，兼容 Django authenticate 调用"""
        return self.get(phone=phone)


class UserParent(AbstractBaseUser, TimeStampedModel):
    """
    用户父表，存储基本用户信息
    """
    USERNAME_FIELD = 'phone'
    REQUIRED_FIELDS = []

    phone = models.CharField(
        max_length=11, 
        unique=True, 
        validators=[validate_phone],
        verbose_name='手机号'
    )
    password = models.CharField(
        max_length=128,
        verbose_name='密码'
    )
    status = models.IntegerField(
        default=1, 
        verbose_name='状态', 
        help_text='1:正常, 0:禁用'
    )
    nickname = models.CharField(
        max_length=32,
        null=True,
        blank=True,
        verbose_name='昵称'
    )
    avatar_url = models.URLField(
        max_length=200,
        null=True,
        blank=True,
        verbose_name='头像URL'
    )
    gender = models.SmallIntegerField(
        choices=[(1, '男'), (2, '女')],
        default=1,
        verbose_name='性别'
    )
    birthday = models.DateField(
        null=True,
        blank=True,
        verbose_name='生日'
    )

    objects = UserParentManager()

    class Meta:
        db_table = 'user_parent'
        verbose_name = '用户父表'
        verbose_name_plural = verbose_name

    @property
    def is_anonymous(self):
        return False

    @property
    def is_active(self):
        return self.status == 1

    @property
    def is_staff(self):
        """兼容 Django Admin 登录所需的 staff 属性"""
        # 将所有有效用户视为 staff，或可根据业务权限自定义
        return True

    def get_username(self):
        return self.phone

    def has_perm(self, perm, obj=None):
        return True

    def has_module_perms(self, app_label):
        return True
