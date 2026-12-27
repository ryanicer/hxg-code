from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from django.utils import timezone
from datetime import timedelta
import json

from .models import Device, DeviceAuth
from .heartbeat import device_heartbeat
from django.contrib.auth import get_user_model

UserParent = get_user_model()

class DeviceIPUpdateTestCase(TestCase):
    """设备IP地址更新测试用例"""
    
    def setUp(self):
        """测试前准备"""
        # 创建测试用户
        self.user = UserParent.objects.create_user(
            phone='13800000004',
            password='password123'
        )
        
        # 创建测试设备
        self.device = Device.objects.create(
            mac_address='00:11:22:33:44:55',
            firmware_version='1.0.0',
            status=0,  # 离线状态
            ip_address=''  # 初始IP为空
        )
        
        # 创建设备认证（API key）
        self.token = DeviceAuth.objects.create(
            device=self.device,
            api_key='test_token_123',
            expires_at=timezone.now() + timedelta(days=1),
            status=1
        )
        
        # 创建API客户端
        self.client = APIClient()
    
    def test_heartbeat_updates_ip_address(self):
        """测试心跳更新IP地址"""
        url = reverse('device-heartbeat')
        data = {
            'mac_address': self.device.mac_address,
            'token': self.token.api_key,
            'firmware_version': '1.0.0',
            'ip_address': '192.0.2.123',
            'status': 1
        }
        
        response = self.client.post(url, data, format='json')
        
        # 检查响应状态码
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # 刷新设备对象
        self.device.refresh_from_db()
        
        # 检查IP地址是否已更新
        self.assertEqual(self.device.ip_address, '192.0.2.123')
        
        # 检查设备状态是否已更新
        self.assertEqual(self.device.status, 1)
    
    def test_heartbeat_without_ip_address(self):
        """测试不带IP地址的心跳"""
        url = reverse('device-heartbeat')
        data = {
            'mac_address': self.device.mac_address,
            'token': self.token.api_key,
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
        self.device.ip_address = '192.0.2.100'
        self.device.save()
        
        url = reverse('device-heartbeat')
        data = {
            'mac_address': self.device.mac_address,
            'token': self.token.api_key,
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
        self.assertEqual(self.device.ip_address, '192.0.2.100')
    
    def test_heartbeat_invalid_ip_address(self):
        """测试无效IP地址的心跳"""
        self.device.ip_address = '192.0.2.100'
        self.device.save()

        url = reverse('device-heartbeat')
        data = {
            'mac_address': self.device.mac_address,
            'token': self.token.api_key,
            'firmware_version': '1.0.0',
            'ip_address': 'invalid_ip',  # 无效IP地址
            'status': 1
        }
        
        response = self.client.post(url, data, format='json')
        
        # 非法IP应被拒绝
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        response_data = response.json()
        self.assertEqual(response_data['code'], 400)
        self.assertEqual(response_data['message'], '无效的IP地址')
        
        # 刷新设备对象
        self.device.refresh_from_db()
        
        # 原有合法IP地址不得被覆盖
        self.assertEqual(self.device.ip_address, '192.0.2.100')
