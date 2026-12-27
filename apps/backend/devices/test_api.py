from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth import get_user_model
import json
from unittest.mock import patch

from .models import Device, DeviceConfig, DeviceBinding, DeviceBindingToken, DeviceLog, DeviceAuth

UserParent = get_user_model()

class DeviceAPITestCase(TestCase):
    """设备API测试用例"""
    
    def setUp(self):
        """测试前准备"""
        # 创建测试用户
        self.user = UserParent.objects.create_user(
            phone='13800000002',
            password='password123'
        )
        
        # 创建测试设备
        self.device = Device.objects.create(
            mac_address='00:11:22:33:44:66',
            firmware_version='1.0.0',
            status=1  # 在线状态
        )
        
        # 创建设备配置
        self.config = DeviceConfig.objects.create(
            device=self.device,
            resolution='1080p',
            capture_interval=60,
            sleep_time='22:00-06:00',
            log_enabled=True,
            auto_upgrade=True
        )
        
        # 创建设备绑定
        self.binding = DeviceBinding.objects.create(
            device=self.device,
            user=self.user,
            bind_time=timezone.now() - timedelta(seconds=1),
            status=1,  # 绑定中
            binding_method='QR'
        )
        
        # 创建API客户端并登录
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        
    def test_get_device_list(self):
        """测试获取设备列表"""
        url = reverse('device-list')
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['mac_address'], self.device.mac_address)
        
    def test_get_device_config(self):
        """测试获取设备配置"""
        url = reverse('device-config', args=[self.device.id])
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['resolution'], self.config.resolution)
        self.assertEqual(response.data['capture_interval'], self.config.capture_interval)
        
    def test_update_device_config(self):
        """测试更新设备配置"""
        url = reverse('device-update-config', args=[self.device.id])
        data = {
            'resolution': '720p',
            'capture_interval': 30
        }
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # 验证配置已更新
        self.config.refresh_from_db()
        self.assertEqual(self.config.resolution, '720p')
        self.assertEqual(self.config.capture_interval, 30)
        
    def test_unbind_device(self):
        """测试解绑设备"""
        url = reverse('device-unbind', args=[self.device.id])
        response = self.client.post(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # 验证绑定状态已更新
        self.binding.refresh_from_db()
        self.assertEqual(self.binding.status, 0)  # 已解绑
        self.assertIsNotNone(self.binding.unbind_time)
        
    def test_generate_qr_network_code(self):
        """测试生成二维码配网码"""
        url = reverse('device-generate-qr-network-code')
        data = {
            'wifi_ssid': 'Test_WiFi',
            'wifi_password': 'password123'
        }
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('qr_code', response.data)
        self.assertIn('token', response.data)
        self.assertIn('expires_at', response.data)
        
    def test_check_binding_status_success(self):
        """测试检查设备绑定状态成功"""
        # 创建测试令牌
        token = DeviceBindingToken.objects.create(
            token='test_token',
            user=self.user,
            expires_at=timezone.now() + timedelta(minutes=30),
            status=0  # 已使用
        )
        
        url = reverse('device-check-binding-status')
        response = self.client.get(f"{url}?token={token.token}")
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'pending')
        self.assertIn('message', response.data)
        
    def test_check_binding_status_not_found(self):
        """测试检查设备绑定状态未找到"""
        url = reverse('device-check-binding-status')
        response = self.client.get(f"{url}?token=invalid_token")
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(response.data['status'], 'invalid')


