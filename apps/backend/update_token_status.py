"""
更新设备绑定令牌的状态
"""
import os
import sys
import django

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hxg_backend.settings')
django.setup()

# 导入必要的模型
from devices.models import DeviceBindingToken

def update_token_status(token_value, new_status=1):
    """更新令牌状态
    
    Args:
        token_value: 令牌值
        new_status: 新状态 (1=有效, 2=已使用, 3=已过期, 4=已撤销)
    """
    try:
        token = DeviceBindingToken.objects.get(token=token_value)
        
        print(f"令牌信息:")
        print(f"  值: {token.token}")
        print(f"  用户ID: {token.user.id}")
        print(f"  用户手机: {token.user.phone}")
        print(f"  创建时间: {token.created_at}")
        print(f"  过期时间: {token.expires_at}")
        print(f"  当前状态: {token.status}")
        
        # 更新状态
        old_status = token.status
        token.status = new_status
        token.save()
        
        print(f"状态已从 {old_status} 更新为 {new_status}")
        return token
        
    except DeviceBindingToken.DoesNotExist:
        print(f"错误: 令牌 '{token_value}' 不存在")
        return None
        
    except Exception as e:
        print(f"错误: {str(e)}")
        return None

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python update_token_status.py <令牌值> [新状态]")
        sys.exit(1)
    
    token_value = sys.argv[1]
    new_status = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    
    update_token_status(token_value, new_status)
