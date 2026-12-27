from django.db import models

# Create your models here.

class TimeStampedModel(models.Model):
    """
    An abstract base class model that provides self-updating
    ``created_at`` and ``updated_at`` fields.
    """
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True

    def soft_delete(self):
        """Soft delete the model instance."""
        from django.utils import timezone
        self.deleted_at = timezone.now()
        
        # 如果模型有status字段，将其设置为0（禁用）
        if hasattr(self, 'status'):
            self.status = 0
            
        self.save()

    def restore(self):
        """Restore the soft-deleted model instance."""
        self.deleted_at = None
        
        # 如果模型有status字段，将其设置为1（正常）
        if hasattr(self, 'status'):
            self.status = 1
            
        self.save()


class CommonConfig(models.Model):
    """通用配置表"""
    config_key = models.CharField('配置键名', max_length=64, unique=True)
    config_value = models.TextField('配置值')
    description = models.CharField('配置描述', max_length=255, null=True, blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    
    class Meta:
        db_table = 'common_configs'
        verbose_name = '通用配置'
        verbose_name_plural = '通用配置'
        
    def __str__(self):
        return f"{self.config_key}"


class UserConfig(models.Model):
    """用户配置表"""
    user = models.ForeignKey('users.UserParent', on_delete=models.CASCADE, related_name='configs', verbose_name='用户')
    config_key = models.CharField('配置键名', max_length=64)
    config_value = models.TextField('配置值')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    
    class Meta:
        db_table = 'user_configs'
        verbose_name = '用户配置'
        verbose_name_plural = '用户配置'
        indexes = [
            models.Index(fields=['user', 'config_key'], name='idx_user_configs_user_config')
        ]
        unique_together = ['user', 'config_key']
        
    def __str__(self):
        return f"{self.user.phone} - {self.config_key}"
