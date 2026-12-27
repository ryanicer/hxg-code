"""
创建设备绑定令牌的脚本
"""
import os
import sys
import django
import secrets
from datetime import timedelta

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hxg_backend.settings')
django.setup()

# 导入必要的模型
from django.utils import timezone
from django.contrib.auth import get_user_model
from devices.models import DeviceBindingToken

User = get_user_model()

def create_binding_token(phone):
    """创建设备绑定令牌
    
    Args:
        phone: 用户手机号
    
    Returns:
        token: 生成的令牌
    """
    try:
        # 获取用户
        user = User.objects.get(phone=phone)
        
        # 生成随机令牌
        token = secrets.token_hex(16)  # 生成32个字符的令牌
        
        # 设置过期时间（60分钟）
        expires_at = timezone.now() + timedelta(minutes=60)
        
        # 创建令牌对象
        token_obj = DeviceBindingToken.objects.create(
            token=token,
            user=user,
            expires_at=expires_at,
            status=1  # 有效状态
        )
        
        # 确保令牌状态为1（有效）
        if token_obj.status != 1:
            token_obj.status = 1
            token_obj.save()
            print(f"警告: 令牌状态已从 {token_obj.status} 更新为 1 (有效)")
        
        print(f"成功为用户 {phone} 创建令牌:")
        print(f"令牌: {token}")
        print(f"过期时间: {expires_at}")
        print(f"状态: {token_obj.status} (1=有效)")
        
        return token
    
    except User.DoesNotExist:
        print(f"错误: 用户手机号 {phone} 不存在")
        return None
    
    except Exception as e:
        print(f"错误: {str(e)}")
        return None

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python create_token.py <手机号>")
        sys.exit(1)
    
    phone = sys.argv[1]
    create_binding_token(phone)
