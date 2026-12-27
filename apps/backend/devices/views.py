from django.shortcuts import render
from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils import timezone
from datetime import timedelta
import qrcode
import io
import base64
import json
import uuid
import secrets
import requests  # 用于代理MJPEG流
from django.http import StreamingHttpResponse
from rest_framework.reverse import reverse
from rest_framework.permissions import AllowAny  # 允许匿名访问流代理
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.http import JsonResponse
from core.logging_utils import mask_secret
import logging

# 日志记录器
logger = logging.getLogger(__name__)

from .models import Device, DeviceConfig, DeviceBinding, DeviceBindingToken, DeviceLog, DeviceAuth
from .serializers import (
    DeviceSerializer, DeviceConfigSerializer, DeviceBindingSerializer,
    DeviceBindingTokenSerializer, DeviceLogSerializer,
    QRCodeNetworkDataSerializer, DeviceRegistrationSerializer,
    WebBindingTokenSerializer
)

# Create your views here.

class DeviceViewSet(viewsets.ModelViewSet):
    """设备管理视图集"""
    queryset = Device.objects.filter(is_deleted=False)
    serializer_class = DeviceSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        """获取当前用户绑定的设备列表"""
        user = self.request.user
        # 查找用户绑定的设备ID列表
        binding_devices = DeviceBinding.objects.filter(
            user=user, 
            status=1,  # 绑定中状态
            is_deleted=False
        ).values_list('device_id', flat=True)
        
        # 返回用户绑定的设备
        return self.queryset.filter(id__in=binding_devices)
    
    @action(detail=True, methods=['get'])
    def config(self, request, pk=None):
        """获取设备配置"""
        device = self.get_object()
        try:
            # 使用设备配置服务获取配置
            from .config_service import DeviceConfigService
            config = DeviceConfigService.get_device_config(device)
            
            if not config:
                # 如果配置不存在，创建默认配置
                config = DeviceConfigService.create_default_config(device)
                
            serializer = DeviceConfigSerializer(config)
            return Response(serializer.data)
        except Exception as e:
            return Response({"detail": f"获取设备配置失败: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=True, methods=['post'])
    def update_config(self, request, pk=None):
        """更新设备配置"""
        device = self.get_object()
        try:
            # 使用设备配置服务更新配置
            from .config_service import DeviceConfigService
            config = DeviceConfigService.update_config(device, request.data)
            
            # 返回更新后的配置
            serializer = DeviceConfigSerializer(config)
            return Response(serializer.data)
        except Exception as e:
            return Response({"detail": f"配置更新失败: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def sync_config(self, request, pk=None):
        """同步设备配置到设备"""
        device = self.get_object()
        try:
            # 使用设备配置服务同步配置
            from .config_service import DeviceConfigService
            result = DeviceConfigService.sync_config_to_device(device)
            
            if result:
                return Response({"detail": "配置同步成功"})
            else:
                return Response({"detail": "配置同步失败"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        except Exception as e:
            return Response({"detail": f"配置同步失败: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=True, methods=['post'])
    def unbind(self, request, pk=None):
        """解绑设备"""
        device = self.get_object()
        user = request.user
        
        try:
            binding = DeviceBinding.objects.get(
                device=device,
                user=user,
                status=1,  # 绑定中状态
                is_deleted=False
            )
            
            # 删除旧的解绑记录，避免 unique_together 冲突
            DeviceBinding.objects.filter(device=device, user=user, status=0).delete()
            
            # 更新绑定状态
            binding.status = 0  # 已解绑
            binding.unbind_time = timezone.now()
            binding.save()
            
            # 记录设备解绑日志
            DeviceLog.objects.create(
                device=device,
                operation_type=2,  # 离线
                operation_result=1,  # 成功
                detail=f"设备解绑: 用户 {user.phone}"
            )
            
            return Response({"detail": "设备解绑成功"})
        except DeviceBinding.DoesNotExist:
            return Response({"detail": "未找到有效的设备绑定记录"}, status=status.HTTP_404_NOT_FOUND)
    
    @action(detail=False, methods=['post'])
    def generate_qr_network_code(self, request):
        """生成二维码配网码"""
        user = request.user
        
        serializer = QRCodeNetworkDataSerializer(data=request.data)
        
        # 添加日志，检查序列化器是否有效
        if not serializer.is_valid():
            print("序列化器验证错误:", serializer.errors)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        # 创建设备绑定令牌
        token_data = {'user': user.id}
        print("创建令牌数据:", token_data)
        
        token_serializer = DeviceBindingTokenSerializer(data=token_data)
        if not token_serializer.is_valid():
            print("令牌序列化器验证错误:", token_serializer.errors)
            return Response(token_serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        token_obj = token_serializer.save()
        
        # 准备二维码数据
        qr_data = {
            'wifi_ssid': serializer.validated_data['wifi_ssid'],
            'wifi_password': serializer.validated_data['wifi_password'],
            'token': token_obj.token,
            'user_id': user.id
        }
        
        # 生成二维码
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(json.dumps(qr_data))
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        qr_code_base64 = base64.b64encode(buffer.getvalue()).decode()
        
        # 返回二维码和令牌信息
        response_data = {
            'qr_code': f"data:image/png;base64,{qr_code_base64}",
            'token': token_obj.token,
            'expires_at': token_obj.expires_at
        }
        
        print("返回数据:", response_data.keys())
        return Response(response_data)
    
    @action(detail=False, methods=['post'])
    def generate_web_binding_token(self, request):
        """生成Web配网绑定令牌"""
        user = request.user
        
        # 创建设备绑定令牌
        token_data = {'user': user}
        
        serializer = WebBindingTokenSerializer()
        token_data = serializer.create(token_data)
        
        # 返回令牌信息
        return Response({
            'token': token_data['token'],
            'expires_at': token_data['expires_at']
        })
    
    @action(detail=True, methods=['get'])
    def video_stream(self, request, pk=None):
        """获取设备视频流URL"""
        device = self.get_object()
        user = request.user
        
        try:
            # 检查设备是否在线
            if device.status != 1:  # 1表示在线
                return Response({"detail": "设备离线，无法获取视频流"}, status=status.HTTP_400_BAD_REQUEST)
            
            # 检查设备是否启用视频功能
            config = DeviceConfig.objects.get(device=device)
            if not config.video_enabled:
                return Response({"detail": "设备未启用视频功能"}, status=status.HTTP_400_BAD_REQUEST)
            
            # 检查设备是否已有 IP
            if not device.ip_address:
                return Response({"detail": "设备IP未知，请先上报心跳"}, status=status.HTTP_400_BAD_REQUEST)
            
            # 记录视频访问日志
            DeviceLog.objects.create(
                device=device,
                operation_type=4,  # 视频访问
                operation_result=1,  # 成功
                log_type='视频访问',
                detail=f"用户 {user.phone} 访问设备视频流"
            )
            
            # 返回后台代理的流地址，避免小程序直连局域网IP失败
            # 生成后端代理流地址（DRF action 名称默认将下划线转为连字符）
            proxy_url = reverse('device-stream-proxy', kwargs={'pk': device.id}, request=request)
            video_url = proxy_url
            
            return Response({
                "video_url": video_url,
                "resolution": config.video_resolution or "640x480"
            })
            
        except DeviceConfig.DoesNotExist:
            return Response({"detail": "设备配置不存在"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({"detail": f"获取视频流失败: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=True, methods=['get'], url_path='stream_proxy', permission_classes=[AllowAny])
    def stream_proxy(self, request, pk=None):
        """代理转发设备 MJPEG 视频流"""
        # 避免使用默认 queryset（会对 user 进行过滤），直接根据 pk 获取设备
        try:
            device = Device.objects.get(pk=pk, is_deleted=False)
        except Device.DoesNotExist:
            return Response({"detail": "设备不存在"}, status=status.HTTP_404_NOT_FOUND)
        
        # 校验在线状态
        if device.status != 1:
            return Response({"detail": "设备离线，无法获取视频流"}, status=status.HTTP_400_BAD_REQUEST)
        
        # 通过禁用环境代理直接获取设备流并转发
        session = requests.Session()
        session.trust_env = False  # 禁用环境变量代理
        upstream = session.get(
            f"http://{device.ip_address}/stream",
            stream=True,
            timeout=5,
            proxies={"http": None, "https": None}
        )
        return StreamingHttpResponse(
            upstream.raw,
            content_type=upstream.headers.get('Content-Type')
        )
    
    @action(detail=False, methods=['get'])
    def check_binding_status(self, request):
        """检查设备绑定状态"""
        token = request.query_params.get('token')
        if not token:
            return Response({"detail": "缺少令牌参数"}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            token_obj = DeviceBindingToken.objects.get(token=token)
            
            # 检查令牌状态
            if token_obj.status == 0:  # 已使用
                # 查找与此令牌关联的设备绑定记录
                try:
                    # 查找最近的设备绑定记录
                    binding = DeviceBinding.objects.filter(
                        user=token_obj.user,
                        binding_method__in=['QR', 'WEB'],  # 二维码配网或Web配网
                        status=1,  # 绑定中
                        bind_time__gte=token_obj.created_at,  # 在令牌创建后绑定的
                        is_deleted=False
                    ).latest('bind_time')
                    
                    device = binding.device
                    device_serializer = DeviceSerializer(device)
                    
                    return Response({
                        "status": "success",
                        "message": "设备已成功绑定",
                        "device": device_serializer.data
                    })
                except DeviceBinding.DoesNotExist:
                    return Response({
                        "status": "pending",
                        "message": "令牌已使用，但未找到关联的设备绑定记录"
                    })
            elif token_obj.status == 1:  # 有效
                # 检查是否过期
                if token_obj.is_expired():
                    token_obj.mark_as_expired()
                    return Response({
                        "status": "expired",
                        "message": "令牌已过期"
                    })
                else:
                    return Response({
                        "status": "waiting",
                        "message": "等待设备配网",
                        "expires_at": token_obj.expires_at
                    })
            else:  # 已过期
                return Response({
                    "status": "expired",
                    "message": "令牌已过期"
                })
                
        except DeviceBindingToken.DoesNotExist:
            return Response({
                "status": "invalid",
                "message": "无效的令牌"
            }, status=status.HTTP_404_NOT_FOUND)
    
    @action(detail=True, methods=['post'], url_path='config/sync', permission_classes=[AllowAny])
    def config_sync(self, request, pk=None):
        """设备端拉取配置"""
        # 获取设备实例（不依赖用户绑定过滤）
        try:
            device = Device.objects.get(id=pk, is_deleted=False)
        except Device.DoesNotExist:
            return Response({'detail': '设备不存在'}, status=status.HTTP_404_NOT_FOUND)
        # 设备认证: 支持 header 中 Token 或 body 中 token
        auth_header = request.META.get('HTTP_AUTHORIZATION', '')
        if auth_header.startswith('Token '):
            token = auth_header.split()[1]
        else:
            token = request.data.get('token')
        if not token:
            return Response({'detail': '缺少认证令牌'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            DeviceAuth.objects.get(
                api_key=token,
                status=1,
                expires_at__gt=timezone.now(),
                device=device
            )
        except DeviceAuth.DoesNotExist:
            return Response({'detail': '设备认证失败'}, status=status.HTTP_401_UNAUTHORIZED)
        try:
            from .config_service import DeviceConfigService
            config = DeviceConfigService.get_device_config(device)
            serializer = DeviceConfigSerializer(config)
            return Response(
                {'config': serializer.data, 'updatedAt': config.updated_at.isoformat()},
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response({'detail': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class DeviceRegistrationView(viewsets.ViewSet):
    """设备注册视图"""
    permission_classes = []  # 设备注册不需要认证
    
    def create(self, request):
        """设备注册并绑定"""
        serializer = DeviceRegistrationSerializer(data=request.data)
        
        if serializer.is_valid():
            mac_address = serializer.validated_data['mac_address']
            firmware_version = serializer.validated_data['firmware_version']
            token = serializer.validated_data['token']
            
            # 验证令牌
            try:
                token_obj = DeviceBindingToken.objects.get(token=token, status=1)
                
                # 检查令牌是否过期
                if token_obj.is_expired():
                    token_obj.mark_as_expired()
                    return Response({"detail": "令牌已过期"}, status=status.HTTP_400_BAD_REQUEST)
                
                # 获取网络模式
                network_mode = request.data.get('network_mode', 'WEB')  # 默认为Web配网
                
                # 查找或创建设备
                device, created = Device.objects.get_or_create(
                    mac_address=mac_address,
                    defaults={
                        'firmware_version': firmware_version,
                        'network_mode': network_mode,
                        'status': 1,  # 在线
                        'last_online_time': timezone.now()
                    }
                )
                
                if not created:
                    # 更新现有设备信息
                    device.firmware_version = firmware_version
                    device.network_mode = network_mode
                    device.status = 1  # 在线
                    device.last_online_time = timezone.now()
                    device.save()
                
                # 创建设备绑定记录
                binding = DeviceBinding.objects.create(
                    device=device,
                    user=token_obj.user,
                    bind_time=timezone.now(),
                    status=1,  # 绑定中
                    binding_method=network_mode  # 使用相同的网络模式作为绑定方式
                )
                
                # 创建默认设备配置
                config, _ = DeviceConfig.objects.get_or_create(
                    device=device,
                    defaults={
                        'resolution': '1280x720',
                        'capture_interval': 300,  # 5分钟
                        'sleep_time': '23:00-06:00',
                        'log_enabled': False,
                        'auto_upgrade': True,
                        'video_enabled': True,
                        'video_resolution': '640x480'
                    }
                )
                
                # 记录设备绑定日志
                DeviceLog.objects.create(
                    device=device,
                    operation_type=1,  # 上线
                    operation_result=1,  # 成功
                    detail=f"设备绑定: 用户 {token_obj.user.phone}, 方式 {network_mode}配网"
                )
                
                # 标记令牌为已使用
                token_obj.device = device
                token_obj.mark_as_used()
                
                # 生成 APIKey 并保存认证记录
                DeviceAuth.objects.filter(device=device).update(status=0)
                api_key = secrets.token_hex(32)
                expires_at = timezone.now() + timedelta(days=30)
                auth = DeviceAuth.objects.create(
                    device=device,
                    api_key=api_key,
                    expires_at=expires_at,
                    status=1
                )
                
                # 返回设备配置
                config_serializer = DeviceConfigSerializer(config)
                
                return Response({
                    "detail": "设备注册成功",
                    "device_id": device.id,
                    "config": config_serializer.data,
                    "auth_token": api_key
                }, status=status.HTTP_201_CREATED)
                
            except DeviceBindingToken.DoesNotExist:
                return Response({"detail": "无效的令牌"}, status=status.HTTP_400_BAD_REQUEST)
        else:
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# 设备上传日志接口（非DRF，使用自定义认证）
@csrf_exempt
@require_POST
def upload_logs(request):
    logger.info(f"upload_logs request body length: {len(request.body)}")
    """设备上传日志: 通过请求体中的 mac_address, token, logLevel, detail 进行认证并记录日志"""
    try:
        data = json.loads(request.body)
    except Exception:
        return JsonResponse({'code': 400, 'message': '无效的请求数据格式'}, status=400)
    # 获取请求参数并归一化 MAC 地址
    raw_mac = data.get('mac_address')
    # 去除分隔符并大写，以匹配数据库存储格式
    mac_address = raw_mac.replace(':', '').replace('-', '').upper() if raw_mac else None
    log_level = data.get('logLevel')
    detail = data.get('detail')
    # 提取认证 token: 优先使用 HTTP Authorization 头
    auth_header = request.META.get('HTTP_AUTHORIZATION', '')
    if auth_header.startswith('Token '):
        token = auth_header.split()[1]
        logger.info(f"upload_logs token from header: {mask_secret(token)}")
    else:
        token = data.get('token')
    logger.info(f"upload_logs params: raw_mac_address={raw_mac}, normalized_mac_address={mac_address}, token_length={len(token) if token else 0}, logLevel={log_level}, detail_length={len(detail) if detail else 0}")
    if not mac_address or not token or log_level is None or detail is None:
        return JsonResponse({'code': 400, 'message': '缺少必要参数'}, status=400)
    # 认证设备
    try:
        auth = DeviceAuth.objects.get(
            api_key=token,
            status=1,
            expires_at__gt=timezone.now(),
            device__is_deleted=False
        )
        device = auth.device
        # 数据库中的 MAC 可能带冒号/连字符或大小写不同，统一归一化后再比较
        stored_mac_address = device.mac_address.replace(':', '').replace('-', '').upper()
        if stored_mac_address != mac_address:
            raise DeviceAuth.DoesNotExist
    except DeviceAuth.DoesNotExist:
        return JsonResponse({'code': 401, 'message': '设备认证失败'}, status=401)
    # 日志等级映射并创建日志
    level_map = {0: 'DEBUG', 1: 'INFO', 2: 'WARNING', 3: 'ERROR'}
    log_type = level_map.get(int(log_level), 'INFO')
    DeviceLog.objects.create(
        device=device,
        operation_type=5,
        operation_result=1,
        log_type=log_type,
        detail=detail
    )
    return JsonResponse({'code': 200, 'message': '日志上传成功'}, status=200)
