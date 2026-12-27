from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
import json
import logging

from .models import Device, DeviceBinding, DeviceBindingToken, DeviceLog
from .serializers import DeviceRegistrationSerializer
from .services import DeviceAuthenticationService
from core.logging_utils import mask_secret

logger = logging.getLogger(__name__)

class DeviceRegistrationView(viewsets.ViewSet):
    """设备注册视图"""
    
    @action(detail=False, methods=['post'])
    def register(self, request):
        """设备注册接口
        
        请求参数:
            mac_address: 设备MAC地址
            firmware_version: 固件版本
            token: 绑定令牌
        """
        data = request.data
        request_fields = list(data.keys()) if hasattr(data, 'keys') else type(data).__name__
        logger.info(f"设备注册请求字段: {request_fields}")
        
        serializer = DeviceRegistrationSerializer(data=request.data)
        
        if not serializer.is_valid():
            logger.error(f"设备注册验证失败: {serializer.errors}")
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        mac_address = serializer.validated_data['mac_address']
        firmware_version = serializer.validated_data['firmware_version']
        token = serializer.validated_data['token']
        
        logger.info(f"设备注册参数: MAC={mac_address}, 固件版本={firmware_version}, 令牌={mask_secret(token)}")
        
        try:
            # 获取令牌对象
            token_obj = DeviceBindingToken.objects.get(token=token)
            
            # 验证令牌状态和有效期
            if token_obj.status != 1 or token_obj.is_expired():
                logger.error(f"无效的绑定令牌: {mask_secret(token)}, 状态={token_obj.status}, 过期时间={token_obj.expires_at}")
                return Response({
                    'code': 400,
                    'message': '无效的绑定令牌'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # 创建或更新设备
            device, created = Device.objects.get_or_create(
                mac_address=mac_address,
                defaults={
                    'firmware_version': firmware_version,
                    'status': 1,  # 在线
                    'network_mode': 'QR',  # 二维码配网
                    'last_online_time': timezone.now()
                }
            )
            
            # 记录设备创建/更新日志
            DeviceLog.objects.create(
                device=device,
                operation_type=1,  # 上线
                operation_result=1,  # 成功
                detail=f"{'新设备注册' if created else '设备信息更新'}: MAC={mac_address}, 固件版本={firmware_version}"
            )
            
            if not created:
                # 更新设备信息
                device.firmware_version = firmware_version
                device.status = 1  # 在线
                device.last_online_time = timezone.now()
                device.save()
            
            # 创建设备绑定记录
            try:
                # 先检查是否已存在相同的绑定关系
                existing_binding = DeviceBinding.objects.filter(
                    device=device,
                    user=token_obj.user,
                    status=1  # 绑定中
                ).first()
                
                if existing_binding:
                    # 如果已存在绑定关系，则更新绑定时间
                    logger.info(f"设备已经与用户绑定，更新绑定时间: 设备ID={device.id}, 用户ID={token_obj.user.id}")
                    existing_binding.bind_time = timezone.now()
                    existing_binding.binding_method = 'WEB'  # 更新为Web配网
                    existing_binding.save()
                    binding = existing_binding
                else:
                    # 创建新的绑定关系
                    binding = DeviceBinding.objects.create(
                        device=device,
                        user=token_obj.user,
                        bind_time=timezone.now(),
                        status=1,  # 绑定中
                        binding_method='WEB'  # Web配网
                    )
            except Exception as e:
                # 处理绑定创建过程中的异常
                logger.error(f"创建设备绑定失败: {str(e)}")
                return Response({
                    'code': 400,
                    'message': f'创建设备绑定失败: {str(e)}'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # 记录设备绑定日志
            DeviceLog.objects.create(
                device=device,
                operation_type=4,  # 绑定操作
                operation_result=1,  # 成功
                detail=f"设备绑定: 用户ID={token_obj.user.id}, 绑定方式=Web配网"
            )
            
            # 标记令牌为已使用
            token_obj.mark_as_used()
            
            # 生成设备认证Token
            device, auth_token = DeviceAuthenticationService.authenticate_device(mac_address)
            
            # 记录设备注册日志
            DeviceLog.objects.create(
                device=device,
                operation_type=1,  # 上线
                operation_result=1,  # 成功
                detail=f"设备注册成功: {mac_address}"
            )
            
            logger.info(f"设备注册成功: ID={device.id}, MAC={mac_address}")
            
            return Response({
                'code': 200,
                'message': '设备注册成功',
                'data': {
                    'device_id': device.id,
                    'auth_token': auth_token
                }
            })
            
        except DeviceBindingToken.DoesNotExist:
            logger.error(f"无效的绑定令牌: {mask_secret(token)}")
            return Response({
                'code': 400,
                'message': '无效的绑定令牌'
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            # 捕获所有其他异常
            logger.error(f"设备注册失败: {str(e)}")
            return Response({
                'code': 500,
                'message': f'设备注册失败: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)