from django.test import TestCase
from django.utils import timezone
from datetime import timedelta

from .models import Device, DeviceConfig
from .config_service import DeviceConfigService

class DeviceConfigTestCase(TestCase):
    """设备配置测试用例"""
    
    def setUp(self):
        """测试前准备"""
        self.device = Device.objects.create(
            mac_address='00:11:22:33:44:55',
            firmware_version='1.0.0',
            device_name='测试设备'
        )
        
    def test_create_default_config(self):
        """测试创建默认配置"""
        config = DeviceConfigService.create_default_config(self.device)
        
        self.assertIsNotNone(config)
        self.assertEqual(config.device, self.device)
        self.assertEqual(config.resolution, '1280x720')
        self.assertEqual(config.capture_interval, 300)
        self.assertEqual(config.sleep_time, '23:00-06:00')
        self.assertFalse(config.log_enabled)
        self.assertTrue(config.auto_upgrade)
        
    def test_get_device_config(self):
        """测试获取设备配置"""
        # 创建配置
        DeviceConfig.objects.create(
            device=self.device,
            resolution='640x480',
            capture_interval=600,
            sleep_time='22:00-07:00',
            log_enabled=True,
            auto_upgrade=False
        )
        
        # 获取配置
        config = DeviceConfigService.get_device_config(self.device)
        
        self.assertIsNotNone(config)
        self.assertEqual(config.resolution, '640x480')
        self.assertEqual(config.capture_interval, 600)
        self.assertEqual(config.sleep_time, '22:00-07:00')
        self.assertTrue(config.log_enabled)
        self.assertFalse(config.auto_upgrade)
        
    def test_update_config(self):
        """测试更新设备配置"""
        # 创建默认配置
        config = DeviceConfigService.create_default_config(self.device)
        
        # 更新配置
        update_data = {
            'resolution': '640x480',
            'capture_interval': 600,
            'log_enabled': True
        }
        
        updated_config = DeviceConfigService.update_config(self.device, update_data)
        
        self.assertEqual(updated_config.resolution, '640x480')
        self.assertEqual(updated_config.capture_interval, 600)
        self.assertTrue(updated_config.log_enabled)
        # 未更新的字段应保持原值
        self.assertEqual(updated_config.sleep_time, '23:00-06:00')
        self.assertTrue(updated_config.auto_upgrade)
        
    def test_update_nonexistent_config(self):
        """测试更新不存在的配置"""
        # 直接更新配置，应该自动创建
        update_data = {
            'resolution': '640x480',
            'capture_interval': 600
        }
        
        config = DeviceConfigService.update_config(self.device, update_data)
        
        self.assertIsNotNone(config)
        self.assertEqual(config.resolution, '640x480')
        self.assertEqual(config.capture_interval, 600)
        
    def test_invalid_config_update(self):
        """测试无效的配置更新"""
        # 创建默认配置
        config = DeviceConfigService.create_default_config(self.device)
        
        # 尝试更新不存在的字段
        update_data = {
            'nonexistent_field': 'value',
            'resolution': '640x480'
        }
        
        updated_config = DeviceConfigService.update_config(self.device, update_data)
        
        # 有效字段应该更新成功
        self.assertEqual(updated_config.resolution, '640x480')
        # 无效字段应该被忽略，不会引发异常
