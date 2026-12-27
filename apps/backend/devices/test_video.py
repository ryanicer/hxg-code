from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from django.utils import timezone
from django.contrib.auth import get_user_model
import json

from .models import Device, DeviceConfig, DeviceBinding, DeviceLog

UserParent = get_user_model()

class DeviceVideoStreamTestCase(TestCase):
    """设备视频流测试用例"""
    
    def setUp(self):
        """测试前准备"""
        # 创建测试用户
        self.user = UserParent.objects.create_user(
            phone='13800000003',
            password='password123'
        )
        
        # 创建测试设备
        self.device = Device.objects.create(
            mac_address='00:11:22:33:44:77',
            firmware_version='1.0.0',
            status=1,  # 在线状态
            ip_address='192.0.2.100'  # 设置IP地址
        )
        
        # 创建设备配置（启用视频功能）
        self.config = DeviceConfig.objects.create(
            device=self.device,
            resolution='1080p',
            capture_interval=60,
            sleep_time='22:00-06:00',
            log_enabled=True,
            auto_upgrade=True,
            video_enabled=True,
            video_resolution='640x480'
        )
        
        # 创建设备绑定
        self.binding = DeviceBinding.objects.create(
            device=self.device,
            user=self.user,
            bind_time=timezone.now(),
            status=1,  # 绑定中
            binding_method='WEB'
        )
        
        # 创建离线设备
        self.offline_device = Device.objects.create(
            mac_address='00:11:22:33:44:88',
            firmware_version='1.0.0',
            status=0,  # 离线状态
            ip_address='192.0.2.101'
        )
        
        # 创建离线设备配置
        self.offline_config = DeviceConfig.objects.create(
            device=self.offline_device,
            video_enabled=True,
            video_resolution='640x480'
        )
        
        # 创建离线设备绑定
        self.offline_binding = DeviceBinding.objects.create(
            device=self.offline_device,
            user=self.user,
            bind_time=timezone.now(),
            status=1,
            binding_method='WEB'
        )
        
        # 创建禁用视频的设备
        self.disabled_video_device = Device.objects.create(
            mac_address='00:11:22:33:44:99',
            firmware_version='1.0.0',
            status=1,  # 在线状态
            ip_address='192.0.2.102'
        )
        
        # 创建禁用视频的设备配置
        self.disabled_video_config = DeviceConfig.objects.create(
            device=self.disabled_video_device,
            video_enabled=False,
            video_resolution='640x480'
        )
        
        # 创建禁用视频的设备绑定
        self.disabled_video_binding = DeviceBinding.objects.create(
            device=self.disabled_video_device,
            user=self.user,
            bind_time=timezone.now(),
            status=1,
            binding_method='WEB'
        )
        
        # 创建API客户端
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
    
    def test_get_video_stream_url_success(self):
        """测试成功获取视频流URL"""
        url = reverse('device-video-stream', args=[self.device.id])
        response = self.client.get(url)
        
        # 检查响应状态码
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # 检查响应内容（当前契约返回后端代理流地址，避免小程序直连局域网 IP）
        self.assertIn('video_url', response.data)
        self.assertEqual(
            response.data['video_url'],
            f"http://testserver{reverse('device-stream-proxy', args=[self.device.id])}"
        )
        self.assertEqual(response.data['resolution'], '640x480')
        
        # 检查是否创建了日志
        log = DeviceLog.objects.filter(
            device=self.device,
            operation_type=4,  # 视频访问
            operation_result=1  # 成功
        ).first()
        
        self.assertIsNotNone(log)
        self.assertIn(self.user.phone, log.detail)
    
    def test_get_video_stream_url_offline_device(self):
        """测试离线设备获取视频流URL"""
        url = reverse('device-video-stream', args=[self.offline_device.id])
        response = self.client.get(url)
        
        # 检查响应状态码
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        
        # 检查响应内容
        self.assertIn('detail', response.data)
        self.assertIn('设备离线', response.data['detail'])
    
    def test_get_video_stream_url_disabled_video(self):
        """测试禁用视频的设备获取视频流URL"""
        url = reverse('device-video-stream', args=[self.disabled_video_device.id])
        response = self.client.get(url)
        
        # 检查响应状态码
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        
        # 检查响应内容
        self.assertIn('detail', response.data)
        self.assertIn('未启用视频功能', response.data['detail'])
    
    def test_get_video_stream_url_unauthenticated(self):
        """测试未认证用户获取视频流URL"""
        # 创建未认证客户端
        client = APIClient()
        
        url = reverse('device-video-stream', args=[self.device.id])
        response = client.get(url)
        
        # 检查响应状态码
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
