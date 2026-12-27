from django.test import TestCase
from django.utils import timezone
from datetime import timedelta
from django.core.cache import cache
from django.contrib.auth import get_user_model

from .models import Device, DeviceBinding, DeviceLog, DeviceBindingToken
from .services import DeviceAuthenticationService, DeviceHeartbeatService
from .monitoring import DeviceMonitoringService
from core.models import CommonConfig

UserParent = get_user_model()

class DeviceRegistrationTestCase(TestCase):
    def setUp(self):
        self.device_data = {
            'mac_address': '00:11:22:33:44:55',
            'firmware_version': '1.0.0',
            'device_name': '测试设备'
        }
        self.user = UserParent.objects.create(
            phone='13800000000',
            password='testpass123'
        )

    def test_device_registration(self):
        # 测试设备注册
        device = Device.objects.create(**self.device_data)
        self.assertEqual(device.mac_address, self.device_data['mac_address'])
        self.assertEqual(device.status, 1)  # 默认在线

    def test_duplicate_registration(self):
        # 测试重复注册
        Device.objects.create(**self.device_data)
        with self.assertRaises(Exception):
            Device.objects.create(**self.device_data)

    def test_device_registration_with_network_mode(self):
        # 测试不同网络模式的设备注册
        device_ble = Device.objects.create(
            mac_address='00:11:22:33:44:66',
            firmware_version='1.0.0',
            network_mode='BLE'
        )
        self.assertEqual(device_ble.network_mode, 'BLE')

        device_qr = Device.objects.create(
            mac_address='00:11:22:33:44:77',
            firmware_version='1.0.0',
            network_mode='QR'
        )
        self.assertEqual(device_qr.network_mode, 'QR')

    def test_device_registration_with_invalid_token(self):
        # 测试使用无效令牌注册设备
        token = DeviceBindingToken.objects.create(
            token='invalid_token',
            user=self.user,
            expires_at=timezone.now() - timedelta(hours=1),  # 已过期的令牌
            status=2  # 已过期
        )
        
        # 尝试使用过期令牌注册设备
        from rest_framework import serializers
        with self.assertRaises(serializers.ValidationError):
            # 调用设备注册序列化器进行验证
            from .serializers import DeviceRegistrationSerializer
            serializer = DeviceRegistrationSerializer(data={
                'mac_address': '00:11:22:33:44:88',
                'firmware_version': '1.0.0',
                'token': 'invalid_token'
            })
            serializer.is_valid(raise_exception=True)

class DeviceAuthenticationTestCase(TestCase):
    def setUp(self):
        self.user = UserParent.objects.create(
            phone='13800000000',
            password='testpass123'
        )
        self.device = Device.objects.create(
            mac_address='00:11:22:33:44:55',
            firmware_version='1.0.0'
        )
        # 创建设备绑定关系
        DeviceBinding.objects.create(
            device=self.device,
            user=self.user,
            bind_time=timezone.now(),
            status=1
        )

    def test_device_authentication(self):
        # 测试设备认证
        device, token = DeviceAuthenticationService.authenticate_device(self.device.mac_address)
        self.assertIsNotNone(token)
        self.assertEqual(device.mac_address, self.device.mac_address)

    def test_invalid_authentication(self):
        # 测试无效认证
        device, token = DeviceAuthenticationService.authenticate_device('invalid_mac')
        self.assertIsNone(device)
        self.assertIsNone(token)

class DeviceBindingTestCase(TestCase):
    def setUp(self):
        self.user = UserParent.objects.create(
            phone='13800000000',
            password='testpass123'
        )
        self.device = Device.objects.create(
            mac_address='00:11:22:33:44:55',
            firmware_version='1.0.0'
        )

    def test_device_binding(self):
        # 测试设备绑定
        binding = DeviceBinding.objects.create(
            device=self.device,
            user=self.user,
            bind_time=timezone.now(),
            status=1
        )
        self.assertEqual(binding.device, self.device)
        self.assertEqual(binding.user, self.user)

    def test_binding_token(self):
        # 测试绑定令牌
        token = DeviceBindingToken.objects.create(
            token='test_token',
            user=self.user,
            expires_at=timezone.now() + timedelta(hours=1)
        )
        self.assertFalse(token.is_expired())

    def test_expired_token(self):
        # 测试过期令牌
        token = DeviceBindingToken.objects.create(
            token='expired_token',
            user=self.user,
            expires_at=timezone.now() - timedelta(minutes=1)
        )
        self.assertTrue(token.is_expired())

    def test_duplicate_binding(self):
        # 测试重复绑定
        binding1 = DeviceBinding.objects.create(
            device=self.device,
            user=self.user,
            bind_time=timezone.now(),
            status=1
        )
        
        # 尝试创建重复绑定
        from django.db.utils import IntegrityError
        with self.assertRaises(IntegrityError):
            DeviceBinding.objects.create(
                device=self.device,
                user=self.user,
                bind_time=timezone.now(),
                status=1
            )

    def test_device_binding_with_invalid_token(self):
        # 测试使用无效令牌绑定设备
        token = DeviceBindingToken.objects.create(
            token='invalid_token',
            user=self.user,
            expires_at=timezone.now() + timedelta(hours=1),
            status=0  # 已使用的令牌
        )
        
        # 尝试使用已使用的令牌进行绑定
        from rest_framework import serializers
        with self.assertRaises(serializers.ValidationError):
            from .serializers import DeviceBindingSerializer
            serializer = DeviceBindingSerializer(data={
                'device': self.device.id,
                'user': self.user.id,
                'bind_time': timezone.now(),
                'status': 1,
                'token': 'invalid_token'
            })
            serializer.is_valid(raise_exception=True)

class DeviceMonitoringTestCase(TestCase):
    def setUp(self):
        CommonConfig.objects.create(
            config_key='device_heartbeat_timeout_minutes',
            config_value='10',
            description='设备心跳超时时间（分钟）'
        )
        DeviceHeartbeatService.get_timeout_minutes.cache_clear()
        self.device = Device.objects.create(
            mac_address='00:11:22:33:44:55',
            firmware_version='1.0.0',
            status=1,
            last_online_time=timezone.now()
        )

    def tearDown(self):
        DeviceHeartbeatService.get_timeout_minutes.cache_clear()

    def test_device_status_check(self):
        # 测试设备状态检查
        self.device.last_online_time = timezone.now() - timedelta(minutes=11)
        self.device.save()

        DeviceHeartbeatService.check_device_status()
        self.device.refresh_from_db()
        self.assertEqual(self.device.status, 0)  # 应该标记为离线

    def test_device_alert(self):
        # 测试设备告警
        cache_key = f"{DeviceMonitoringService.ALERT_CACHE_KEY_PREFIX}{self.device.mac_address}"
        cache.set(cache_key, DeviceMonitoringService.ALERT_THRESHOLD - 1, timeout=3600)

        DeviceMonitoringService.check_and_send_alert(self.device)
        alert_log = DeviceLog.objects.filter(
            device=self.device,
            operation_type=5  # 异常
        ).first()
        self.assertIsNotNone(alert_log)
