from django.utils import timezone
from datetime import timedelta
from django.core.cache import cache
from django.db.models import Q
import logging

from .models import Device, DeviceLog, DeviceBinding
from .services import DeviceHeartbeatService

logger = logging.getLogger(__name__)

class DeviceMonitoringService:
    """设备状态监控服务"""
    
    ALERT_CACHE_KEY_PREFIX = 'device_alert_'
    ALERT_THRESHOLD = 3  # 连续离线次数阈值
    
    @staticmethod
    def check_device_status():
        """检查所有设备状态，处理异常情况"""
        # 获取心跳超时时间（5分钟）
        timeout = timezone.now() - timedelta(minutes=5)
        
        # 查找所有在线但超时未收到心跳的设备
        offline_devices = Device.objects.filter(
            status=1,  # 在线
            last_online_time__lt=timeout,  # 最后在线时间早于超时时间
            is_deleted=False
        )
        
        for device in offline_devices:
            # 更新设备状态为离线
            DeviceHeartbeatService.update_device_status(
                mac_address=device.mac_address,
                is_online=False
            )
            
            # 检查是否需要发送告警
            DeviceMonitoringService.check_and_send_alert(device)
    
    @staticmethod
    def check_and_send_alert(device):
        """检查并发送设备告警
        
        Args:
            device: 设备对象
        """
        cache_key = f"{DeviceMonitoringService.ALERT_CACHE_KEY_PREFIX}{device.mac_address}"
        offline_count = cache.get(cache_key, 0) + 1
        
        # 更新离线计数
        cache.set(cache_key, offline_count, timeout=3600)  # 1小时过期
        
        # 如果连续离线次数达到阈值，发送告警
        if offline_count >= DeviceMonitoringService.ALERT_THRESHOLD:
            DeviceMonitoringService.send_device_alert(device)
            # 重置计数
            cache.delete(cache_key)
    
    @staticmethod
    def send_device_alert(device):
        """发送设备告警
        
        Args:
            device: 设备对象
        """
        # 记录告警日志
        DeviceLog.objects.create(
            device=device,
            operation_type=5,  # 异常
            operation_result=0,  # 失败
            detail=f"设备异常告警: {device.mac_address} 连续离线超过阈值"
        )
        
        # 获取设备绑定的用户
        bindings = DeviceBinding.objects.filter(
            device=device,
            status=1,  # 绑定中
            is_deleted=False
        )
        
        # 发送告警通知
        for binding in bindings:
            user = binding.user
            # 记录告警消息
            alert_message = f"您的设备 {device.mac_address} 已连续离线超过{DeviceMonitoringService.ALERT_THRESHOLD}次，请检查设备状态"
            
            # 发送短信通知
            # try:
            #     from notifications.services import SMSService
            #     SMSService.send_device_alert(user.phone, alert_message)
            # except Exception as e:
            #     logger.error(f"Failed to send SMS alert to {user.phone}: {str(e)}")
            
            # 发送APP推送通知
            try:
                from notifications.services import PushService
                PushService.send_device_alert(user.id, {
                    'title': '设备离线告警',
                    'body': alert_message,
                    'device_mac': device.mac_address,
                    'alert_time': timezone.now().isoformat()
                })
            except Exception as e:
                logger.error(f"Failed to send push notification to user {user.id}: {str(e)}")
            
            # 记录告警日志
            logger.warning(
                f"Device alert sent to user {user.phone}: "
                f"Device {device.mac_address} is offline"
            )
    
    @staticmethod
    def reset_alert_count(mac_address):
        """重置设备告警计数
        
        Args:
            mac_address: 设备MAC地址
        """
        cache_key = f"{DeviceMonitoringService.ALERT_CACHE_KEY_PREFIX}{mac_address}"
        cache.delete(cache_key)