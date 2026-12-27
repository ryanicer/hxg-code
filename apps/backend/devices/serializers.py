from rest_framework import serializers
from .models import Device, DeviceConfig, DeviceBinding, DeviceBindingToken, DeviceLog
import uuid
import secrets
from django.utils import timezone
from datetime import timedelta
from core.logging_utils import mask_secret
import logging

logger = logging.getLogger(__name__)

class DeviceSerializer(serializers.ModelSerializer):
    """设备序列化器"""
    class Meta:
        model = Device
        fields = ['id', 'mac_address', 'firmware_version', 'device_name', 'status', 
                  'last_online_time', 'network_mode', 'ip_address', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class DeviceConfigSerializer(serializers.ModelSerializer):
    """设备配置序列化器"""
    class Meta:
        model = DeviceConfig
        fields = ['id', 'device', 'resolution', 'capture_interval', 'sleep_time', 
                  'log_enabled', 'auto_upgrade', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class DeviceBindingSerializer(serializers.ModelSerializer):
    """设备绑定序列化器"""
    token = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = DeviceBinding
        fields = ['id', 'device', 'user', 'bind_time', 'unbind_time', 'status', 
                  'binding_method', 'created_at', 'updated_at', 'token']
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate_token(self, value):
        """验证令牌有效性"""
        try:
            token_obj = DeviceBindingToken.objects.get(token=value, status=1)
            if token_obj.is_expired():
                token_obj.mark_as_expired()
                raise serializers.ValidationError("令牌已过期")
            return value
        except DeviceBindingToken.DoesNotExist:
            raise serializers.ValidationError("无效的令牌")


class DeviceBindingTokenSerializer(serializers.ModelSerializer):
    """设备绑定令牌序列化器"""
    class Meta:
        model = DeviceBindingToken
        fields = ['id', 'token', 'user', 'expires_at', 'status', 'created_at', 'updated_at']
        read_only_fields = ['id', 'token', 'expires_at', 'created_at', 'updated_at']

    def create(self, validated_data):
        """创建设备绑定令牌"""
        # 生成随机令牌
        token = secrets.token_hex(32)
        # 设置过期时间（默认30分钟）
        expires_at = timezone.now() + timedelta(minutes=30)
        
        # 更新验证数据
        validated_data['token'] = token
        validated_data['expires_at'] = expires_at
        validated_data['status'] = 1  # 有效状态
        
        return super().create(validated_data)


class DeviceLogSerializer(serializers.ModelSerializer):
    """设备日志序列化器"""
    class Meta:
        model = DeviceLog
        fields = ['id', 'device', 'operation_type', 'operation_result', 'detail', 
                  'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class QRCodeNetworkDataSerializer(serializers.Serializer):
    """二维码配网数据序列化器"""
    wifi_ssid = serializers.CharField(required=True)
    wifi_password = serializers.CharField(required=True)
    token = serializers.CharField(read_only=True)
    expires_at = serializers.DateTimeField(required=False)  # 修改为非必填
    
    def create(self, validated_data):
        # 这个序列化器不直接创建数据库记录，而是返回处理后的数据
        return validated_data


class WebBindingTokenSerializer(serializers.Serializer):
    """Web配网令牌序列化器"""
    token = serializers.CharField(read_only=True)
    expires_at = serializers.DateTimeField(read_only=True)
    
    def create(self, validated_data):
        # 创建设备绑定令牌
        user = validated_data.get('user')
        
        # 生成随机令牌
        token = secrets.token_hex(32)
        # 设置过期时间（默认30分钟）
        expires_at = timezone.now() + timedelta(minutes=30)
        
        # 创建令牌对象
        token_obj = DeviceBindingToken.objects.create(
            token=token,
            user=user,
            expires_at=expires_at,
            status=1  # 有效状态
        )
        
        return {
            'token': token_obj.token,
            'expires_at': token_obj.expires_at
        }


class DeviceRegistrationSerializer(serializers.Serializer):
    """设备注册序列化器"""
    mac_address = serializers.CharField(required=True)
    firmware_version = serializers.CharField(required=True)
    token = serializers.CharField(required=True)
    
    def validate_token(self, value):
        """验证令牌有效性"""
        logger.info(f"验证令牌: {mask_secret(value)}")
        try:
            token_obj = DeviceBindingToken.objects.get(token=value, status=1)
            if token_obj.is_expired():
                logger.error(f"令牌已过期: {mask_secret(value)}, 过期时间: {token_obj.expires_at}")
                token_obj.mark_as_expired()
                raise serializers.ValidationError("令牌已过期")
            logger.info(f"令牌验证成功: {mask_secret(value)}, 用户ID: {token_obj.user.id}")
            return value
        except DeviceBindingToken.DoesNotExist:
            logger.error(f"无效的令牌: {mask_secret(value)}")
            raise serializers.ValidationError("无效的令牌")
    
    def validate(self, data):
        """验证所有字段"""
        safe_data = {k: (mask_secret(v) if k == 'token' else v) for k, v in data.items()}
        logger.info(f"验证设备注册数据: {safe_data}")
        return data