class DeviceRegistrationAPITestCase(TestCase):
    """设备注册API测试用例"""
    
    def setUp(self):
        """测试前准备"""
        # 创建测试用户
        self.user = UserParent.objects.create_user(
            phone='13800000001',
            password='password123'
        )
        
        # 创建有效的设备绑定令牌
        self.token = DeviceBindingToken.objects.create(
            token='test_token',
            user=self.user,
            expires_at=timezone.now() + timedelta(days=30),
            status=1  # 有效状态
        )
        
        # 创建API客户端
        self.client = APIClient()
        
    def test_device_registration_success(self):
        """测试设备注册成功"""
        url = reverse('device-register-list')
        data = {
            'mac_address': '00:11:22:33:44:55',
            'firmware_version': '1.0.0',
            'token': self.token.token
        }
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('device_id', response.data)
        
        # 验证设备已创建
        device_id = response.data['device_id']
        device = Device.objects.get(id=device_id)
        self.assertEqual(device.mac_address, data['mac_address'])
        
        # 验证设备已绑定到用户
        binding = DeviceBinding.objects.get(device=device, user=self.user)
        self.assertEqual(binding.status, 1)  # 绑定中状态
        
        # 验证令牌已标记为已使用
        self.token.refresh_from_db()
        self.assertEqual(self.token.status, 0)  # 已使用状态
        
    def test_device_registration_invalid_token(self):
        """测试设备注册无效令牌"""
        url = reverse('device-register-list')
        data = {
            'mac_address': '00:11:22:33:44:55',
            'firmware_version': '1.0.0',
            'token': 'invalid_token'
        }
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('token', response.data)
        
    def test_device_registration_expired_token(self):
        """测试设备注册过期令牌"""
        # 创建过期令牌
        expired_token = DeviceBindingToken.objects.create(
            token='expired_token',
            user=self.user,
            expires_at=timezone.now() - timedelta(minutes=1),
            status=1  # 有效状态
        )
        
        url = reverse('device-register-list')
        data = {
            'mac_address': '00:11:22:33:44:55',
            'firmware_version': '1.0.0',
            'token': expired_token.token
        }
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('token', response.data)  # 确保错误信息包含token字段


class DeviceHeartbeatAPITestCase(TestCase):
    """设备心跳API测试用例"""
    
    def setUp(self):
        """测试前准备"""
        # 创建测试用户
        self.user = UserParent.objects.create_user(
            phone='13800000000',
            password='password123'
        )
        
        # 创建测试设备
        self.device = Device.objects.create(
            mac_address='00:11:22:33:44:55',
            firmware_version='1.0.0',
            status=0  # 离线状态
        )
        
        # 创建设备认证（API key）
        self.token = DeviceAuth.objects.create(
            device=self.device,
            api_key='test_token',
            expires_at=timezone.now() + timedelta(days=30),
            status=1
        )
        
        # 创建API客户端
        self.client = APIClient()
        
    def test_device_heartbeat_success(self):
        """测试设备心跳成功"""
        url = reverse('device-heartbeat')
        data = {
            'mac_address': self.device.mac_address,
            'token': self.token.api_key
        }
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        response_data = response.json()
        self.assertEqual(response_data['code'], 200)
        self.assertEqual(response_data['message'], '心跳更新成功')
        
        # 验证设备状态已更新
        self.device.refresh_from_db()
        self.assertEqual(self.device.status, 1)  # 在线状态
        
    def test_device_heartbeat_invalid_device(self):
        """测试设备心跳无效设备"""
        url = reverse('device-heartbeat')
        data = {
            'mac_address': 'invalid_mac',
            'token': self.token.api_key
        }
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        response_data = response.json()
        self.assertEqual(response_data['code'], 401)
        self.assertEqual(response_data['message'], '设备认证失败')
        
    def test_device_heartbeat_invalid_token(self):
        """测试设备心跳无效令牌"""
        url = reverse('device-heartbeat')
        data = {
            'mac_address': self.device.mac_address,
            'token': 'invalid_token'
        }
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        response_data = response.json()
        self.assertEqual(response_data['code'], 401)
        self.assertEqual(response_data['message'], '设备认证失败')
        
    def test_device_heartbeat_missing_params(self):
        """测试设备心跳缺少参数"""
        url = reverse('device-heartbeat')
        data = {
            'mac_address': self.device.mac_address
            # 缺少token参数
        }
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        response_data = response.json()
        self.assertEqual(response_data['code'], 400)
        self.assertEqual(response_data['message'], '缺少必要参数')


class UploadLogsAPITestCase(TestCase):
    """设备日志上传接口测试用例"""

    def setUp(self):
        """测试前准备"""
        self.device = Device.objects.create(
            mac_address='00:11:22:33:44:55',
            firmware_version='1.0.0',
            status=1
        )
        self.auth = DeviceAuth.objects.create(
            device=self.device,
            api_key='valid_api_key',
            expires_at=timezone.now() + timedelta(days=30),
            status=1
        )
        self.client = APIClient()

    def test_upload_logs_mac_mismatch_returns_401(self):
        """token 有效但 MAC 不匹配返回 401"""
        url = reverse('device-upload-logs')
        data = {
            'mac_address': 'AA:BB:CC:DD:EE:FF',
            'token': self.auth.api_key,
            'logLevel': 1,
            'detail': 'test log'
        }
        response = self.client.post(url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        response_data = response.json()
        self.assertEqual(response_data['code'], 401)
        self.assertEqual(response_data['message'], '设备认证失败')
