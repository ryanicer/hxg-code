from django.apps import AppConfig
import logging

logger = logging.getLogger(__name__)

class BackendConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'backend'
    
    def ready(self):
        """
        在应用程序准备就绪时检查并创建今天的习惯记录
        """
        # 由于Django的自动重载机制，ready()方法可能会被调用两次
        # 使用环境变量来防止重复执行
        import os
        if os.environ.get('RUNNING_MAIN') != 'true':
            return
            
        try:
            from habits.models import HabitRecord
            from datetime import date
            from habits.services import HabitService
            
            # 检查今天是否已经有执行记录
            today = date.today()
            records_exist = HabitRecord.objects.filter(execution_date=today).exists()
            
            if not records_exist:
                # 如果今天还没有记录，创建它们
                logger.info("今天还没有习惯执行记录，开始创建...")
                records = HabitService.create_today_habit_records(today)
                logger.info(f"成功创建了 {len(records)} 条习惯执行记录")
            else:
                logger.info("今天的习惯执行记录已存在，无需创建")
        except Exception as e:
            logger.error(f"检查和创建习惯记录时出错: {str(e)}")
