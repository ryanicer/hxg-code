from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from django.utils import timezone
from datetime import timedelta

from .models import Device, DeviceConfig, DeviceBinding, DeviceAuth, DeviceLog
from django.contrib.auth import get_user_model

UserParent = get_user_model()


class ConfigSyncAuthTestCase(TestCase):
    """config/sync 设备认证收敛用例（HXG-17）"""

    def setUp(self):
        self.user = UserParent.objects.create_user(phone='13800000001', password='password123')
        self.device = Device.objects.create(
            mac_address='00:11:22:33:44:55',
            firmware_version='1.0.0',
            status=1,
            ip_address='192.0.2.10',
        )
        self.config = DeviceConfig.objects.create(
            device=self.device,
            resolution='1080p',
            video_enabled=True,
        )
        self.binding = DeviceBinding.objects.create(
            device=self.device, user=self.user, bind_time=timezone.now(), status=1,
        )
        self.auth = DeviceAuth.objects.create(
            device=self.device,
            api_key='valid_api_key',
            expires_at=timezone.now() + timedelta(days=30),
            status=1,
        )
        # 第二台设备：跨设备 pk 用例
        self.other_device = Device.objects.create(
            mac_address='00:11:22:33:44:66',
            firmware_version='1.0.0',
            status=1,
            ip_address='192.0.2.11',
        )
        self.other_auth = DeviceAuth.objects.create(
            device=self.other_device,
            api_key='other_api_key',
            expires_at=timezone.now() + timedelta(days=30),
            status=1,
        )
        self.client = APIClient()

    def test_header_token_200(self):
        """规范形态 Authorization: Token → 200"""
        resp = self.client.post(
            reverse('device-config-sync', args=[self.device.id]),
            HTTP_AUTHORIZATION='Token valid_api_key',
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn('config', resp.data)
        self.assertIn('updatedAt', resp.data)

    def test_body_token_200_phase1_compat(self):
        """阶段 1：body token 过渡兼容 → 200"""
        resp = self.client.post(
            reverse('device-config-sync', args=[self.device.id]),
            {'token': 'valid_api_key'},
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn('config', resp.data)

    def test_wrong_token_401(self):
        """错误 token → 401 设备认证失败（契约不变）"""
        resp = self.client.post(
            reverse('device-config-sync', args=[self.device.id]),
            HTTP_AUTHORIZATION='Token wrong_key',
        )
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(resp.data['detail'], '设备认证失败')

    def test_missing_token_401(self):
        """无 token → 401 缺少认证令牌（HTTP 认证语义：无凭据即 401；固件恒带 token，不受影响）"""
        resp = self.client.post(reverse('device-config-sync', args=[self.device.id]))
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(resp.data['detail'], '缺少认证令牌')

    def test_cross_device_token_401(self):
        """A 设备 token 打 B 设备 pk → 401"""
        resp = self.client.post(
            reverse('device-config-sync', args=[self.other_device.id]),
            HTTP_AUTHORIZATION='Token valid_api_key',
        )
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_expired_token_401(self):
        """过期 DeviceAuth → 401"""
        self.auth.expires_at = timezone.now() - timedelta(days=1)
        self.auth.save()
        resp = self.client.post(
            reverse('device-config-sync', args=[self.device.id]),
            HTTP_AUTHORIZATION='Token valid_api_key',
        )
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_deleted_device_token_401(self):
        """设备软删后 token → 401（device__is_deleted=False 过滤）"""
        self.device.is_deleted = True
        self.device.save()
        resp = self.client.post(
            reverse('device-config-sync', args=[self.device.id]),
            HTTP_AUTHORIZATION='Token valid_api_key',
        )
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)


class UnbindRevokesDeviceAuthTestCase(TestCase):
    """解绑即吊销 DeviceAuth（HXG-17 / D5）"""

    def setUp(self):
        self.user = UserParent.objects.create_user(phone='13800000002', password='password123')
        self.device = Device.objects.create(
            mac_address='00:11:22:33:44:77',
            firmware_version='1.0.0',
            status=1,
            ip_address='192.0.2.20',
        )
        DeviceConfig.objects.create(device=self.device, resolution='720p')
        self.binding = DeviceBinding.objects.create(
            device=self.device, user=self.user, bind_time=timezone.now(), status=1,
        )
        self.auth = DeviceAuth.objects.create(
            device=self.device,
            api_key='unbind_test_key',
            expires_at=timezone.now() + timedelta(days=30),
            status=1,
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_unbind_revokes_device_auth(self):
        resp = self.client.post(reverse('device-unbind', args=[self.device.id]))
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.auth.refresh_from_db()
        self.assertEqual(self.auth.status, 0)
        # 吊销后旧 token 不能再拉配置
        resp2 = APIClient().post(
            reverse('device-config-sync', args=[self.device.id]),
            HTTP_AUTHORIZATION='Token unbind_test_key',
        )
        self.assertEqual(resp2.status_code, status.HTTP_401_UNAUTHORIZED)


class UploadLogsUnifiedAuthTestCase(TestCase):
    """upload_logs 走统一 DeviceAuth 校验（HXG-17）"""

    def setUp(self):
        self.device = Device.objects.create(
            mac_address='00:11:22:33:44:88',
            firmware_version='1.0.0',
            status=1,
            ip_address='192.0.2.30',
        )
        self.auth = DeviceAuth.objects.create(
            device=self.device,
            api_key='upload_test_key',
            expires_at=timezone.now() + timedelta(days=30),
            status=1,
        )
        self.client = APIClient()

    def test_header_token_200(self):
        resp = self.client.post(
            reverse('device-upload-logs'),
            data={'mac_address': '00:11:22:33:44:88', 'logLevel': 1, 'detail': 'hello'},
            HTTP_AUTHORIZATION='Token upload_test_key',
            format='json',
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.json()['code'], 200)

    def test_wrong_token_401(self):
        resp = self.client.post(
            reverse('device-upload-logs'),
            data={'mac_address': '00:11:22:33:44:88', 'logLevel': 1, 'detail': 'hello'},
            HTTP_AUTHORIZATION='Token wrong_key',
            format='json',
        )
        self.assertEqual(resp.status_code, 401)
        self.assertEqual(resp.json()['message'], '设备认证失败')


class MediaServeDebugGateTestCase(TestCase):
    """/media/ 无条件 serve 已移除，仅 DEBUG 注册（HXG-17）"""

    def test_media_not_served_when_debug_off(self):
        from hxg_backend import urls as hxg_urls
        with self.settings(DEBUG=False):
            patterns = [
                str(getattr(p.pattern, 'regex', p.pattern))
                for p in hxg_urls.urlpatterns
            ]
            self.assertFalse(any('media' in p for p in patterns))
