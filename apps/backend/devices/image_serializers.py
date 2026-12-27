from rest_framework import serializers
from .models import DeviceImage

class DeviceImageSerializer(serializers.ModelSerializer):
    """设备图片序列化器"""
    class Meta:
        model = DeviceImage
        fields = ['id', 'device', 'cos_url', 'image_name', 'capture_time', 'file_size', 'status', 'created_at']
        read_only_fields = ['id', 'created_at']

class DeviceImageUploadSerializer(serializers.Serializer):
    """设备图片上传序列化器"""
    device_id = serializers.IntegerField(required=True)
    image = serializers.ImageField(required=True)
    capture_time = serializers.DateTimeField(required=False)
    
    def validate_device_id(self, value):
        """验证设备ID"""
        from .models import Device
        try:
            Device.objects.get(id=value, is_deleted=False)
            return value
        except Device.DoesNotExist:
            raise serializers.ValidationError("设备不存在")