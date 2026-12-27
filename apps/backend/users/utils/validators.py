import re
from django.core.exceptions import ValidationError

def validate_phone(phone):
    """验证手机号格式"""
    if not re.match(r'^1[3-9]\d{9}$', phone):
        raise ValidationError('手机号格式不正确')

def validate_password(password):
    """
    验证密码是否符合要求：
    1. 至少6位
    2. 包含数字和字母
    """
    if len(password) < 6:
        raise ValidationError('密码长度至少为6位')
    
    if not re.search(r'[A-Za-z]', password):
        raise ValidationError('密码必须包含字母')
    
    if not re.search(r'\d', password):
        raise ValidationError('密码必须包含数字')
