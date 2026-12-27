from django.db import models
from django.utils import timezone
from users.models.user import UserParent

# Create your models here.

class Device(models.Model):
    """设备模型"""
    # 设备状态常量
    STATUS_OFFLINE = 0
    STATUS_ONLINE = 1
    STATUS_CHOICES = (
        (STATUS_OFFLINE, '离线'),
        (STATUS_ONLINE, '在线'),
    )
    NETWORK_MODE_CHOICES = (
        ('BLE', '蓝牙配网'),
        ('QR', '二维码配网'),
        ('WEB', '网页配网'),
    )
    
    mac_address = models.CharField('MAC地址', max_length=17, unique=True)
    firmware_version = models.CharField('固件版本', max_length=20)
    device_name = models.CharField('设备名称', max_length=50, null=True, blank=True)
    status = models.IntegerField('设备状态', choices=STATUS_CHOICES, default=STATUS_ONLINE)
    last_online_time = models.DateTimeField('最后在线时间', null=True, blank=True)
    network_mode = models.CharField('网络配置模式', max_length=20, choices=NETWORK_MODE_CHOICES, null=True, blank=True)
    ip_address = models.CharField('IP地址', max_length=15, null=True, blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    is_deleted = models.BooleanField('是否删除', default=False)
    
    class Meta:
        db_table = 'devices'
        verbose_name = '设备'
        verbose_name_plural = '设备'
        
    def __str__(self):
        return f"{self.device_name or '未命名设备'} ({self.mac_address})"


class DeviceConfig(models.Model):
    """设备配置模型"""
    device = models.OneToOneField(Device, on_delete=models.CASCADE, related_name='config', verbose_name='设备')
    resolution = models.CharField('分辨率', max_length=20, null=True, blank=True)
    capture_interval = models.IntegerField('拍摄间隔(秒)', null=True, blank=True)
    sleep_time = models.CharField('休眠时间段', max_length=50, null=True, blank=True)
    log_enabled = models.BooleanField('日志开关', default=False)
    auto_upgrade = models.BooleanField('自动升级', default=True)
    video_enabled = models.BooleanField('视频功能开关', default=True)
    video_resolution = models.CharField('视频分辨率', max_length=20, default='640x480')
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    is_deleted = models.BooleanField('是否删除', default=False)
    
    class Meta:
        db_table = 'device_configs'
        verbose_name = '设备配置'
        verbose_name_plural = '设备配置'
        
    def __str__(self):
        return f"{self.device.device_name or '未命名设备'} 的配置"


class DeviceBinding(models.Model):
    """设备绑定模型"""
    STATUS_CHOICES = (
        (0, '已解绑'),
        (1, '绑定中'),
    )
    BINDING_METHOD_CHOICES = (
        ('BLE', '蓝牙配网'),
        ('QR', '二维码配网'),
        ('WEB', '网页配网'),
    )
    
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='bindings', verbose_name='设备')
    user = models.ForeignKey(UserParent, on_delete=models.CASCADE, related_name='device_bindings', verbose_name='用户')
    bind_time = models.DateTimeField('绑定时间')
    unbind_time = models.DateTimeField('解绑时间', null=True, blank=True)
    status = models.IntegerField('绑定状态', choices=STATUS_CHOICES, default=1)
    binding_method = models.CharField('绑定方式', max_length=20, choices=BINDING_METHOD_CHOICES, null=True, blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    is_deleted = models.BooleanField('是否删除', default=False)
    
    class Meta:
        db_table = 'device_bindings'
        verbose_name = '设备绑定'
        verbose_name_plural = '设备绑定'
        unique_together = ('device', 'user', 'status')
        
    def __str__(self):
        return f"{self.device.mac_address} - {self.user.phone}"


class DeviceBindingToken(models.Model):
    """设备绑定令牌模型"""
    STATUS_CHOICES = (
        (0, '已使用'),
        (1, '有效'),
        (2, '已过期'),
    )
    
    token = models.CharField('绑定令牌', max_length=64, unique=True)
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='token', verbose_name='设备', null=True, blank=True)
    user = models.ForeignKey(UserParent, on_delete=models.CASCADE, related_name='binding_tokens', verbose_name='用户')
    expires_at = models.DateTimeField('过期时间')
    status = models.IntegerField('状态', choices=STATUS_CHOICES, default=1)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    
    class Meta:
        db_table = 'device_binding_tokens'
        verbose_name = '设备绑定令牌'
        verbose_name_plural = '设备绑定令牌'
        
    def __str__(self):
        return f"{self.token[:8]}... - {self.user.phone}"
    
    def is_expired(self):
        """检查令牌是否已过期"""
        return timezone.now() > self.expires_at
    
    def mark_as_used(self):
        """标记令牌为已使用"""
        self.status = 0
        self.save(update_fields=['status', 'updated_at'])
    
    def mark_as_expired(self):
        """标记令牌为已过期"""
        self.status = 2
        self.save(update_fields=['status', 'updated_at'])


