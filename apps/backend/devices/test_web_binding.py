from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth import get_user_model
import json

from .models import DeviceBindingToken

UserParent = get_user_model()

class WebBindingTokenTestCase(TestCase):
    """Web绑定令牌测试用例"""
    
    def setUp(self):
        """测试前准备"""
        # 创建测试用户
        self.user = UserParent.objects.create_user(
            phone='13800000001',
            password='password123'
        )
        
        # 创建API客户端
        self.client = APIClient()
        
    def test_generate_web_binding_token(self):
        """测试生成Web绑定令牌"""
        # 登录用户
        self.client.force_authenticate(user=self.user)
        
        # 发送请求生成令牌
        url = reverse('device-generate-web-binding-token')
        response = self.client.post(url, format='json')
        
        # 检查响应状态码
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # 检查响应内容
        self.assertIn('token', response.data)
        self.assertIn('expires_at', response.data)
        
        # 检查数据库中是否创建了令牌
        token = response.data['token']
        token_obj = DeviceBindingToken.objects.filter(token=token).first()
        
        self.assertIsNotNone(token_obj)
        self.assertEqual(token_obj.user, self.user)
        self.assertEqual(token_obj.status, 1)  # 有效状态
        
        # 检查过期时间是否正确（30分钟后）
        now = timezone.now()
        self.assertTrue(token_obj.expires_at > now)
        self.assertTrue(token_obj.expires_at < now + timedelta(minutes=31))
    
    def test_generate_web_binding_token_unauthenticated(self):
        """测试未认证用户生成Web绑定令牌"""
        # 不登录用户
        
        # 发送请求生成令牌
        url = reverse('device-generate-web-binding-token')
        response = self.client.post(url, format='json')
        
        # 检查响应状态码（应该是401未授权）
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
