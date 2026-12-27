from django.db import models
from core.models import TimeStampedModel
from .user import UserParent

class Child(TimeStampedModel):
    """
    儿童信息表
    """
    parent = models.ForeignKey(
        UserParent, 
        on_delete=models.CASCADE,
        related_name='children',
        verbose_name='家长'
    )
    nickname = models.CharField(
        max_length=32,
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
    status = models.IntegerField(
        default=1,
        verbose_name='状态',
        help_text='1:正常, 0:禁用'
    )

    class Meta:
        db_table = 'children'
        verbose_name = '儿童信息'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f"{self.nickname} - {self.parent.phone}"
