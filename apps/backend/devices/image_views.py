from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils import timezone
from django.http import JsonResponse
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
import logging

from .models import Device, DeviceImage, DeviceAuth, DeviceBinding
from .image_serializers import DeviceImageSerializer, DeviceImageUploadSerializer
from .image_service import DeviceImageService
from core.logging_utils import mask_secret

logger = logging.getLogger(__name__)

class DeviceImageViewSet(viewsets.ModelViewSet):
    """设备图片视图集"""
    queryset = DeviceImage.objects.filter(status=1)  # 只查询正常状态的图片
    serializer_class = DeviceImageSerializer
    
    def get_queryset(self):
        """获取当前用户有权限的设备图片"""
        user = self.request.user
        # 查找用户绑定的设备ID列表
        binding_devices = DeviceBinding.objects.filter(
            user=user, 
            status=1,  # 绑定中状态
            is_deleted=False
        ).values_list('device_id', flat=True)
        
        # 返回用户绑定设备的图片
        return self.queryset.filter(device__id__in=binding_devices)
    
    @action(detail=False, methods=['post'])
    def upload(self, request):
        """上传设备图片"""
        serializer = DeviceImageUploadSerializer(data=request.data)
        if serializer.is_valid():
            device_id = serializer.validated_data['device_id']
            image = serializer.validated_data['image']
            if image.size > settings.UPLOAD_MAX_BYTES:
                return Response(
                    {"detail": f"图片大小超过上传上限（{settings.UPLOAD_MAX_BYTES} 字节）"},
                    status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE
                )
            capture_time = serializer.validated_data.get('capture_time', timezone.now())
            
            # 获取设备对象
            try:
                device = Device.objects.get(id=device_id, is_deleted=False)
                
                # 检查用户是否有权限操作该设备
                if not DeviceBinding.objects.filter(
                    device=device,
                    user=request.user,
                    status=1,  # 绑定中
                    is_deleted=False
                ).exists():
                    return Response({"detail": "您没有权限操作此设备"}, status=status.HTTP_403_FORBIDDEN)
                
                # 上传图片
                device_image = DeviceImageService.upload_image(
                    device=device,
                    image_data=image.read(),
                    image_name=image.name,
                    capture_time=capture_time
                )
                
                # 返回图片信息
                image_serializer = DeviceImageSerializer(device_image)
                return Response(image_serializer.data, status=status.HTTP_201_CREATED)
                
            except Device.DoesNotExist:
                return Response({"detail": "设备不存在"}, status=status.HTTP_404_NOT_FOUND)
            except Exception as e:
                return Response({"detail": f"图片上传失败: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        else:
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def device_images(self, request):
        """获取指定设备的图片列表"""
        device_id = request.query_params.get('device_id')
        limit = int(request.query_params.get('limit', 20))
        offset = int(request.query_params.get('offset', 0))
        
        if not device_id:
            return Response({"detail": "缺少设备ID参数"}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            # 获取设备对象
            device = Device.objects.get(id=device_id, is_deleted=False)
            
            # 检查用户是否有权限查看该设备
            if not DeviceBinding.objects.filter(
                device=device,
                user=request.user,
                status=1,  # 绑定中
                is_deleted=False
            ).exists():
                return Response({"detail": "您没有权限查看此设备"}, status=status.HTTP_403_FORBIDDEN)
            
            # 获取设备图片列表
            images = DeviceImageService.get_device_images(device, limit, offset)
            
            # 序列化图片数据
            serializer = DeviceImageSerializer(images, many=True)
            
            return Response({
                "count": images.count(),
                "results": serializer.data
            })
            
        except Device.DoesNotExist:
            return Response({"detail": "设备不存在"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({"detail": f"获取图片列表失败: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=True, methods=['delete'])
    def delete_image(self, request, pk=None):
        """删除设备图片"""
        try:
            # 获取图片对象
            image = self.get_object()
            
            # 检查用户是否有权限删除该图片
            if not DeviceBinding.objects.filter(
                device=image.device,
                user=request.user,
                status=1,  # 绑定中
                is_deleted=False
            ).exists():
                return Response({"detail": "您没有权限删除此图片"}, status=status.HTTP_403_FORBIDDEN)
            
            # 删除图片
            if DeviceImageService.delete_image(image.id):
                return Response({"detail": "图片删除成功"})
            else:
                return Response({"detail": "图片删除失败"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                
        except Exception as e:
            return Response({"detail": f"图片删除失败: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@csrf_exempt
def device_upload_image(request):
    """
    处理设备上传图片的请求
    
    请求参数:
    - api_key: 设备API密钥
    - 图片数据: 二进制图片数据
    
    返回:
    - 成功: {"status": "success", "image_id": image_id}
    - 失败: {"status": "error", "message": error_message}
    """
    if request.method != 'POST':
        return JsonResponse({"status": "error", "message": "仅支持POST请求"}, status=405)
    
    # 获取API密钥
    api_key = request.GET.get('api_key')
    if not api_key:
        return JsonResponse({"status": "error", "message": "缺少API密钥"}, status=401)
    
    try:
        # 临时解决方案：允许使用设备ID作为API密钥
        # 正常情况下应该验证API密钥
        try:
            # 先尝试通过API密钥查找设备
            device_auth = DeviceAuth.objects.filter(
                api_key=api_key,
                status=1  # 启用状态
            ).select_related('device').first()
            
            if device_auth:
                device = device_auth.device
            else:
                # 如果找不到对应的API密钥，尝试将api_key作为设备ID
                device_id = int(api_key)
                device = Device.objects.get(id=device_id, is_deleted=False)
                logger.warning(f"使用设备ID作为API密钥: {mask_secret(api_key)}")
        except (ValueError, Device.DoesNotExist):
            logger.warning(f"无效的API密钥或设备ID: {mask_secret(api_key)}")
            return JsonResponse({"status": "error", "message": "无效的API密钥或设备ID"}, status=401)
        
        # 检查设备状态
        if device.is_deleted:
            logger.warning(f"设备已删除: {device.mac_address}")
            return JsonResponse({"status": "error", "message": "设备已删除"}, status=403)
        
        # 更新设备在线状态
        device.status = 1  # 在线
        device.last_online_time = timezone.now()
        device.save(update_fields=['status', 'last_online_time', 'updated_at'])
        
        # 获取图片数据
        if 'image' in request.FILES:
            # 如果是通过表单上传的文件
            image_file = request.FILES['image']
            image_data = image_file.read()
            image_name = image_file.name
        elif request.body:
            # 如果是直接通过请求体上传的二进制数据
            image_data = request.body
            image_name = f"{device.mac_address}_{timezone.now().strftime('%Y%m%d%H%M%S')}.jpg"
        else:
            return JsonResponse({"status": "error", "message": "未找到图片数据"}, status=400)
        
        if len(image_data) > settings.UPLOAD_MAX_BYTES:
            return JsonResponse(
                {"status": "error", "message": f"图片大小超过上传上限（{settings.UPLOAD_MAX_BYTES} 字节）"},
                status=413
            )
        
        # 获取拍摄时间
        capture_time = request.GET.get('capture_time')
        if capture_time:
            try:
                capture_time = timezone.datetime.fromtimestamp(int(capture_time))
            except (ValueError, TypeError):
                capture_time = timezone.now()
        else:
            capture_time = timezone.now()
        
        # 上传图片
        try:
            device_image = DeviceImageService.upload_image(
                device=device,
                image_data=image_data,
                image_name=image_name,
                capture_time=capture_time
            )
            
            logger.info(f"设备图片上传成功: {device.mac_address}, {image_name}")
            return JsonResponse({
                "status": "success", 
                "image_id": device_image.id,
                "cos_url": device_image.cos_url
            })
            
        except Exception as e:
            logger.error(f"设备图片上传失败: {str(e)}")
            return JsonResponse({"status": "error", "message": f"图片上传失败: {str(e)}"}, status=500)
            
    except Exception as e:
        logger.error(f"设备图片上传处理异常: {str(e)}")
        return JsonResponse({"status": "error", "message": f"服务器错误: {str(e)}"}, status=500)