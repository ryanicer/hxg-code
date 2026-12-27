"""
测试专用设置文件
"""

from hxg_backend.settings import *

# 使用SQLite数据库进行测试
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'test_db.sqlite3',
    }
}
