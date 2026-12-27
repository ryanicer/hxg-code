from django.apps import AppConfig
import logging

logger = logging.getLogger(__name__)

class CouponsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'coupons'
    verbose_name = '卡券管理'

    def ready(self):
        """
        应用程序准备就绪时执行的操作
        在Django启动时会自动调用这个方法
        """
        # 由于Django的自动重载机制，ready()方法可能会被调用两次
        # 使用环境变量来防止重复执行
        import os
        if os.environ.get('RUNNING_MAIN') != 'true':
            return
            
        # 导入任务模块，确保Celery能发现这些任务
        from . import tasks
