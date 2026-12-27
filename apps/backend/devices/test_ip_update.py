from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from django.utils import timezone
from datetime import timedelta
import json

from .models import Device, DeviceBindingToken
from .heartbeat import device_heartbeat
from django.contrib.auth import get_user_model

UserParent = get_user_model()

class DeviceIPUpdateTestCase(TestCase):
    """设备IP地址更新测试用例"""
    
    def setUp(self):
        """测试前准备"""
        # 创建测试用户
        self.user = UserParent.objects.create_user(
            phone='13800138004',
            password='password123'
        )
        
        # 创建测试设备
        self.device = Device.objects.create(
            mac_address='00:11:22:33:44:55',
            firmware_version='1.0.0',
            status=0,  # 离线状态
            ip_address=''  # 初始IP为空
        )
        
        # 创建设备令牌
        self.token = DeviceBindingToken.objects.create(
            token='test_token_123',
            device=self.device,
            expires_at=timezone.now() + timedelta(days=1),
            status=0,  # 已使用状态，而不是有效状态
            user=self.user  # 添加用户关联
        )
        
        # 创建API客户端
        self.client = APIClient()
    
    def test_heartbeat_updates_ip_address(self):
        """测试心跳更新IP地址"""
        url = reverse('device-heartbeat')
        data = {
            'mac_address': self.device.mac_address,
            'token': self.token.token,
            'firmware_version': '1.0.0',
            'ip_address': '192.168.1.123',
            'status': 1
        }
        
        response = self.client.post(url, data, format='json')
        
        # 检查响应状态码
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # 刷新设备对象
        self.device.refresh_from_db()
        
        # 检查IP地址是否已更新
        self.assertEqual(self.device.ip_address, '192.168.1.123')
        
        # 检查设备状态是否已更新
        self.assertEqual(self.device.status, 1)
    
    def test_heartbeat_without_ip_address(self):
        """测试不带IP地址的心跳"""
        url = reverse('device-heartbeat')
        data = {
            'mac_address': self.device.mac_address,
            'token': self.token.token,
            'firmware_version': '1.0.0',
            'status': 1
        }
        
        response = self.client.post(url, data, format='json')
        
        # 检查响应状态码
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # 刷新设备对象
        self.device.refresh_from_db()
        
        # 检查IP地址是否保持不变
        self.assertEqual(self.device.ip_address, '')
        
        # 检查设备状态是否已更新
        self.assertEqual(self.device.status, 1)
    
    def test_heartbeat_empty_ip_address(self):
        """测试空IP地址的心跳"""
        # 先设置一个IP地址
        self.device.ip_address = '192.168.1.100'
        self.device.save()
        
        url = reverse('device-heartbeat')
        data = {
            'mac_address': self.device.mac_address,
            'token': self.token.token,
            'firmware_version': '1.0.0',
            'ip_address': '',  # 空IP地址
            'status': 1
        }
        
        response = self.client.post(url, data, format='json')
        
        # 检查响应状态码
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # 刷新设备对象
        self.device.refresh_from_db()
        
        # 检查IP地址是否保持不变（不应被空值覆盖）
        self.assertEqual(self.device.ip_address, '192.168.1.100')
    
    def test_heartbeat_invalid_ip_address(self):
        """测试无效IP地址的心跳"""
        url = reverse('device-heartbeat')
        data = {
            'mac_address': self.device.mac_address,
            'token': self.token.token,
            'firmware_version': '1.0.0',
            'ip_address': 'invalid_ip',  # 无效IP地址
            'status': 1
        }
        
        response = self.client.post(url, data, format='json')
        
        # 检查响应状态码（应该仍然成功）
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # 刷新设备对象
        self.device.refresh_from_db()
        
        # 检查IP地址是否已更新（当前实现会接受任何IP地址）
        self.assertEqual(self.device.ip_address, 'invalid_ip')
