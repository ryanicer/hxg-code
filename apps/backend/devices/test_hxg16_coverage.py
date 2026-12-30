from django.test import TestCase
from django.urls import reverse, resolve
from rest_framework.test import APIClient
from rest_framework import status
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth import get_user_model

from .models import Device, DeviceAuth, DeviceBinding, DeviceBindingToken, DeviceLog

UserParent = get_user_model()


class DeviceHeartbeatIPValidationTestCase(TestCase):
    """HXG-28/HXG-16：heartbeat IP 校验拒绝整数写法（绕过修复）"""

    def setUp(self):
        self.user = UserParent.objects.create_user(
            phone='13800000020',
            password='password123'
        )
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

    def _heartbeat(self, ip_address, mac='00:11:22:33:44:55'):
        url = reverse('device-heartbeat')
        data = {
            'mac_address': mac,
            'token': self.auth.api_key,
        }
        if ip_address is not None:
            data['ip_address'] = ip_address
        return self.client.post(url, data, format='json')

    def test_integer_ip_notation_rejected(self):
        """十进制整数写法 IP（3232235777）被拒——修复前 IPv4Address 会接受"""
        response = self._heartbeat('3232235777')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.json()['code'], 400)
        self.assertEqual(response.json()['message'], '无效的IP地址')
        self.device.refresh_from_db()
        self.assertEqual(self.device.ip_address, None)

    def test_hex_ip_notation_rejected(self):
        """十六进制写法 IP（0xC0A80101）被拒"""
        response = self._heartbeat('0xC0A80101')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.json()['message'], '无效的IP地址')

    def test_octal_ip_notation_rejected(self):
        """八进制写法 IP（0300.0250.01.01）被拒"""
        response = self._heartbeat('0300.0250.01.01')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.json()['message'], '无效的IP地址')

    def test_valid_dotted_quad_ip_accepted(self):
        """合法点分十进制 IP 正常接受并落库"""
        response = self._heartbeat('192.168.1.100')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.device.refresh_from_db()
        self.assertEqual(self.device.ip_address, '192.168.1.100')

    def test_octet_out_of_range_rejected(self):
        """八段超界（999.1.1.1）被拒"""
        response = self._heartbeat('999.1.1.1')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.json()['message'], '无效的IP地址')

    def test_garbage_ip_rejected(self):
        """乱字符串被拒"""
        response = self._heartbeat('not-an-ip')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.json()['message'], '无效的IP地址')


