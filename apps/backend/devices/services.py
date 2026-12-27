from django.utils import timezone
from datetime import timedelta
import logging
logger = logging.getLogger(__name__)
from .models import Device, DeviceLog
from .authentication import DeviceTokenAuthentication
from core.models import CommonConfig  # 用于获取心跳超时配置
from functools import lru_cache

class DeviceAuthenticationService:
    """设备认证服务"""
    
    @staticmethod
    def authenticate_device(mac_address: str) -> tuple:
        """认证设备并生成Token
        
        Args:
            mac_address: 设备MAC地址
            
        Returns:
            tuple: (设备对象, Token字符串)
        """
        try:
            device = Device.objects.get(mac_address=mac_address)
            token = DeviceTokenAuthentication.create_token(device)
            return device, token.token
        except Device.DoesNotExist:
            return None, None
    
    @staticmethod
    def refresh_device_token(device: Device) -> str:
        """刷新设备Token
        
        Args:
            device: 设备对象
            
        Returns:
            str: 新的Token字符串
        """
        token = DeviceTokenAuthentication.refresh_token(device)
        return token.token


class DeviceHeartbeatService:
    """设备心跳服务"""
    
    @staticmethod
    def update_device_status(mac_address: str, is_online: bool = True, ip_address: str = None) -> None:
        """更新设备在线状态
        
        Args:
            mac_address: 设备MAC地址
            is_online: 是否在线，默认为True
            ip_address: 设备IP地址，可选
        """
        try:
            device = Device.objects.get(mac_address=mac_address)
            current_time = timezone.now()
            
            # 更新设备状态
            device.status = Device.STATUS_ONLINE if is_online else Device.STATUS_OFFLINE
            if is_online:
                device.last_online_time = current_time
                
            # 更新设备IP地址（如果提供）
            if ip_address and is_online:
                device.ip_address = ip_address
                
            device.save()
            
            # 记录状态变更日志
            if device.status != (Device.STATUS_ONLINE if is_online else Device.STATUS_OFFLINE):
                DeviceLog.objects.create(
                    device=device,
                    operation_type=1 if is_online else 2,
                    operation_result=1,
                    detail=f"设备{'上线' if is_online else '离线'}: {mac_address}"
                )
        except Device.DoesNotExist:
            # 设备不存在，忽略心跳
            pass
    
    @staticmethod
    @lru_cache(maxsize=1)
    def get_timeout_minutes() -> int:
        value = CommonConfig.objects.filter(
            config_key='device_heartbeat_timeout_minutes'
        ).values_list('config_value', flat=True).first()
        try:
            return int(value)
        except (TypeError, ValueError):
            return 30

    @staticmethod
    def check_device_status() -> None:
        """检查所有设备状态，将超时未收到心跳的设备标记为离线"""
        # 从缓存函数获取心跳超时时间
        timeout_minutes = DeviceHeartbeatService.get_timeout_minutes()
        timeout = timezone.now() - timedelta(minutes=timeout_minutes)
        logger.info(f"check_device_status threshold time: {timeout}")
        
        # 查找所有在线但超时未收到心跳的设备
        offline_devices = Device.objects.filter(
            status=Device.STATUS_ONLINE,  # 在线
            last_online_time__lt=timeout  # 最后在线时间早于超时时间
        )
        
        # 批量更新设备状态为离线
        for device in offline_devices:
            logger.info(f"Offline detected: id={device.id}, mac={device.mac_address}, last_online_time={device.last_online_time}")
            DeviceHeartbeatService.update_device_status(
                mac_address=device.mac_address,
                is_online=False
            )