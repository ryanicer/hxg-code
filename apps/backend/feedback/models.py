from django.db import models
from django.utils import timezone

class Feedback(models.Model):
    """
    用户反馈模型
    """
    STATUS_CHOICES = [
        (0, '待处理'),
        (1, '处理中'),
        (2, '已处理'),
        (3, '已关闭')
    ]

    TYPE_CHOICES = [
        ('bug', '问题反馈'),
        ('suggestion', '建议'),
        ('other', '其他')
    ]
    
    type = models.CharField('反馈类型', max_length=20, choices=TYPE_CHOICES, default='other')
    content = models.TextField('反馈内容')
    contact = models.CharField('联系方式', max_length=100, blank=True)
    status = models.SmallIntegerField('状态', choices=STATUS_CHOICES, default=0)
    created_at = models.DateTimeField('创建时间', default=timezone.now)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    deleted_at = models.DateTimeField('删除时间', null=True, blank=True)

    class Meta:
        db_table = 'feedback'
        verbose_name = '反馈'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f'反馈 {self.id}'

class FeedbackImage(models.Model):
    """
    反馈图片模型
    """
    feedback = models.ForeignKey(Feedback, on_delete=models.CASCADE, related_name='images')
    image_url = models.CharField('图片URL', max_length=255)
    created_at = models.DateTimeField('创建时间', default=timezone.now)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    deleted_at = models.DateTimeField('删除时间', null=True, blank=True)

    class Meta:
        db_table = 'feedback_image'
        verbose_name = '反馈图片'
        verbose_name_plural = verbose_name

    def __str__(self):
        return f'反馈图片 {self.id}'