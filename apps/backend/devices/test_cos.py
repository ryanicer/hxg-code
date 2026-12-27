from django.test import TestCase
from django.conf import settings
from unittest.mock import patch, MagicMock
import os
import json

from .cos_service import COSService

class COSServiceTestCase(TestCase):
    """腾讯云对象存储服务测试用例"""
    
    def setUp(self):
        """测试前准备"""
        # 测试文件数据
        self.file_data = b'test file content'
        self.file_name = 'test_file.jpg'
        self.file_url = 'https://test-bucket.cos.ap-guangzhou.myqcloud.com/device-images/20250318/test_file.jpg'
        
        # 模拟COS配置
        self.cos_config = {
            'secret_id': 'test_secret_id',
            'secret_key': 'test_secret_key',
            'region': 'ap-guangzhou',
            'bucket': 'test-bucket'
        }
        
    @patch('devices.cos_service.CosConfig')
    @patch('devices.cos_service.CosS3Client')
    @patch('devices.cos_service.COSService.get_cos_config')
    def test_get_cos_client(self, mock_get_config, mock_cos_client, mock_cos_config):
        """测试获取COS客户端"""
        # 模拟COS配置和客户端
        mock_get_config.return_value = self.cos_config
        mock_config_instance = mock_cos_config.return_value
        mock_client_instance = mock_cos_client.return_value
        
        # 调用获取客户端方法
        client = COSService.get_cos_client()
        
        # 验证结果
        self.assertEqual(client, mock_client_instance)
        mock_cos_config.assert_called_once()
        mock_cos_client.assert_called_once_with(mock_config_instance)
        
    @patch('devices.cos_service.COSService.get_cos_client')
    @patch('devices.cos_service.COSService.get_cos_config')
    def test_upload_file(self, mock_get_config, mock_get_client):
        """测试上传文件"""
        # 模拟COS客户端和配置
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.put_object.return_value = {'ETag': '"test-etag"'}
        mock_get_config.return_value = self.cos_config
        
        # 调用上传文件方法
        url = COSService.upload_file(
            file_data=self.file_data,
            file_name=self.file_name
        )
        
        # 验证结果
        self.assertIsNotNone(url)
        self.assertTrue(url.startswith(f"https://{self.cos_config['bucket']}.cos.{self.cos_config['region']}.myqcloud.com/"))
        
        # 验证客户端调用
        mock_get_client.assert_called_once()
        mock_client.put_object.assert_called_once()
        
    @patch('devices.cos_service.COSService.get_cos_client')
    @patch('devices.cos_service.COSService.get_cos_config')
    def test_upload_file_failure(self, mock_get_config, mock_get_client):
        """测试上传文件失败"""
        # 模拟COS客户端异常
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.put_object.side_effect = Exception('Upload failed')
        mock_get_config.return_value = self.cos_config
        
        # 调用上传文件方法，应该返回None
        url = COSService.upload_file(
            file_data=self.file_data,
            file_name=self.file_name
        )
        
        # 验证结果
        self.assertIsNone(url)
        
    @patch('devices.cos_service.COSService.get_cos_client')
    @patch('devices.cos_service.COSService.get_cos_config')
    def test_delete_file(self, mock_get_config, mock_get_client):
        """测试删除文件"""
        # 模拟COS客户端和配置
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_get_config.return_value = self.cos_config
        
        # 调用删除文件方法
        result = COSService.delete_file(self.file_url)
        
        # 验证结果
        self.assertTrue(result)
        
        # 验证客户端调用
        mock_get_client.assert_called_once()
        mock_client.delete_object.assert_called_once()
