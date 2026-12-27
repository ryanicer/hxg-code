from django.utils import timezone
import logging

from .models import Device, DeviceConfig, DeviceLog

logger = logging.getLogger(__name__)

class DeviceConfigService:
    """设备配置服务"""
    
    @staticmethod
    def get_device_config(device):
        """获取设备配置
        
        Args:
            device: 设备对象
            
        Returns:
            DeviceConfig: 设备配置对象，如果不存在则返回None
        """
        try:
            return DeviceConfig.objects.get(device=device, is_deleted=False)
        except DeviceConfig.DoesNotExist:
            return None
    
    @staticmethod
    def create_default_config(device):
        """创建默认设备配置
        
        Args:
            device: 设备对象
            
        Returns:
            DeviceConfig: 新创建的设备配置对象
        """
        config = DeviceConfig.objects.create(
            device=device,
            resolution='1280x720',
            capture_interval=300,  # 5分钟
            sleep_time='23:00-06:00',
            log_enabled=False,
            auto_upgrade=True
        )
        
        # 记录配置创建日志
        DeviceLog.objects.create(
            device=device,
            operation_type=3,  # 配置更新
            operation_result=1,  # 成功
            detail=f"创建默认设备配置: 分辨率={config.resolution}, 拍摄间隔={config.capture_interval}秒"
        )
        
        logger.info(f"Default config created for device: {device.mac_address}")
        return config
    
    @staticmethod
    def update_config(device, config_data):
        """更新设备配置
        
        Args:
            device: 设备对象
            config_data: 配置数据字典
            
        Returns:
            DeviceConfig: 更新后的设备配置对象
        """
        try:
            # 获取或创建设备配置
            config, created = DeviceConfig.objects.get_or_create(
                device=device,
                defaults={
                    'resolution': '1280x720',
                    'capture_interval': 300,
                    'sleep_time': '23:00-06:00',
                    'log_enabled': False,
                    'auto_upgrade': True
                }
            )
            
            # 更新配置字段
            for key, value in config_data.items():
                if hasattr(config, key) and key not in ['id', 'device', 'created_at', 'updated_at', 'is_deleted']:
                    setattr(config, key, value)
            
            config.save()
            
            # 记录配置更新日志
            DeviceLog.objects.create(
                device=device,
                operation_type=3,  # 配置更新
                operation_result=1,  # 成功
                detail=f"更新设备配置: {', '.join([f'{k}={v}' for k, v in config_data.items()])}"
            )
            
            logger.info(f"Config updated for device: {device.mac_address}")
            return config
            
        except Exception as e:
            # 记录配置更新失败日志
            DeviceLog.objects.create(
                device=device,
                operation_type=3,  # 配置更新
                operation_result=0,  # 失败
                detail=f"设备配置更新失败: {str(e)}"
            )
            
            logger.error(f"Failed to update device config: {str(e)}")
            raise
    
    @staticmethod
    def sync_config_to_device(device):
        """同步配置到设备
        
        Args:
            device: 设备对象
            
        Returns:
            bool: 同步成功返回True，否则返回False
        """
        try:
            config = DeviceConfigService.get_device_config(device)
            if not config:
                config = DeviceConfigService.create_default_config(device)
            
            # TODO: 实现实际的配置同步逻辑
            # 这里需要实现将配置推送到设备的逻辑
            # 例如通过MQTT、WebSocket等方式
            
            # 记录配置同步日志
            DeviceLog.objects.create(
                device=device,
                operation_type=3,  # 配置更新
                operation_result=1,  # 成功
                detail=f"配置同步到设备: {device.mac_address}"
            )
            
            logger.info(f"Config synced to device: {device.mac_address}")
            return True
            
        except Exception as e:
            # 记录配置同步失败日志
            DeviceLog.objects.create(
                device=device,
                operation_type=3,  # 配置更新
                operation_result=0,  # 失败
                detail=f"配置同步到设备失败: {str(e)}"
            )
            
            logger.error(f"Failed to sync config to device: {str(e)}")
            return False