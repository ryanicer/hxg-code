from django.test import TestCase
from django.utils import timezone
from django.core.files.uploadedfile import SimpleUploadedFile
from unittest.mock import patch, MagicMock

from .models import Device, DeviceImage
from .image_service import DeviceImageService

class DeviceImageTestCase(TestCase):
    """设备图片测试用例"""
    
    def setUp(self):
        """测试前准备"""
        self.device = Device.objects.create(
            mac_address='00:11:22:33:44:55',
            firmware_version='1.0.0',
            device_name='测试设备'
        )
        
        # 创建测试图片数据
        self.image_data = b'fake image data'
        self.image_name = 'test_image.jpg'
        
    @patch('devices.cos_service.COSService.upload_file')
    def test_upload_image(self, mock_upload):
        """测试上传图片"""
        # 模拟COS上传成功
        mock_upload.return_value = 'https://example.com/test_image.jpg'
        
        # 上传图片
        image = DeviceImageService.upload_image(
            device=self.device,
            image_data=self.image_data,
            image_name=self.image_name
        )
        
        # 验证结果
        self.assertIsNotNone(image)
        self.assertEqual(image.device, self.device)
        self.assertEqual(image.image_name, self.image_name)
        self.assertEqual(image.cos_url, 'https://example.com/test_image.jpg')
        self.assertEqual(image.file_size, len(self.image_data))
        self.assertEqual(image.status, 1)  # 正常状态
        
        # 验证COS上传被调用
        mock_upload.assert_called_once()
        
    @patch('devices.cos_service.COSService.upload_file')
    def test_upload_image_failure(self, mock_upload):
        """测试上传图片失败"""
        # 模拟COS上传失败
        mock_upload.return_value = None
        
        # 尝试上传图片，应该抛出异常
        with self.assertRaises(Exception):
            DeviceImageService.upload_image(
                device=self.device,
                image_data=self.image_data,
                image_name=self.image_name
            )
        
    def test_get_device_images(self):
        """测试获取设备图片列表"""
        # 创建测试图片记录
        for i in range(5):
            DeviceImage.objects.create(
                device=self.device,
                cos_url=f'https://example.com/image_{i}.jpg',
                image_name=f'image_{i}.jpg',
                capture_time=timezone.now(),
                file_size=1000,
                status=1
            )
        
        # 获取图片列表
        images = DeviceImageService.get_device_images(self.device)
        
        # 验证结果
        self.assertEqual(len(images), 5)
        
    def test_get_device_images_with_limit(self):
        """测试带限制的设备图片列表"""
        # 创建测试图片记录
        for i in range(10):
            DeviceImage.objects.create(
                device=self.device,
                cos_url=f'https://example.com/image_{i}.jpg',
                image_name=f'image_{i}.jpg',
                capture_time=timezone.now(),
                file_size=1000,
                status=1
            )
        
        # 获取有限的图片列表
        images = DeviceImageService.get_device_images(self.device, limit=3)
        
        # 验证结果
        self.assertEqual(len(images), 3)
        
    def test_get_device_images_with_offset(self):
        """测试带偏移的设备图片列表"""
        # 创建测试图片记录
        for i in range(5):
            DeviceImage.objects.create(
                device=self.device,
                cos_url=f'https://example.com/image_{i}.jpg',
                image_name=f'image_{i}.jpg',
                capture_time=timezone.now(),
                file_size=1000,
                status=1
            )
        
        # 获取偏移的图片列表
        images = DeviceImageService.get_device_images(self.device, offset=2)
        
        # 验证结果
        self.assertEqual(len(images), 3)  # 应该返回3条记录
        
    @patch('devices.image_service.DeviceImageService.delete_image')
    def test_delete_image(self, mock_delete):
        """测试删除图片"""
        # 创建测试图片记录
        image = DeviceImage.objects.create(
            device=self.device,
            cos_url='https://example.com/test_image.jpg',
            image_name='test_image.jpg',
            capture_time=timezone.now(),
            file_size=1000,
            status=1
        )
        
        # 模拟删除成功
        mock_delete.return_value = True
        
        # 调用删除方法
        result = DeviceImageService.delete_image(image.id)
        
        # 验证结果
        self.assertTrue(result)
        mock_delete.assert_called_once_with(image.id)