class DeviceLog(models.Model):
    """设备日志模型"""
    OPERATION_TYPE_CHOICES = (
        (1, '上线'),
        (2, '离线'),
        (3, '配置更新'),
        (4, '固件升级'),
        (5, '异常'),
        (6, '视频访问'),
    )
    OPERATION_RESULT_CHOICES = (
        (0, '失败'),
        (1, '成功'),
    )
    
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='logs', verbose_name='设备')
    operation_type = models.IntegerField('操作类型', choices=OPERATION_TYPE_CHOICES)
    operation_result = models.IntegerField('操作结果', choices=OPERATION_RESULT_CHOICES)
    log_type = models.CharField('日志类型', max_length=20, null=True, blank=True)
    detail = models.TextField('详细信息', null=True, blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    is_deleted = models.BooleanField('是否删除', default=False)
    
    class Meta:
        db_table = 'device_logs'
        verbose_name = '设备日志'
        verbose_name_plural = '设备日志'
        
    def __str__(self):
        return f"{self.device.mac_address} - {self.get_operation_type_display()} - {self.get_operation_result_display()}"


class DeviceImage(models.Model):
    """设备图片模型"""
    STATUS_CHOICES = (
        (0, '删除'),
        (1, '正常'),
    )
    
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='images', verbose_name='设备')
    cos_url = models.CharField('图片URL', max_length=255)
    image_name = models.CharField('图片名称', max_length=128, null=True, blank=True)
    capture_time = models.DateTimeField('拍摄时间')
    file_size = models.IntegerField('文件大小', null=True, blank=True)
    resolution = models.CharField('图片分辨率', max_length=20, null=True, blank=True)
    status = models.IntegerField('状态', choices=STATUS_CHOICES, default=1)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    
    class Meta:
        db_table = 'device_images'
        verbose_name = '设备图片'
        verbose_name_plural = '设备图片'
        
    def __str__(self):
        return f"{self.device.mac_address} - {self.image_name or '未命名图片'}"


class DeviceAuth(models.Model):
    """设备认证模型"""
    STATUS_CHOICES = (
        (0, '禁用'),
        (1, '启用'),
    )
    
    device = models.OneToOneField(Device, on_delete=models.CASCADE, related_name='auth', verbose_name='设备')
    api_key = models.CharField('API密钥', max_length=128, unique=True)
    last_request_id = models.BigIntegerField('最后请求ID', default=0)
    expires_at = models.DateTimeField('过期时间')
    status = models.IntegerField('状态', choices=STATUS_CHOICES, default=1)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    
    class Meta:
        db_table = 'device_auth'
        verbose_name = '设备认证'
        verbose_name_plural = '设备认证'
        
    def __str__(self):
        return f"{self.device.mac_address} - {self.api_key[:8]}..."


class FirmwareVersion(models.Model):
    """固件版本模型"""
    STATUS_CHOICES = (
        (0, '禁用'),
        (1, '启用'),
    )
    
    version = models.CharField('版本号', max_length=32)
    device_type = models.CharField('设备类型', max_length=32)
    file_url = models.CharField('固件文件URL', max_length=255)
    file_size = models.IntegerField('文件大小')
    file_hash = models.CharField('文件哈希值', max_length=64)
    release_notes = models.TextField('发布说明', null=True, blank=True)
    is_forced = models.BooleanField('是否强制更新', default=False)
    status = models.IntegerField('状态', choices=STATUS_CHOICES, default=1)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    
    class Meta:
        db_table = 'firmware_versions'
        verbose_name = '固件版本'
        verbose_name_plural = '固件版本'
        unique_together = ('version', 'device_type')
        
    def __str__(self):
        return f"{self.device_type} - {self.version}"


class FirmwareUpgrade(models.Model):
    """固件升级记录模型"""
    STATUS_CHOICES = (
        (0, '待升级'),
        (1, '升级中'),
        (2, '成功'),
        (3, '失败'),
    )
    
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='upgrades', verbose_name='设备')
    firmware_version = models.ForeignKey(FirmwareVersion, on_delete=models.CASCADE, related_name='upgrades', verbose_name='固件版本')
    from_version = models.CharField('原版本号', max_length=32, null=True, blank=True)
    to_version = models.CharField('目标版本号', max_length=32)
    status = models.IntegerField('状态', choices=STATUS_CHOICES, default=0)
    start_time = models.DateTimeField('开始时间', null=True, blank=True)
    end_time = models.DateTimeField('结束时间', null=True, blank=True)
    error_message = models.TextField('错误信息', null=True, blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    
    class Meta:
        db_table = 'firmware_upgrades'
        verbose_name = '固件升级记录'
        verbose_name_plural = '固件升级记录'
        
    def __str__(self):
        return f"{self.device.mac_address} - {self.from_version} -> {self.to_version}"
