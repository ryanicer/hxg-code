import os
from celery import Celery
from celery.schedules import crontab

# Set the default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'hxg_backend.settings')

app = Celery('hxg_backend')

# Load task modules from all registered Django app configs.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Auto-discover tasks in all installed apps
app.autodiscover_tasks()

# Schedule periodic tasks
app.conf.beat_schedule = {
    'create-today-habit-records': {
        'task': 'habits.tasks.create_today_habit_records',
        'schedule': crontab(hour=0, minute=30),  # 每天凌晨00:30执行
    },
    'update-habit-record-status': {
        'task': 'habits.tasks.update_habit_record_status',
        'schedule': crontab(minute='*/5'),  # 每5分钟执行一次
    },
    'auto-confirm-habits': {
        'task': 'habits.tasks.auto_confirm_habits',
        'schedule': crontab(minute='*/5'),  # 每5分钟执行
    },
    'check-expired-coupons': {
        'task': 'coupons.tasks.check_expired_coupons',
        'schedule': crontab(minute='*/10'),  # 每10分钟执行一次
    },
    'cleanup-unused-coupons': {
        'task': 'coupons.tasks.cleanup_unused_coupons',
        'schedule': crontab(hour=1, minute=0),  # 每天凌晨1点执行
    },
    # 统计数据和报告生成任务
    'generate-daily-statistics': {
        'task': 'habit_statistics.tasks.generate_daily_statistics',
        'schedule': crontab(hour=1, minute=30),  # 每天凌晨1:30执行
    },
    'generate-weekly-reports': {
        'task': 'habit_statistics.tasks.generate_weekly_reports',
        'schedule': crontab(hour=2, minute=0, day_of_week=0),  # 每周日凌晨2:00执行
    },
    'generate-monthly-reports': {
        'task': 'habit_statistics.tasks.generate_monthly_reports',
        'schedule': crontab(hour=3, minute=0, day_of_month=1),  # 每月1日凌晨3:00执行
    },
    # 定期检查设备在线状态，超时未心跳标记离线
    'check-device-status': {
        'task': 'devices.tasks.check_device_status',
        'schedule': crontab(minute='*/1'),  # 每分钟执行一次
    },
}

# 确保这个文件在被导入时不会立即执行任务调度
if __name__ == '__main__':
    app.start()