class CheckBindingStatusBranchTestCase(TestCase):
    """HXG-16：check_binding_status 分支覆盖（success/waiting/expired/pending＋bind_time__gte 边界）"""

    def setUp(self):
        self.user = UserParent.objects.create_user(
            phone='13800000021',
            password='password123'
        )
        self.device = Device.objects.create(
            mac_address='00:11:22:33:44:66',
            firmware_version='1.0.0',
            status=1
        )
        self.client = APIClient()
        # check_binding_status 位于 IsAuthenticated 的 DeviceViewSet 上
        self.client.force_authenticate(user=self.user)

    def _get(self, token_str):
        url = reverse('device-check-binding-status')
        return self.client.get(f"{url}?token={token_str}")

    def test_success_branch_with_binding(self):
        """status=0（已使用）＋存在令牌创建后的绑定记录 → success"""
        token = DeviceBindingToken.objects.create(
            token='used_token',
            user=self.user,
            expires_at=timezone.now() + timedelta(minutes=30),
            status=0
        )
        DeviceBinding.objects.create(
            device=self.device,
            user=self.user,
            bind_time=token.created_at + timedelta(seconds=1),
            status=1,
            binding_method='WEB',
            is_deleted=False
        )
        response = self._get('used_token')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'success')
        self.assertIn('device', response.data)

    def test_pending_branch_binding_before_token_created(self):
        """status=0 但绑定记录早于令牌创建（bind_time__gte 边界外）→ pending"""
        token = DeviceBindingToken.objects.create(
            token='used_token_late',
            user=self.user,
            expires_at=timezone.now() + timedelta(minutes=30),
            status=0
        )
        DeviceBinding.objects.create(
            device=self.device,
            user=self.user,
            bind_time=token.created_at - timedelta(minutes=5),
            status=1,
            binding_method='WEB',
            is_deleted=False
        )
        response = self._get('used_token_late')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'pending')

    def test_pending_branch_no_binding(self):
        """status=0 但无绑定记录 → pending"""
        DeviceBindingToken.objects.create(
            token='used_token_none',
            user=self.user,
            expires_at=timezone.now() + timedelta(minutes=30),
            status=0
        )
        response = self._get('used_token_none')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'pending')

    def test_waiting_branch_valid_not_expired(self):
        """status=1（有效）未过期 → waiting"""
        DeviceBindingToken.objects.create(
            token='valid_token',
            user=self.user,
            expires_at=timezone.now() + timedelta(minutes=30),
            status=1
        )
        response = self._get('valid_token')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'waiting')
        self.assertIn('expires_at', response.data)

    def test_expired_branch_valid_but_expired(self):
        """status=1（有效）但已过期 → expired（并标记令牌）"""
        token = DeviceBindingToken.objects.create(
            token='valid_expired_token',
            user=self.user,
            expires_at=timezone.now() - timedelta(minutes=5),
            status=1
        )
        response = self._get('valid_expired_token')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'expired')
        token.refresh_from_db()
        self.assertEqual(token.status, 2)

    def test_expired_branch_status_2(self):
        """status=2（已过期）→ expired"""
        DeviceBindingToken.objects.create(
            token='expired_token',
            user=self.user,
            expires_at=timezone.now() + timedelta(minutes=30),
            status=2
        )
        response = self._get('expired_token')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'expired')

    def test_invalid_token(self):
        """无效令牌 → invalid 404"""
        response = self._get('no_such_token')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(response.data['status'], 'invalid')

    def test_missing_token_param(self):
        """缺 token 参数 → 400"""
        url = reverse('device-check-binding-status')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class DeviceRouteNarrowingTestCase(TestCase):
    """HXG-16：路由收窄——非 router 路由不被空前缀 detail 吞掉；非数字 pk 拒绝"""

    def setUp(self):
        self.user = UserParent.objects.create_user(
            phone='13800000022',
            password='password123'
        )
        self.device = Device.objects.create(
            mac_address='00:11:22:33:44:77',
            firmware_version='1.0.0',
            status=1
        )
        self.auth = DeviceAuth.objects.create(
            device=self.device,
            api_key='valid_api_key',
            expires_at=timezone.now() + timedelta(days=30),
            status=1
        )
        # DeviceViewSet.get_queryset 按用户绑定过滤——补绑定使设备对当前用户可见
        DeviceBinding.objects.create(
            device=self.device,
            user=self.user,
            bind_time=timezone.now(),
            status=1,
            binding_method='WEB',
            is_deleted=False
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_heartbeat_not_shadowed_by_router_detail(self):
        """heartbeat 端点不被 DeviceViewSet detail 路由吞掉（路由前置修复）"""
        url = reverse('device-heartbeat')
        response = self.client.post(url, {
            'mac_address': self.device.mac_address,
            'token': self.auth.api_key,
            'ip_address': '192.168.1.50'
        }, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_non_numeric_device_pk_rejected(self):
        """非数字 pk（如 MAC 字符串）不匹配 detail 路由——resolver 层断言（不发 HTTP 请求，规避本环境 404 模板渲染 bug）"""
        from django.urls import resolve, Resolver404
        with self.assertRaises(Resolver404):
            resolve(f'/api/devices/{self.device.mac_address}/')

    def test_numeric_device_pk_still_works(self):
        """数字 pk detail 路由仍可达"""
        url = f'/api/devices/{self.device.id}/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_upload_logs_not_shadowed(self):
        """logs/upload 不被 router 吞掉"""
        url = reverse('device-upload-logs')
        data = {
            'mac_address': self.device.mac_address,
            'token': self.auth.api_key,
            'logLevel': 1,
            'detail': 'route narrowing probe'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class UploadLogsPositivePathTestCase(TestCase):
    """HXG-16：upload_logs 正向路径——有效 token＋MAC 匹配 → 200，DeviceLog 落库字段与 logLevel 映射"""

    def setUp(self):
        self.user = UserParent.objects.create_user(
            phone='13800000023',
            password='password123'
        )
        self.device = Device.objects.create(
            mac_address='00:11:22:33:44:88',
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

    def test_upload_logs_positive_body_token(self):
        """请求体 token＋MAC 匹配 → 200，DeviceLog 落库"""
        url = reverse('device-upload-logs')
        data = {
            'mac_address': self.device.mac_address,
            'token': self.auth.api_key,
            'logLevel': 2,
            'detail': 'battery low'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['code'], 200)

        log = DeviceLog.objects.get(device=self.device, detail='battery low')
        self.assertEqual(log.operation_type, 5)
        self.assertEqual(log.log_type, 'WARNING')

    def test_upload_logs_positive_header_token(self):
        """Authorization: Token header 路径 → 200"""
        url = reverse('device-upload-logs')
        data = {
            'mac_address': self.device.mac_address,
            'logLevel': 3,
            'detail': 'sensor error'
        }
        response = self.client.post(
            url, data, format='json',
            HTTP_AUTHORIZATION=f'Token {self.auth.api_key}'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        log = DeviceLog.objects.get(device=self.device, detail='sensor error')
        self.assertEqual(log.log_type, 'ERROR')

    def test_upload_logs_log_level_mapping(self):
        """logLevel 0/1/2/3 → DEBUG/INFO/WARNING/ERROR 映射"""
        for level, expected in [(0, 'DEBUG'), (1, 'INFO'), (2, 'WARNING'), (3, 'ERROR')]:
            DeviceLog.objects.all().delete()
            url = reverse('device-upload-logs')
            data = {
                'mac_address': self.device.mac_address,
                'token': self.auth.api_key,
                'logLevel': level,
                'detail': f'level probe {level}'
            }
            response = self.client.post(url, data, format='json')
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            log = DeviceLog.objects.get(device=self.device, detail=f'level probe {level}')
            self.assertEqual(log.log_type, expected)
