from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from rest_framework import authentication, exceptions
from datetime import timedelta
import secrets
import logging

from .models import Device, DeviceBindingToken, DeviceLog
from core.logging_utils import mask_secret

logger = logging.getLogger(__name__)

class DeviceTokenAuthentication(authentication.BaseAuthentication):
    """设备Token认证中间件"""
    
    def authenticate(self, request):
        """认证设备Token
        
        Args:
            request: HTTP请求对象
            
        Returns:
            (device, None): 认证成功返回设备对象和None
            None: 认证失败返回None
            
        Raises:
            AuthenticationFailed: Token无效或过期时抛出认证失败异常
        """
        device_token = request.META.get('HTTP_X_DEVICE_TOKEN')
        
        if not device_token:
            return None
            
        try:
            device = Device.objects.get(token__token=device_token, token__status=1)
            
            # 检查Token是否过期
            if device.token.expires_at < timezone.now():
                device.token.status = 2  # 已过期
                device.token.save()
                
                # 记录Token过期日志
                DeviceLog.objects.create(
                    device=device,
                    operation_type=5,  # 异常
                    operation_result=0,  # 失败
                    detail=f"设备Token过期: {device.mac_address}"
                )
                
                logger.warning(f"Device token expired for device {device.mac_address}")
                raise exceptions.AuthenticationFailed(_('Token已过期'))
            
            # 检查设备状态
            if device.status == 0:  # 离线状态
                device.status = 1  # 更新为在线
                device.last_online_time = timezone.now()
                device.save()
                
                # 记录设备上线日志
                DeviceLog.objects.create(
                    device=device,
                    operation_type=1,  # 上线
                    operation_result=1,  # 成功
                    detail=f"设备认证上线: {device.mac_address}"
                )
                
            return (device, None)
        except Device.DoesNotExist:
            logger.error(f"Invalid device token: {mask_secret(device_token)}")
            raise exceptions.AuthenticationFailed(_('无效的Token'))
    
    @staticmethod
    def generate_token():
        """生成设备Token
        
        Returns:
            str: 64位随机Token字符串
        """
        return secrets.token_hex(32)
    
    @staticmethod
    def create_token(device):
        """创建设备Token
        
        Args:
            device: 设备对象
            
        Returns:
            DeviceBindingToken: 设备Token对象
        """
        # 将该设备的其他Token设置为失效
        DeviceBindingToken.objects.filter(device=device).update(status=0)
        
        # 获取设备绑定的用户
        device_binding = device.bindings.filter(status=1).first()
        if not device_binding:
            raise exceptions.AuthenticationFailed(_('设备未绑定用户'))
            
        # 创建新Token
        token = DeviceBindingToken.objects.create(
            device=device,
            user=device_binding.user,
            token=DeviceTokenAuthentication.generate_token(),
            expires_at=timezone.now() + timedelta(days=30),  # Token有效期30天
            status=1
        )
        
        return token
    
    @staticmethod
    def refresh_token(device):
        """刷新设备Token
        
        Args:
            device: 设备对象
            
        Returns:
            DeviceBindingToken: 新的设备Token对象
        """
        return DeviceTokenAuthentication.create_token(device)