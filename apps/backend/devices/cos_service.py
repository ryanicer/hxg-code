from django.conf import settings
import logging
import os
import uuid
from datetime import datetime

# 导入腾讯云COS SDK
try:
    from qcloud_cos import CosConfig
    from qcloud_cos import CosS3Client
    COS_SDK_INSTALLED = True
except ImportError:
    COS_SDK_INSTALLED = False

from core.models import CommonConfig

logger = logging.getLogger(__name__)

class COSService:
    """腾讯云对象存储服务"""
    
    @staticmethod
    def get_cos_config():
        """获取COS配置
        
        Returns:
            dict: COS配置信息
        """
        try:
            # 从CommonConfig获取配置
            bucket = CommonConfig.objects.get(config_key='COS_BUCKET_NAME').config_value
            region = CommonConfig.objects.get(config_key='COS_REGION').config_value
            secret_id = CommonConfig.objects.get(config_key='COS_SECRET_ID').config_value
            secret_key = CommonConfig.objects.get(config_key='COS_SECRET_KEY').config_value
            
            return {
                'bucket': bucket,
                'region': region,
                'secret_id': secret_id,
                'secret_key': secret_key
            }
        except CommonConfig.DoesNotExist as e:
            logger.error(f"COS配置不存在: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"获取COS配置失败: {str(e)}")
            return None
    
    @staticmethod
    def get_cos_client():
        """获取COS客户端
        
        Returns:
            CosS3Client: COS客户端对象
        """
        if not COS_SDK_INSTALLED:
            logger.error("腾讯云COS SDK未安装，请先安装: pip install -U cos-python-sdk-v5")
            return None
            
        config = COSService.get_cos_config()
        if not config:
            return None
            
        try:
            cos_config = CosConfig(
                Region=config['region'],
                SecretId=config['secret_id'],
                SecretKey=config['secret_key']
            )
            return CosS3Client(cos_config)
        except Exception as e:
            logger.error(f"创建COS客户端失败: {str(e)}")
            return None
    
    @staticmethod
    def upload_file(file_data, file_name=None, folder='device-images'):
        """上传文件到COS
        
        Args:
            file_data: 文件数据
            file_name: 文件名称，默认为None（自动生成）
            folder: 存储文件夹，默认为'device-images'
            
        Returns:
            str: 文件访问URL
        """
        if not file_data:
            logger.error("文件数据为空")
            return None
            
        # 获取COS客户端
        client = COSService.get_cos_client()
        if not client:
            return None
            
        # 获取存储桶信息
        config = COSService.get_cos_config()
        if not config:
            return None
            
        # 生成唯一文件名
        if not file_name:
            ext = '.jpg'  # 默认扩展名
            file_name = f"{uuid.uuid4().hex}{ext}"
            
        # 构建对象键
        today = datetime.now().strftime('%Y%m%d')
        key = f"{folder}/{today}/{file_name}"
        
        try:
            # 上传文件
            if isinstance(file_data, bytes):
                response = client.put_object(
                    Bucket=config['bucket'],
                    Body=file_data,
                    Key=key,
                    StorageClass='STANDARD',
                    EnableMD5=False
                )
            else:
                # 如果是文件对象，需要读取内容
                response = client.put_object(
                    Bucket=config['bucket'],
                    Body=file_data.read() if hasattr(file_data, 'read') else file_data,
                    Key=key,
                    StorageClass='STANDARD',
                    EnableMD5=False
                )
                
            # 构建访问URL
            url = f"https://{config['bucket']}.cos.{config['region']}.myqcloud.com/{key}"
            logger.info(f"文件上传成功: {url}")
            return url
            
        except Exception as e:
            logger.error(f"文件上传失败: {str(e)}")
            return None
    
    @staticmethod
    def delete_file(file_url):
        """从COS删除文件
        
        Args:
            file_url: 文件URL
            
        Returns:
            bool: 删除成功返回True，否则返回False
        """
        if not file_url:
            return False
            
        # 获取COS客户端
        client = COSService.get_cos_client()
        if not client:
            return False
            
        # 获取存储桶信息
        config = COSService.get_cos_config()
        if not config:
            return False
            
        try:
            # 从URL提取对象键
            base_url = f"https://{config['bucket']}.cos.{config['region']}.myqcloud.com/"
            if file_url.startswith(base_url):
                key = file_url[len(base_url):]
                
                # 删除对象
                response = client.delete_object(
                    Bucket=config['bucket'],
                    Key=key
                )
                
                logger.info(f"文件删除成功: {file_url}")
                return True
            else:
                logger.warning(f"无效的文件URL: {file_url}")
                return False
                
        except Exception as e:
            logger.error(f"文件删除失败: {str(e)}")
            return False