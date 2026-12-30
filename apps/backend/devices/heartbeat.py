from django.http import JsonResponse
from rest_framework import exceptions
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from django.utils import timezone
from datetime import timedelta
import json
import ipaddress
import logging
import re

from .services import DeviceHeartbeatService
from .models import DeviceLog
from .authentication import authenticate_device_api_key
from django.utils import timezone
from core.logging_utils import mask_secret

logger = logging.getLogger(__name__)

@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
def device_heartbeat(request):
    logger.warning("device_heartbeat called")
    """设备心跳接口
    
    请求参数:
        mac_address: 设备MAC地址
        token: 设备认证令牌
        ip_address: 设备IP地址（可选）
    """
    try:
        data = json.loads(request.body)
        mac_address = data.get('mac_address')
        # 统一将 mac_address 去除冒号并大写，确保与数据库一致
        raw_mac_address = mac_address
        mac_address = raw_mac_address.replace(':', '').replace('-', '').upper() if raw_mac_address else raw_mac_address
        logger.info(f"Heartbeat MAC normalized: raw={raw_mac_address}, normalized={mac_address}")
        token = data.get('token')
        ip_address = data.get('ip_address')  # 获取IP地址
        
        if not mac_address or not token:
            return JsonResponse({
                'code': 400,
                'message': '缺少必要参数'
            }, status=400)

        # 校验可选 IP 地址格式，非法时不覆盖设备已有 IP
        # HXG-28：拒绝整数写法（如 3232235777）——IPv4Address 接受十进制整数，
        # 必须先限定点分十进制格式，防止整数写法绕过校验
        if ip_address:
            if not re.fullmatch(r'(\d{1,3}\.){3}\d{1,3}', ip_address):
                return JsonResponse({
                    'code': 400,
                    'message': '无效的IP地址'
                }, status=400)
            try:
                ipaddress.IPv4Address(ip_address)
            except (ValueError, TypeError):
                return JsonResponse({
                    'code': 400,
                    'message': '无效的IP地址'
                }, status=400)
        
        # 验证设备认证（API key）
        try:
            # 根据 token 和 mac_address 验证 API 密钥对应的设备
            logger.warning(f"认证参数调试: token={mask_secret(token)}, mac_address={mac_address}, status=1, expires_at>{timezone.now()}, is_deleted=False")
            # HXG-17：与 config/sync、upload_logs 共用统一 DeviceAuth 校验
            device, _ = authenticate_device_api_key(request, api_key=token, mac_address=mac_address)

            # 更新设备在线状态和IP地址
            DeviceHeartbeatService.update_device_status(
                mac_address=device.mac_address,
                is_online=True,
                ip_address=ip_address
            )
            
            # 记录心跳日志
            log_detail = f"设备心跳更新: {mac_address}"
            if ip_address:
                log_detail += f", IP: {ip_address}"
                
            DeviceLog.objects.create(
                device=device,
                operation_type=1,  # 上线
                operation_result=1,  # 成功
                detail=log_detail
            )
            
            logger.info(f"Device heartbeat updated: {mac_address}, IP: {ip_address or 'unknown'}")
            return JsonResponse({
                'code': 200,
                'message': '心跳更新成功'
            })
            
        except exceptions.AuthenticationFailed:
            logger.warning(f"Device authentication failed: token={mask_secret(token)}, mac_address={mac_address}")
            return JsonResponse({
                'code': 401,
                'message': '设备认证失败'
            }, status=401)
            
    except json.JSONDecodeError:
        logger.error(f"Invalid request data format")
        return JsonResponse({
            'code': 400,
            'message': '无效的请求数据格式'
        }, status=400)
    except Exception as e:
        logger.error(f"Server error in heartbeat: {str(e)}")
        return JsonResponse({
            'code': 500,
            'message': f'服务器错误: {str(e)}'
        }, status=500)