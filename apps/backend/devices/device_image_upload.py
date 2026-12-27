from django.http import JsonResponse
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
import json
import logging
import base64
import io

from .models import Device, DeviceAuth, DeviceImage
from .image_service import DeviceImageService
from core.logging_utils import mask_secret

logger = logging.getLogger(__name__)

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
        # 验证API密钥
        device_auth = DeviceAuth.objects.filter(
            api_key=api_key,
            status=1  # 启用状态
        ).select_related('device').first()
        
        if not device_auth:
            logger.warning(f"无效的API密钥: {mask_secret(api_key)}")
            return JsonResponse({"status": "error", "message": "无效的API密钥"}, status=401)
        
        # 获取设备对象
        device = device_auth.device
        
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
