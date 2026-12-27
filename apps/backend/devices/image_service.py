from django.utils import timezone
import logging
import uuid

from .models import Device, DeviceImage, DeviceLog
from .cos_service import COSService

logger = logging.getLogger(__name__)

class DeviceImageService:
    """设备图片服务"""
    
    @staticmethod
    def upload_image(device, image_data, image_name=None, capture_time=None):
        """上传设备图片
        
        Args:
            device: 设备对象
            image_data: 图片数据
            image_name: 图片名称，默认为None
            capture_time: 拍摄时间，默认为当前时间
            
        Returns:
            DeviceImage: 设备图片对象
        """
        try:
            # 生成唯一文件名
            if not image_name:
                image_name = f"{device.mac_address}_{uuid.uuid4().hex}.jpg"
            
            # 设置拍摄时间
            if not capture_time:
                capture_time = timezone.now()
            
            # 上传图片到腾讯云COS
            cos_url = COSService.upload_file(
                file_data=image_data,
                file_name=image_name,
                folder='device-images'
            )
            
            # 如果上传失败，抛出异常
            if not cos_url:
                raise Exception("上传图片到腾讯云COS失败")
            
            # 创建图片记录
            image = DeviceImage.objects.create(
                device=device,
                cos_url=cos_url,
                image_name=image_name,
                capture_time=capture_time,
                file_size=len(image_data) if image_data else 0,
                status=1  # 正常状态
            )
            
            # 记录图片上传日志
            DeviceLog.objects.create(
                device=device,
                operation_type=3,  # 配置更新
                operation_result=1,  # 成功
                detail=f"设备图片上传: {image_name}"
            )
            
            logger.info(f"Device image uploaded: {device.mac_address}, {image_name}")
            return image
            
        except Exception as e:
            # 记录错误日志
            logger.error(f"Failed to upload device image: {str(e)}")
            
            # 记录图片上传失败日志
            DeviceLog.objects.create(
                device=device,
                operation_type=3,  # 配置更新
                operation_result=0,  # 失败
                detail=f"设备图片上传失败: {str(e)}"
            )
            
            raise
    
    @staticmethod
    def get_device_images(device, limit=20, offset=0):
        """获取设备图片列表
        
        Args:
            device: 设备对象
            limit: 限制数量，默认20
            offset: 偏移量，默认0
            
        Returns:
            QuerySet: 设备图片查询集
        """
        return DeviceImage.objects.filter(
            device=device,
            status=1  # 正常状态
        ).order_by('-capture_time')[offset:offset+limit]
    
    @staticmethod
    def delete_image(image_id):
        """删除设备图片
        
        Args:
            image_id: 图片ID
            
        Returns:
            bool: 删除成功返回True，否则返回False
        """
        try:
            image = DeviceImage.objects.get(id=image_id)
            
            # 标记为删除状态
            image.status = 0  # 删除状态
            image.save()
            
            # 从腾讯云COS中删除图片
            if image.cos_url:
                COSService.delete_file(image.cos_url)
            
            # 记录图片删除日志
            DeviceLog.objects.create(
                device=image.device,
                operation_type=3,  # 配置更新
                operation_result=1,  # 成功
                detail=f"设备图片删除: {image.image_name}"
            )
            
            logger.info(f"Device image deleted: {image.device.mac_address}, {image.image_name}")
            return True
            
        except DeviceImage.DoesNotExist:
            logger.warning(f"Device image not found: {image_id}")
            return False
        except Exception as e:
            logger.error(f"Failed to delete device image: {str(e)}")
            return False