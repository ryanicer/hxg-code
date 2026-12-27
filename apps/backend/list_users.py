"""
列出系统中的所有用户
"""
import os
import django

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hxg_backend.settings')
django.setup()

# 导入用户模型
from django.contrib.auth import get_user_model

User = get_user_model()

def list_users():
    """列出所有用户"""
    users = User.objects.all()
    
    print("系统中的用户列表:")
    print("-" * 50)
    print(f"{'ID':<5} {'手机号':<15} {'昵称':<20} {'状态':<5}")
    print("-" * 50)
    
    for user in users:
        status = "启用" if user.status == 1 else "禁用"
        print(f"{user.id:<5} {user.phone:<15} {user.nickname:<20} {status:<5}")

if __name__ == "__main__":
    list_users()
