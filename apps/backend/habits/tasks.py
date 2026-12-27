from celery import shared_task
from datetime import date
from .services import HabitService, HabitRecordService

@shared_task
def create_today_habit_records():
    """
    每天凌晨00:30执行的定时任务
    为所有启用状态的习惯创建今天的执行记录
    """
    today = date.today()
    HabitService.create_today_habit_records(today)

@shared_task
def update_habit_record_status():
    """
    每分钟执行的定时任务
    更新习惯记录的状态：
    只在到达执行时间时将 pending -> executing
    """
    HabitService.update_executing_status()

@shared_task
def auto_confirm_habits():
    """
    每5分钟执行的定时任务
    对执行中的习惯记录进行模拟AI确认
    """
    HabitRecordService.auto_confirm_executing_records()
